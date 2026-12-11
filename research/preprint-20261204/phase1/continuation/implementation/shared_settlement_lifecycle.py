#!/usr/bin/env python3
"""Check capacity-one IND accounting through query and simulator settlement."""

import json
import tempfile
from pathlib import Path

from competition.profiles.w_scenarios import register_ind_unit
from competition.profiles.w_seed import initialize
from competition.w_cases import public_snapshot

from acceptance_deny_matrix import attempt
from guard_bundle_edges import assert_field
from shared_policy_positive import PROFILE, _accept
from shared_reservation_lifecycle import check_receipt
from three_policy_lifecycles import audit, claim, operation_id, read_committed


def check_accounting(snapshot, reserved, spent, reservation):
    row, = snapshot["resources"]
    assert_field((row["capacity"], row["reserved"], row["spent"]),
                 (1, reserved, spent), "capacity-one accounting")
    entry, = snapshot["reservations"]
    assert_field(entry["state"], reservation, "operation reservation")


def main():
    with tempfile.TemporaryDirectory(prefix="shared-settlement-") as folder:
        run = initialize(Path(folder), resource_capacity={PROFILE: 1})
        try:
            second_seed = register_ind_unit(run)
            first = run.fork_operation(PROFILE)
            oid = operation_id(first)
            check_receipt(run, first, _accept(run, first))
            frozen = read_committed(run, first, 1)
            original_attempt = claim(run, first)
            before = public_snapshot(run, PROFILE, oid)
            check_accounting(before, 1, 0, "RESERVED")

            unknown_query = run.w.query_attempt(PROFILE, oid, run.worker_proof(PROFILE, oid, "QUERY"))
            assert_field(unknown_query["record"], None, "no final record before execution")
            unknown = run.w.settle(PROFILE, oid, unknown_query, run.worker_proof(PROFILE, oid, "SETTLE"))
            assert_field(unknown, {"state": "UNKNOWN", "operation_id": oid,
                                   "reservation_retained": True, "final_fact_id": None},
                         "settlement without a final record")
            retained = public_snapshot(run, PROFILE, oid)
            check_accounting(retained, 1, 0, "RESERVED")
            assert_field((retained["resources"], retained["effect_count"],
                          retained["counts"]["settlements"]), (before["resources"], 0, 0),
                         "unknown settlement leaves accounting unchanged")

            response = run.w.execute_once(PROFILE, oid, run.worker_proof(PROFILE, oid, "EXECUTE"))
            assert_field(response["record"]["value"]["outcome"], "SUCCEEDED", "simulator final outcome")
            settled = run.w.settle(PROFILE, oid, response, run.worker_proof(PROFILE, oid, "SETTLE"))
            assert_field((settled["state"], settled["existing"]), ("SETTLED", False), "first settlement")
            after = public_snapshot(run, PROFILE, oid)
            check_accounting(after, 0, 1, "SPENT")
            assert_field(after["counts"]["settlements"], 1, "single settlement")
            repeated = run.w.settle(PROFILE, oid, response, run.worker_proof(PROFILE, oid, "SETTLE"))
            assert_field(repeated, {**settled, "existing": True}, "stable settlement")
            after_retry = public_snapshot(run, PROFILE, oid)
            for field in ("resources", "reservations", "counts", "effect_count"):
                assert_field(after_retry[field], after[field], f"retry preserves {field}")
            assert_field(after_retry["effect_count"], 1, "one simulator effect")
            assert_field(audit(run, first, frozen)["attempt_id"], original_attempt, "frozen acceptance binding")

            second = run.fork_operation(PROFILE, second_seed)
            ticket = run.w.prepare(PROFILE, second, run.identity_proof(PROFILE, second))["ticket_id"]
            blocked = attempt(run, PROFILE, ticket)
            assert_field(blocked, {"result": "RESOURCE_EXHAUSTED", "business_rows_unchanged": True,
                                   "nonce_unchanged": True}, "spent capacity blocks independent unit")
            print(json.dumps({
                "passed": True, "profile": PROFILE, "capacity": 1,
                "reserved_spent": [[1, 0], [1, 0], [0, 1], [0, 1]],
                "unknown_retained": True, "outcome": "SUCCEEDED", "stable_settlement": True,
                "settlements": 1, "simulator_effects": 1, "signed_historical_acceptance": True,
                "independent_unit_after_spend": blocked,
            }, sort_keys=True))
        finally:
            run.close()


if __name__ == "__main__":
    main()
