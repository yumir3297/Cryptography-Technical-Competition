#!/usr/bin/env python3
"""Exercise three genuine IND operation lifecycles on one CommonW ledger."""

import copy
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from shared_policy_positive import PROFILE, _accept, _current, _deps_match_current, _operation_row
from acceptance_unknown_matrix import availability_fault, state
from guard_bundle_edges import check_edge_sets

from competition.core.trusted_state import prefix
from competition.profiles.w_scenarios import register_ind_unit
from competition.profiles.w_seed import initialize
from competition.support.schema import COMPETITION_PROTO
from competition.support.wire import ProtocolError, envelope, rec_ref, require


def operation_id(operation):
    return operation["action"]["operation_id"]


def publish_policy_and_issue(run, seed, revision):
    policy_key = prefix(PROFILE)
    task_key = policy_key + [seed["task_id"]]
    with run.store.db() as conn:
        policy = copy.deepcopy(run.store.current(conn, PROFILE, "POLICY", policy_key)["record"])
        task_row = run.store.current(conn, PROFILE, "TASK", task_key)
        task = copy.deepcopy(task_row["record"])
        task_revision = str(task_row["revision"] + 1)
    policy["value"]["policy_revision"] = str(revision)
    policy_ref = run.base.publish(PROFILE, "POLICY", policy_key, policy)
    task["value"].update(policy_ref=policy_ref, task_revision=task_revision)
    run.base.publish(PROFILE, "TASK", task_key, task)
    require(_current(run, "POLICY", policy_key) == {
        "revision": str(revision), "ref": policy_ref,
    }, "FIXTURE_POLICY_PUBLICATION")
    return run.fork_operation(PROFILE, seed)


def read_committed(run, operation, revision):
    frozen = _operation_row(run, operation_id(operation))
    deps = frozen["commit"]["value"]["checked_deps"]
    refs, _ = check_edge_sets(operation, run.actors[PROFILE])
    require(frozen["op"] == operation and frozen["guard"]["chain_refs"] == refs,
            "FIXTURE_FROZEN_GUARD_BUNDLE")
    require(_deps_match_current(run, frozen["commit"]["value"]), "FIXTURE_DEPENDENCIES")
    policy = next(dep for dep in deps if dep["namespace"] == "POLICY")
    require((policy["key"], policy["revision"]) == (prefix(PROFILE), str(revision)),
            "FIXTURE_POLICY_SCOPE_REVISION")
    return frozen


def claim(run, operation):
    oid = operation_id(operation)
    return run.w.claim(PROFILE, oid, run.worker_proof(PROFILE, oid, "CLAIM"))["attempt_id"]


def audit(run, operation, frozen):
    oid = operation_id(operation)
    result = run.w.audit(PROFILE, oid, run.read_proof(PROFILE, oid, "AUDIT"))
    receipt = result["acceptance"]
    signer = run.actors[PROFILE]["X"]
    envelope(receipt, {signer.kid: signer}, now=int(receipt["body"]["iat"]), proto=COMPETITION_PROTO)
    require(result["commit"] == frozen["commit"], "FIXTURE_AUDIT_ORIGINAL_COMMIT")
    require(receipt["body"]["payload"]["commit_record_ref"] == rec_ref(frozen["commit"]),
            "FIXTURE_RECEIPT_BINDING")
    return result


def audit_and_check_new_claim_during_outage(run, operation, frozen):
    oid = operation_id(operation)
    proof = run.worker_proof(PROFILE, oid, "CLAIM")
    nonce = proof["claim"]["nonce"]
    before = state(run, nonce)
    with availability_fault(run, PROFILE, operation, "source_unreadable"):
        audit(run, operation, frozen)
        try:
            run.w.claim(PROFILE, oid, proof)
        except ProtocolError as error:
            require(error.code == "STATE_UNAVAILABLE", "FIXTURE_CLAIM_UNAVAILABLE_VERDICT")
        else:
            raise ValueError("The new claim succeeded during the fixture outage")
        require(state(run, nonce) == before and before[1] == 0, "FIXTURE_CLAIM_ROLLBACK")


def main():
    with tempfile.TemporaryDirectory(prefix="three-policy-lifecycles-") as directory:
        run = initialize(Path(directory), resource_capacity={PROFILE: 3})
        try:
            second_seed = register_ind_unit(run)
            third_seed = register_ind_unit(
                run, unit_id="unit-c", batch_id="batch-c", principal="principal-c"
            )
            first = run.fork_operation(PROFILE, run.operations[PROFILE])
            require(_accept(run, first)["receipt_state"] == "SIGNED", "FIXTURE_FIRST_RECEIPT")
            first_frozen = read_committed(run, first, 1)
            with availability_fault(run, PROFILE, second_seed, "source_unreadable"):
                first_attempt = claim(run, first)

            second = publish_policy_and_issue(run, second_seed, 2)
            require(_accept(run, second)["receipt_state"] == "SIGNED", "FIXTURE_SECOND_RECEIPT")
            second_frozen = read_committed(run, second, 2)
            audit_and_check_new_claim_during_outage(run, second, second_frozen)
            second_attempt = claim(run, second)

            third = publish_policy_and_issue(run, third_seed, 3)
            with patch.object(run.w.x_signers[PROFILE], "sign", side_effect=TimeoutError):
                pending = _accept(run, third)
            require((pending["acceptance_state"], pending["receipt_state"], pending["dispatch_state"])
                    == ("COMMITTED", "PENDING", "PENDING"), "FIXTURE_PENDING_RECEIPT")
            third_frozen = read_committed(run, third, 3)
            recovered = run.w.complete_receipt(PROFILE, operation_id(third))
            require(recovered["receipt_state"] == "SIGNED", "FIXTURE_RECOVERED_RECEIPT")
            third_attempt = claim(run, third)

            records = [(first, first_frozen, first_attempt), (second, second_frozen, second_attempt),
                       (third, third_frozen, third_attempt)]
            for operation, frozen, attempt in records:
                require(_operation_row(run, operation_id(operation)) == frozen, "FIXTURE_UNCHANGED_COMMIT")
                require(claim(run, operation) == attempt, "FIXTURE_RETRY_BINDING")
                require(audit(run, operation, frozen)["attempt_id"] == attempt, "FIXTURE_AUDIT_ATTEMPT")
            require(len({operation_id(operation) for operation, _, _ in records}) == 3
                    and len({attempt for _, _, attempt in records}) == 3, "FIXTURE_DISTINCT_IDENTITIES")
            counts = run.w.counts()
            keys = ("accepts", "outbox", "attempts", "exec_invocations", "queries", "settlements")
            require(tuple(counts[key] for key in keys) == (3, 3, 3, 0, 0, 0), "FIXTURE_LEDGER_COUNTS")
            print(json.dumps({
                "passed": True, "profile": PROFILE, "policy_revisions": [1, 2, 3],
                "first_claim_during_other_operation_evidence_outage": True,
                "second_read_during_own_evidence_outage": True,
                "second_new_claim_during_own_evidence_outage": "STATE_UNAVAILABLE",
                "third_receipt_states": ["PENDING", "SIGNED"],
                "signed_historical_audits": 3, "retries_reused_attempt": 3,
                "counts": {key: counts[key] for key in keys},
            }, sort_keys=True))
        finally:
            run.close()


if __name__ == "__main__":
    main()
