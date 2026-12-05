#!/usr/bin/env python3
"""Check CommonW rollback for local authority and clock availability faults."""

import json
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from competition.core.event_clock import MAX_AGE_NS  # noqa: E402
from competition.core.trusted_state import enc, prefix  # noqa: E402
from competition.profiles.w_seed import initialize  # noqa: E402
from competition.support.wire import ProtocolError  # noqa: E402

PROFILES = ("PAY-1", "IND-DEMO-1", "MED-DEMO-1")
GUARDED_TABLES = (
    "w_meta", "w_operation", "w_intent", "w_consumed", "w_mutable",
    "w_resource", "w_reservation", "w_flight", "w_outbox",
)
EXPECTED = {
    "coverage_unreadable": "DENY_COVERAGE_UNKNOWN",
    "source_unreadable": "STATE_UNAVAILABLE",
    "clock_interval_unknown": "CLOCK_UNKNOWN",
}


def state(run, nonce):
    with run.store.db() as connection:
        rows = {
            table: frozenset(tuple(row) for row in connection.execute(f"SELECT * FROM {table}"))
            for table in GUARDED_TABLES
        }
        nonce_used = connection.execute("SELECT used FROM w_nonce WHERE nonce=?", (nonce,)).fetchone()[0]
    return rows, nonce_used


@contextmanager
def unavailable_row(run, table, predicate, params):
    """Withhold one row from the test ledger, then restore its exact contents."""
    with run.store.tx() as connection:
        row = connection.execute(f"SELECT * FROM {table} WHERE {predicate}", params).fetchone()
        if row is None:
            raise ValueError("Expected one seeded authority row")
        placeholders = ", ".join("?" for _ in row)
        connection.execute(f"DELETE FROM {table} WHERE {predicate}", params)
    try:
        yield
    finally:
        with run.store.tx() as connection:
            connection.execute(f"INSERT INTO {table} VALUES ({placeholders})", tuple(row))


@contextmanager
def delayed_final_guard(run):
    verify = run.w.guard.verify
    count = 0

    def verify_and_delay(*args):
        nonlocal count
        checked = verify(*args)
        count += 1
        if count == 2:
            time.sleep(MAX_AGE_NS / 1_000_000_000 + 0.02)
        return checked

    with patch.object(run.w.guard, "verify", verify_and_delay):
        yield
    if count != 2:
        raise ValueError(f"Expected two guard calls, observed {count}")


def availability_fault(run, profile, op, fault):
    if fault == "clock_interval_unknown":
        return delayed_final_guard(run)
    if fault == "coverage_unreadable":
        return unavailable_row(
            run, "a_deny_range", "profile=? AND operation_id=? AND basis_ref=?",
            (profile, op["action"]["operation_id"], op["ctx"]["basis_ref"]),
        )
    if profile == "PAY-1":
        payload = op["action"]["payload"]
        namespace, key = "ORDER", prefix(profile) + [payload["order_id"], payload["stage"]]
    else:
        namespace, key = "EVIDENCE", op["scene_key"]
    return unavailable_row(
        run, "a_current", "profile=? AND namespace=? AND key=?", (profile, namespace, enc(key)),
    )


def run_case(profile, fault):
    with tempfile.TemporaryDirectory(prefix="acceptance-unknown-matrix-") as folder:
        run = initialize(Path(folder))
        try:
            op = run.operations[profile]
            ticket = run.w.prepare(profile, op, run.identity_proof(profile, op))["ticket_id"]
            proof = run.accept_proof(profile, ticket)
            nonce = proof["claim"]["nonce"]
            before_rows, before_nonce_used = state(run, nonce)
            rejected = None
            with availability_fault(run, profile, op, fault):
                try:
                    run.w.accept(profile, ticket, proof)
                except ProtocolError as error:
                    rejected = error.code
                rejected_rows, rejected_nonce_used = state(run, nonce)
            restored_rows, restored_nonce_used = state(run, nonce)
            fresh_proof = run.accept_proof(profile, ticket)
            restored = run.w.accept(profile, ticket, fresh_proof)
            counts = run.w.counts()
            checks = {
                "observed_expected_unknown": rejected == EXPECTED[fault],
                "accepted_state_unchanged": before_rows == rejected_rows == restored_rows,
                "nonce_consumption_rolled_back": before_nonce_used == rejected_nonce_used == restored_nonce_used == 0,
                "restored_normal_acceptance": restored["acceptance_state"] == "COMMITTED",
                "one_acceptance_and_outbox_no_effect": (
                    counts["accepts"], counts["outbox"], counts["attempts"], counts["exec_invocations"],
                ) == (1, 1, 0, 0),
            }
            return {
                "profile": profile, "fault": fault, "expected_code": EXPECTED[fault],
                "observed_code": rejected, "after_recovery": restored["acceptance_state"],
                "checks": checks, "passed": all(checks.values()),
            }
        finally:
            run.close()


def main():
    cases = [run_case(profile, fault) for profile in PROFILES for fault in EXPECTED]
    passed = all(case["passed"] for case in cases)
    print(json.dumps({"case_count": len(cases), "passed": passed, "cases": cases}, sort_keys=True))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
