#!/usr/bin/env python3
"""Positive G5 fixture: two valid accepts across one trusted POLICY revision.

The fixture keeps both operations on the same IND CommonW ledger and the
same actual POLICY key.  A is accepted against POLICY revision 1; C then
publishes a legitimate revision 2 of that policy and refreshes the task's
policy binding; B is freshly derived and accepted against revision 2.  Only
prepare/accept and trusted C publications are exercised, so no tool effect is
called.
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
from pathlib import Path


REPO = Path(__file__).resolve().parents[5]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from competition.core.trusted_state import prefix  # noqa: E402
from competition.profiles.w_scenarios import register_ind_unit  # noqa: E402
from competition.profiles.w_seed import initialize  # noqa: E402
from competition.support.wire import require  # noqa: E402


PROFILE = "IND-DEMO-1"


def _operation_row(run, operation_id):
    with run.store.db() as conn:
        row = conn.execute(
            "SELECT frozen FROM w_operation WHERE profile=? AND oid=?",
            (PROFILE, operation_id),
        ).fetchone()
    require(row is not None, "FIXTURE_OPERATION")
    return json.loads(row[0])


def _current(run, namespace, key):
    with run.store.db() as conn:
        current = run.store.current(conn, PROFILE, namespace, key)
    return {"revision": str(current["revision"]), "ref": current["ref"]}


def _accept(run, operation):
    ticket = run.w.prepare(
        PROFILE, operation, run.identity_proof(PROFILE, operation)
    )
    return run.w.accept(
        PROFILE, ticket["ticket_id"], run.accept_proof(PROFILE, ticket["ticket_id"])
    )


def _deps_match_current(run, frozen):
    return all(
        _current(run, dep["namespace"], dep["key"])
        == {"revision": dep["revision"], "ref": dep["ref"]}
        for dep in frozen["checked_deps"]
    )


def main():
    with tempfile.TemporaryDirectory(prefix="shared-policy-positive-") as folder:
        run = initialize(Path(folder))
        try:
            original = run.operations[PROFILE]
            policy_key = prefix(PROFILE)

            first = _accept(run, original)
            require(first["acceptance_state"] == "COMMITTED", "FIXTURE_A_COMMIT")
            a_frozen = _operation_row(run, original["action"]["operation_id"])
            a_deps = a_frozen["commit"]["value"]["checked_deps"]
            require(
                {d["namespace"] for d in a_deps} >= {"POLICY", "TASK"},
                "FIXTURE_A_POLICY_TASK_DEPS",
            )
            a_policy_dep = next(d for d in a_deps if d["namespace"] == "POLICY")
            require(a_policy_dep["revision"] == "1", "FIXTURE_A_POLICY_REVISION")
            require(a_policy_dep["key"] == policy_key, "FIXTURE_A_POLICY_KEY")
            require(
                {"revision": a_policy_dep["revision"], "ref": a_policy_dep["ref"]}
                == _current(run, "POLICY", policy_key),
                "FIXTURE_A_POLICY_CURRENT",
            )

            # C registers a second genuine business object before the policy
            # update; its task binding is refreshed before the chain is re-issued.
            second_seed = register_ind_unit(run)
            require(
                second_seed["action"]["payload"]["unit_id"]
                != original["action"]["payload"]["unit_id"],
                "FIXTURE_DISTINCT_UNIT",
            )

            # C's normal publication face advances the same POLICY key.
            second_task_key = policy_key + [second_seed["task_id"]]
            with run.store.db() as conn:
                policy = copy.deepcopy(run.store.current(conn, PROFILE, "POLICY", policy_key)["record"])
                task = copy.deepcopy(run.store.current(conn, PROFILE, "TASK", second_task_key)["record"])
            policy["value"]["policy_revision"] = "2"
            policy_ref = run.base.publish(PROFILE, "POLICY", policy_key, policy)
            task["value"]["policy_ref"] = policy_ref
            task["value"]["task_revision"] = "2"
            task_ref = run.base.publish(PROFILE, "TASK", second_task_key, task)
            require(_current(run, "POLICY", policy_key) == {"revision": "2", "ref": policy_ref},
                    "FIXTURE_POLICY_REVISION_2")
            require(_current(run, "TASK", second_task_key) == {"revision": "2", "ref": task_ref},
                    "FIXTURE_TASK_REVISION_2")

            # B is an independently issued, genuine chain on the same ledger.
            second = run.fork_operation(PROFILE, second_seed)
            require(second["action"]["operation_id"] != original["action"]["operation_id"],
                    "FIXTURE_DISTINCT_OPERATION")
            second_result = _accept(run, second)
            require(second_result["acceptance_state"] == "COMMITTED", "FIXTURE_B_COMMIT")
            b_frozen = _operation_row(run, second["action"]["operation_id"])
            b_deps = b_frozen["commit"]["value"]["checked_deps"]
            b_policy_dep = next(d for d in b_deps if d["namespace"] == "POLICY")
            require(b_policy_dep["key"] == policy_key, "FIXTURE_B_POLICY_KEY")
            require(b_policy_dep["revision"] == "2", "FIXTURE_B_POLICY_REVISION")
            require(b_policy_dep["ref"] == policy_ref, "FIXTURE_B_POLICY_REF")
            require(_deps_match_current(run, b_frozen["commit"]["value"]),
                    "FIXTURE_B_CURRENT_DEPS")

            # A's historical COMMIT record remains frozen after C and B.
            require(_operation_row(run, original["action"]["operation_id"]) == a_frozen,
                    "FIXTURE_A_FROZEN")
            require(
                next(d for d in a_deps if d["namespace"] == "POLICY")["ref"] != policy_ref,
                "FIXTURE_A_OLD_POLICY_REF",
            )
            counts = run.w.counts()
            require(
                (counts["accepts"], counts["outbox"], counts["attempts"],
                 counts["exec_invocations"], counts["settlements"])
                == (2, 2, 0, 0, 0),
                "FIXTURE_COUNTS",
            )

            result = {
                "passed": True,
                "profile": PROFILE,
                "ledger": "shared CommonW IND-DEMO-1 ledger",
                "policy_key": policy_key,
                "schedules": {
                    "A_before_C": {
                        "operation_id": original["action"]["operation_id"],
                        "acceptance_state": first["acceptance_state"],
                        "policy_revision": "1",
                        "policy_key": a_policy_dep["key"],
                        "policy_ref": a_policy_dep["ref"],
                        "commit_checked_deps": len(a_deps),
                        "commit_frozen_after_C_and_B": True,
                    },
                    "C_policy_revision_2": {
                        "policy_key": policy_key,
                        "policy_ref": policy_ref,
                        "task_ref": task_ref,
                        "policy_revision": "2",
                    },
                    "B_after_C": {
                        "operation_id": second["action"]["operation_id"],
                        "acceptance_state": second_result["acceptance_state"],
                        "policy_revision": "2",
                        "policy_key": b_policy_dep["key"],
                        "policy_ref": b_policy_dep["ref"],
                        "commit_checked_deps": len(b_deps),
                        "current_dependency_binding": True,
                    },
                },
                "counts": counts,
                "scope": "same temporary CommonW ledger; no effect endpoint called",
            }
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        finally:
            run.close()


if __name__ == "__main__":
    main()
