#!/usr/bin/env python3
"""Observe two legitimate CommonW/POLICY schedules on local fixture ledgers."""

import argparse
import copy
import json
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from competition.support.wire import ProtocolError  # noqa: E402
from shared_policy_positive import PROFILE, _current, _operation_row, initialize, prefix  # noqa: E402

WAIT_SECONDS = 10


def await_event(event, label):
    if not event.wait(WAIT_SECONDS):
        raise RuntimeError(f"Timed out waiting for {label}")


def ordered_contention(store, first, actions):
    """Order SQLite writer admission without changing transaction contents."""
    original_tx = store.tx
    owner = threading.local()
    first_has_lock = threading.Event()
    second_at_tx = threading.Event()
    admitted = []

    @contextmanager
    def observe_tx():
        if not hasattr(owner, "role") or owner.entered:
            with original_tx() as connection:
                yield connection
            return

        owner.entered = True
        if owner.role != first:
            await_event(first_has_lock, "first writer admission")
            second_at_tx.set()
        with original_tx() as connection:
            admitted.append(owner.role)
            if owner.role == first:
                first_has_lock.set()
                await_event(second_at_tx, "second transaction invocation")
            yield connection

    def invoke(role):
        owner.role = role
        owner.entered = False
        try:
            return actions[role]()
        except ProtocolError as error:
            return {"code": error.code}

    with patch.object(store, "tx", observe_tx):
        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = {role: pool.submit(invoke, role) for role in actions}
            results = {role: work.result(timeout=2 * WAIT_SECONDS) for role, work in pending.items()}
    return admitted, results


def journal_order(run, operation, policy_ref):
    """Recover committed order from the shared writer journal."""
    order = []
    with run.store.db() as connection:
        rows = connection.execute(
            "SELECT kind,operation_id,blob FROM a_journal WHERE profile=? ORDER BY seq",
            (PROFILE,),
        )
        for row in rows:
            if row["kind"] == "W_COMMIT" and row["operation_id"] == operation:
                order.append("accept")
            if row["kind"] == "CONTROL" and json.loads(row["blob"])["ref"] == policy_ref:
                order.append("publish")
    return order


def run_schedule(first):
    with tempfile.TemporaryDirectory(prefix="policy-acceptance-concurrency-") as folder:
        run = initialize(Path(folder))
        try:
            op = run.operations[PROFILE]
            operation = op["action"]["operation_id"]
            policy_key = prefix(PROFILE)
            before = _current(run, "POLICY", policy_key)
            with run.store.db() as connection:
                policy = copy.deepcopy(run.store.current(connection, PROFILE, "POLICY", policy_key)["record"])
            policy["value"]["policy_revision"] = "2"
            ticket = run.w.prepare(PROFILE, op, run.identity_proof(PROFILE, op))["ticket_id"]
            proof = run.accept_proof(PROFILE, ticket)

            admitted, results = ordered_contention(run.store, first, {
                "accept": lambda: run.w.accept(PROFILE, ticket, proof),
                "publish": lambda: run.base.publish(PROFILE, "POLICY", policy_key, policy),
            })
            publication = results["publish"]
            result = results["accept"]
            after = _current(run, "POLICY", policy_key)
            order = journal_order(run, operation, publication)
            counts = run.w.counts()
            frozen_dep = None
            if result.get("acceptance_state") == "COMMITTED":
                frozen = _operation_row(run, operation)["commit"]["value"]
                policy_dep = next(dep for dep in frozen["checked_deps"] if dep["namespace"] == "POLICY")
                frozen_dep = {key: policy_dep[key] for key in ("revision", "ref")}
            expected_accepts = int(first == "accept")
            expected_order = ["accept", "publish"] if expected_accepts else ["publish"]
            passed = all((
                admitted == ([first, "publish"] if expected_accepts else [first, "accept"]),
                order == expected_order,
                before["revision"] == "1",
                after == {"ref": publication, "revision": "2"},
                frozen_dep == (before if expected_accepts else None),
                result.get("code") == (None if expected_accepts else "STALE"),
                (counts["accepts"], counts["outbox"], counts["attempts"], counts["exec_invocations"])
                == (expected_accepts, expected_accepts, 0, 0),
            ))
            return {
                "passed": passed,
                "first": first,
                "writer_admission": admitted,
                "journal_order": order,
                "acceptance": result.get("acceptance_state") or result.get("code"),
                "frozen_policy_revision": frozen_dep["revision"] if frozen_dep else None,
                "current_policy_revision": after["revision"],
                "accepts": counts["accepts"],
                "outbox": counts["outbox"],
                "effect_count": counts["exec_invocations"],
            }
        finally:
            run.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=3, help="independent ledgers per writer order")
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("--repetitions must be at least 1")
    schedules = [
        run_schedule(first)
        for first in ("accept", "publish")
        for _ in range(args.repetitions)
    ]
    passed = all(item["passed"] for item in schedules)
    print(json.dumps({"passed": passed, "schedules": schedules}, sort_keys=True))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
