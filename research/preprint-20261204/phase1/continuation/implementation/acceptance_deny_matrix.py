#!/usr/bin/env python3
"""Observe normal acceptance and the effect of legitimate veto publications."""

import json
import tempfile
from pathlib import Path

from acceptance_unknown_matrix import PROFILES, state
from accepted_projection_matrix import verify_message

from competition.profiles.w_seed import initialize
from competition.support.wire import ProtocolError, msgref


def attempt(run, profile, ticket):
    proof = run.accept_proof(profile, ticket)
    nonce = proof["claim"]["nonce"]
    before_rows, before_nonce = state(run, nonce)
    try:
        result = run.w.accept(profile, ticket, proof)
    except ProtocolError as error:
        after_rows, after_nonce = state(run, nonce)
        return {
            "result": error.code, "business_rows_unchanged": before_rows == after_rows,
            "nonce_unchanged": before_nonce == after_nonce == 0,
        }
    return {"result": result["acceptance_state"]}


def observed_publications(run, profile, op, alias):
    with run.store.db() as connection:
        rows = connection.execute(
            "SELECT verdict, purpose, ref, message FROM a_publication "
            "WHERE profile=? AND operation_id=? AND basis_ref=? ORDER BY seq",
            (profile, op["action"]["operation_id"], op["ctx"]["basis_ref"]),
        ).fetchall()
    publications = []
    for row in rows:
        message = json.loads(row["message"])
        payload = message["body"]["payload"]
        if not (
            verify_message(run.actors[profile][alias], message)
            and payload["ctx"] == op["ctx"]
            and (payload["purpose"], payload["verdict"], msgref(message))
            == (row["purpose"], row["verdict"], row["ref"])
        ):
            raise ValueError("Invalid test publication in the ledger")
        publications.append(row["verdict"])
    return publications


def run_case(profile, alias):
    with tempfile.TemporaryDirectory(prefix="acceptance-deny-matrix-") as folder:
        run = initialize(Path(folder))
        try:
            op = run.operations[profile]
            ticket = run.w.prepare(profile, op, run.identity_proof(profile, op))["ticket_id"]
            if alias is None:
                result = attempt(run, profile, ticket)
                counts = run.w.counts()
                passed = result["result"] == "COMMITTED" and (
                    counts["accepts"], counts["outbox"], counts["attempts"], counts["exec_invocations"],
                ) == (1, 1, 0, 0)
                return {"profile": profile, "case": "control", "passed": passed, **result}

            purpose = "EXECUTE" if alias == "U" else op["required"][0]
            deny, first = run.base.deny(profile, op, purpose=purpose, verdict="DENY")
            before_approval = attempt(run, profile, ticket)
            approval, second = run.base.deny(profile, op, purpose=purpose, verdict="APPROVE")
            after_approval = attempt(run, profile, ticket)
            observed = observed_publications(run, profile, op, alias)
            counts = run.w.counts()
            expected = {"result": "REVIEW_DENY", "business_rows_unchanged": True, "nonce_unchanged": True}
            passed = all((
                first["revision"] == 2 and second["revision"] == 3 and first["seq"] < second["seq"],
                first["ref"] == msgref(deny) and second["ref"] == msgref(approval),
                first["ref"] != second["ref"],
                observed == ["DENY", "APPROVE"],
                before_approval == expected and after_approval == expected,
                (counts["accepts"], counts["outbox"], counts["attempts"], counts["exec_invocations"])
                == (0, 0, 0, 0),
            ))
            return {
                "profile": profile, "case": "known_veto", "alias": alias, "purpose": purpose,
                "publications": observed, "before_approval": before_approval,
                "after_approval": after_approval, "passed": passed,
            }
        finally:
            run.close()


def main():
    cases = [run_case(profile, alias) for profile in PROFILES for alias in (None, "U", "V")]
    passed = all(case["passed"] for case in cases)
    print(json.dumps({"passed": passed, "cases": cases, "case_count": len(cases)}, sort_keys=True))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
