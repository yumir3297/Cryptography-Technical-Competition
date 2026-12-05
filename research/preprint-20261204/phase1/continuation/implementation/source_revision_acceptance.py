#!/usr/bin/env python3
"""Check CommonW acceptance through legitimate source re-publication."""

import copy
import json
import tempfile
from pathlib import Path

from acceptance_deny_matrix import attempt
from acceptance_unknown_matrix import PROFILES

from competition.core.trusted_state import prefix
from competition.profiles.w_seed import initialize
from competition.support.scene_contract import PROFILES as SCENES
from competition.support.wire import b64, canonical, msgref, rec_ref
from competition.w_cases import public_snapshot

EXPECTED_OLD = {
    "PAY-1": "ASSESSMENT_MISMATCH",
    "IND-DEMO-1": "ASSESSMENT_MISMATCH",
    "MED-DEMO-1": "BINDING",
}


def update_source(run, profile, op):
    e_key = run.actors[profile]["E"].key
    if profile == "PAY-1":
        payload = op["action"]["payload"]
        namespace = "ORDER"
        key = prefix(profile) + [payload["order_id"], payload["stage"]]
    else:
        namespace, key = "EVIDENCE", op["scene_key"]

    with run.store.db() as connection:
        old = run.store.current(connection, profile, namespace, key)
    original = old["record"]
    record = copy.deepcopy(original)
    version = str(old["revision"] + 1)
    value = record["value"]
    if profile == "PAY-1":
        env = value["source_envelope"]
        env["body"]["payload"]["order_revision"] = version
        env["sig"] = b64(e_key.sign(canonical(["ZJJ-SIG-v1", env["protected"], env["body"]])))
        value["source_ref"] = msgref(env)
    else:
        data, attestation = value["data"], value["attestation"]
        data["evidence_revision"] = version
        if profile == "MED-DEMO-1":
            data["record_revision"] = version
        header = {field: attestation[field] for field in ("issuer", "kid", "iat", "exp")}
        attestation["sig"] = b64(e_key.sign(canonical([
            "ZJJ-SOURCE-v1", record["version"], profile, record["kind"], record["scope"], data, header,
        ])))
    published = run.base.publish(profile, namespace, key, record)
    with run.store.db() as connection:
        current = run.store.current(connection, profile, namespace, key)
    if current["ref"] != published or current["revision"] != int(version) or published == old["ref"]:
        raise ValueError("Expected the new independent source revision to be current")

    refreshed = copy.deepcopy(op)
    if profile in SCENES:
        scene_namespace = SCENES[profile][2]
        with run.store.db() as connection:
            scene = run.store.current(connection, profile, scene_namespace, key)["record"]
        scene["value"]["evidence_ref"] = rec_ref(record)
        run.base.publish(profile, scene_namespace, key, scene)
    if profile == "MED-DEMO-1":
        refreshed["action"]["payload"]["record_ref"] = rec_ref(record)

    return old["ref"], current, refreshed


def run_case(profile):
    with tempfile.TemporaryDirectory(prefix="source-revision-acceptance-") as folder:
        run = initialize(Path(folder))
        try:
            op = run.operations[profile]
            ticket = run.w.prepare(profile, op, run.identity_proof(profile, op))["ticket_id"]
            old_ref, current, refreshed = update_source(run, profile, op)
            old_result = attempt(run, profile, ticket)

            fresh = run.fork_operation(profile, refreshed)
            fresh_id = fresh["action"]["operation_id"]
            fresh_ticket = run.w.prepare(profile, fresh, run.identity_proof(profile, fresh))["ticket_id"]
            fresh_result = attempt(run, profile, fresh_ticket)
            snapshot = public_snapshot(run, profile, fresh_id)
            frozen = snapshot["commit"]["value"]
            counts = run.w.counts()
            expected_rejection = {
                "result": EXPECTED_OLD[profile], "business_rows_unchanged": True, "nonce_unchanged": True,
            }
            checks = {
                "old_expected_source": op["basis"]["value"]["evidence_refs"] == [old_ref],
                "old_rejected_and_rolled_back": old_result == expected_rejection,
                "fresh_evidence_bound": fresh["basis"]["value"]["evidence_refs"] == [current["ref"]],
                "fresh_new_operation": fresh_id != op["action"]["operation_id"],
                "fresh_committed": fresh_result["result"] == "COMMITTED",
                "frozen_context_binds_basis": frozen["ctx"]["basis_ref"] == rec_ref(fresh["basis"]),
                "one_commit_no_attempt_or_effect": (
                    counts["accepts"], counts["outbox"], counts["attempts"], counts["exec_invocations"],
                ) == (1, 1, 0, 0),
            }
            return {
                "profile": profile, "old": old_result, "fresh": fresh_result["result"],
                "source_revision": current["revision"], "checks": checks, "passed": all(checks.values()),
            }
        finally:
            run.close()


def main():
    cases = [run_case(profile) for profile in PROFILES]
    passed = all(case["passed"] for case in cases)
    print(json.dumps({"passed": passed, "case_count": len(cases), "cases": cases}, sort_keys=True))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
