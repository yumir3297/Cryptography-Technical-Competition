#!/usr/bin/env python3
"""Check a real capacity-one reservation handoff across a POLICY update."""

import json
import tempfile
from pathlib import Path

from competition.profiles.w_scenarios import register_ind_unit
from competition.profiles.w_seed import initialize
from competition.w_cases import public_snapshot

from acceptance_deny_matrix import attempt
from guard_bundle_edges import assert_field
from shared_policy_positive import PROFILE, _accept
from three_policy_lifecycles import audit, claim, operation_id, publish_policy_and_issue, read_committed


def check_pool(snapshot, reserved):
    resources = snapshot["resources"]
    assert_field(len(resources), 1, "one IND resource")
    row, = resources
    assert_field((row["capacity"], row["reserved"], row["spent"]), (1, reserved, 0),
                 "capacity-one resource")


def check_receipt(run, operation, accepted):
    assert_field(accepted["acceptance_state"], "COMMITTED", "acceptance committed")
    if accepted["receipt_state"] == "PENDING":
        accepted = run.w.complete_receipt(PROFILE, operation_id(operation))
    assert_field(accepted["receipt_state"], "SIGNED", "receipt completion")


def main():
    with tempfile.TemporaryDirectory(prefix="shared-reservation-") as folder:
        run = initialize(Path(folder), resource_capacity={PROFILE: 1})
        try:
            second_seed = register_ind_unit(run)
            first = run.fork_operation(PROFILE)
            first_id = operation_id(first)
            check_receipt(run, first, _accept(run, first))
            first_frozen = read_committed(run, first, 1)
            check_pool(public_snapshot(run, PROFILE, first_id), 1)

            second = publish_policy_and_issue(run, second_seed, 2)
            second_id = operation_id(second)
            ticket = run.w.prepare(PROFILE, second, run.identity_proof(PROFILE, second))["ticket_id"]
            blocked = attempt(run, PROFILE, ticket)
            assert_field(blocked, {"result": "RESOURCE_EXHAUSTED", "business_rows_unchanged": True,
                                   "nonce_unchanged": True}, "full pool refusal")

            canceled = run.w.cancel(PROFILE, first_id, run.worker_proof(PROFILE, first_id, "CANCEL"))
            assert_field(canceled["dispatch_state"], "CANCELED", "first cancellation")
            check_pool(public_snapshot(run, PROFILE, first_id), 0)
            assert_field(audit(run, first, first_frozen)["dispatch_state"], "CANCELED", "prior evidence")

            accepted = run.w.accept(PROFILE, ticket, run.accept_proof(PROFILE, ticket))
            check_receipt(run, second, accepted)
            second_frozen = read_committed(run, second, 2)
            first_attempt = claim(run, second)
            assert_field(bool(first_attempt), True, "fresh claim")
            assert_field(claim(run, second), first_attempt, "claim retry")
            check_pool(public_snapshot(run, PROFILE, second_id), 1)
            assert_field(audit(run, second, second_frozen)["dispatch_state"], "STARTED", "new evidence")
            counts = run.w.counts()
            keys = ("accepts", "outbox", "attempts", "cancellations", "exec_invocations", "settlements")
            assert_field(tuple(counts[key] for key in keys), (2, 2, 1, 1, 0, 0), "lifecycle counts")
            print(json.dumps({
                "passed": True, "capacity": 1, "reserved_sequence": [1, 0, 1],
                "policy_revisions": [1, 2], "full_pool": blocked,
                "same_ticket_after_cancel": True, "stable_claim_attempt": True,
                "counts": {key: counts[key] for key in keys},
            }, sort_keys=True))
        finally:
            run.close()


if __name__ == "__main__":
    main()
