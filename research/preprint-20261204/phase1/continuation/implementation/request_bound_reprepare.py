#!/usr/bin/env python3
"""Positive G7 RequestBoundW re-prepare lifecycle fixtures.

Both cases use a fresh temporary CommonW ledger, genuine participant signatures,
the trusted resolver, and the restricted operation coordinator.  No tool
execution, claim, or settlement is performed.
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import time
from pathlib import Path


REPO = Path(__file__).resolve().parents[5]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from competition.application.operation_orchestrator import OperationOrchestrator  # noqa: E402
from competition.application.request_bound_w import RequestBoundW  # noqa: E402
from competition.application.trusted_action_resolver import (  # noqa: E402
    AUTH_DOMAIN,
    TrustedActionResolver,
)
from competition.core.trusted_state import prefix  # noqa: E402
from competition.profiles.w_seed import initialize  # noqa: E402
from competition.support.wire import b64, canonical, require  # noqa: E402
from competition.tests.renewal_fixtures import P, refresh_short  # noqa: E402
from competition.tests.resolver_fixtures import approve_in_lab  # noqa: E402


def _auth(run, resolver, proposal):
    now = int(time.time())
    claim = {
        "profile": P,
        "task_id": resolver.task_id,
        "proposal": proposal,
        "iat": str(now),
        "exp": str(now + 60),
    }
    return {
        "claim": claim,
        "signature": b64(
            run.actors[P]["H"].key.sign(canonical([AUTH_DOMAIN, claim]))
        ),
    }


def _resolver(run):
    resolver = TrustedActionResolver(run.store, run.operations[P]["task_id"])
    # Constructing the boundary is itself part of the public lifecycle under test.
    bound = RequestBoundW(run.w, resolver.requests)
    run.w = bound
    flow = OperationOrchestrator(bound, resolver.requests)
    return resolver, flow


def _current(run, namespace, key):
    with run.store.db() as conn:
        row = run.store.current(conn, P, namespace, key)
    return {"revision": str(row["revision"]), "ref": row["ref"]}


def _frozen(run, operation):
    with run.store.db() as conn:
        row = conn.execute(
            "SELECT frozen FROM w_operation WHERE profile=? AND oid=?",
            (P, operation["action"]["operation_id"]),
        ).fetchone()
    require(row is not None, "FIXTURE_OPERATION")
    return json.loads(row[0])


def _case_short_reprepare():
    with tempfile.TemporaryDirectory(prefix="g7-bound-renewal-") as folder:
        run = initialize(Path(folder))
        try:
            resolver, flow = _resolver(run)
            proposal = {"request_id": "g7-short", "unit_id": "unit-a", "route": "INSPECT"}
            row = resolver.resolve(proposal, _auth(run, resolver, proposal))
            original = approve_in_lab(run, row)

            flow.freeze_approved(row["key"], original)
            saved = resolver.requests.load(row["key"])
            require(saved["version"] == 1, "INITIAL_SUBMISSION_VERSION")
            old_ticket = run.w.prepare(
                P, original, run.identity_proof(P, original)
            )
            fresh = refresh_short(run, original)
            updated = flow.replace_pending(
                row["key"], fresh, saved["version"], saved["request_ref"]
            )
            require(updated["version"] == 2, "SUBMISSION_VERSION")
            for field, value in original.items():
                if field not in {"challenge_request", "challenge", "proof"}:
                    require(updated["op"][field] == value, "FROZEN_AUTHORITY")
            # The old prepared ticket is deliberately not accepted after replacement.
            require(run.w.counts()["accepts"] == 0, "NO_PRIOR_ACCEPT")
            new_ticket = run.w.prepare(P, fresh, run.identity_proof(P, fresh))
            require(new_ticket["ticket_id"] != old_ticket["ticket_id"], "FRESH_TICKET")
            require(
                fresh["action"]["operation_id"] == original["action"]["operation_id"],
                "SAME_OPERATION",
            )
            accepted = run.w.accept(
                P, new_ticket["ticket_id"], run.accept_proof(P, new_ticket["ticket_id"])
            )
            require(accepted["acceptance_state"] == "COMMITTED", "REPREPARE_COMMIT")
            counts = run.w.counts()
            require(counts["accepts"] == 1, "ONE_COMMIT")
            require(
                counts["attempts"] == 0
                and counts["exec_invocations"] == 0
                and counts["settlements"] == 0,
                "NO_EFFECTS",
            )
            return {
                "passed": True,
                "submission_version": updated["version"],
                "old_ticket_prepared": bool(old_ticket),
                "prior_accepts": 0,
                "accepts": counts["accepts"],
                "effects": 0,
            }
        finally:
            run.close()


def _case_policy_revision():
    with tempfile.TemporaryDirectory(prefix="g7-bound-policy-") as folder:
        run = initialize(Path(folder))
        try:
            resolver, flow = _resolver(run)
            policy_key = prefix(P)
            proposal_one = {"request_id": "g7-policy-before", "unit_id": "unit-a", "route": "INSPECT"}
            row_one = resolver.resolve(proposal_one, _auth(run, resolver, proposal_one))
            op_one = approve_in_lab(run, row_one)
            flow.freeze_approved(row_one["key"], op_one)
            old_ticket = run.w.prepare(P, op_one, run.identity_proof(P, op_one))
            old_saved = resolver.requests.load(row_one["key"])
            old_op = copy.deepcopy(old_saved["op"])
            old_deps = copy.deepcopy(old_op["deps"])
            policy_before = _current(run, "POLICY", policy_key)
            task_key = policy_key + [resolver.task_id]
            task_before = _current(run, "TASK", task_key)
            require(old_op["ctx"]["policy_ref"] == policy_before["ref"], "OLD_POLICY_DEP")
            require(old_op["basis"]["value"]["task_ref"] == task_before["ref"], "OLD_TASK_DEP")
            require(len(old_deps) > 0, "OLD_DEPS")

            with run.store.db() as conn:
                policy = copy.deepcopy(run.store.current(conn, P, "POLICY", policy_key)["record"])
                task = copy.deepcopy(run.store.current(conn, P, "TASK", task_key)["record"])
            policy["value"]["policy_revision"] = "2"
            policy_ref = run.base.publish(P, "POLICY", policy_key, policy)
            task["value"]["policy_ref"] = policy_ref
            task["value"]["task_revision"] = "2"
            task_ref = run.base.publish(P, "TASK", task_key, task)
            require(_current(run, "POLICY", policy_key)["revision"] == "2", "POLICY_REVISION_2")
            require(_current(run, "TASK", task_key)["revision"] == "2", "TASK_REVISION_2")

            proposal_two = {"request_id": "g7-policy-after", "unit_id": "unit-a", "route": "INSPECT"}
            row_two = resolver.resolve(proposal_two, _auth(run, resolver, proposal_two))
            op_two = approve_in_lab(run, row_two)
            require(op_two["action"]["operation_id"] != op_one["action"]["operation_id"], "DISTINCT_OPERATION")
            ticket_two = flow.prepare_approved(
                row_two["key"], op_two, run.identity_proof(P, op_two)
            )
            accepted = flow.accept(
                ticket_two["ticket_id"], run.accept_proof(P, ticket_two["ticket_id"])
            )
            require(accepted["acceptance_state"] == "COMMITTED", "NEW_POLICY_COMMIT")
            require(run.w.counts()["accepts"] == 1, "NO_PRIOR_ACCEPT")
            new_frozen = _frozen(run, op_two)
            new_deps = new_frozen["commit"]["value"]["checked_deps"]
            policy_dep = next(d for d in new_deps if d["namespace"] == "POLICY")
            task_dep = next(d for d in new_deps if d["namespace"] == "TASK")
            require(policy_dep["revision"] == "2" and policy_dep["ref"] == policy_ref, "NEW_POLICY_DEP")
            require(task_dep["revision"] == "2" and task_dep["ref"] == task_ref, "NEW_TASK_DEP")
            require(
                {d["ref"] for d in new_deps}
                == {
                    dep.get("ref") if isinstance(dep, dict) else dep
                    for dep in op_two["deps"]
                },
                "SIGNED_DEPENDENCIES",
            )
            require(old_op["ctx"]["policy_ref"] != policy_ref, "OLD_POLICY_STILL_FROZEN")
            require(resolver.requests.load(row_one["key"])["op"] == old_op, "OLD_FROZEN_UNCHANGED")
            require(run.w.counts()["accepts"] == 1, "ONE_COMMIT")
            counts = run.w.counts()
            require(
                counts["attempts"] == 0
                and counts["exec_invocations"] == 0
                and counts["settlements"] == 0,
                "NO_EFFECTS",
            )
            return {
                "passed": True,
                "old_prepared": bool(old_ticket),
                "old_frozen_unchanged": True,
                "policy_revision": "2",
                "task_revision": "2",
                "new_dependency_binding": True,
                "accepts": counts["accepts"],
                "effects": 0,
            }
        finally:
            run.close()


def main():
    result = {"passed": False, "cases": {}}
    for name, case in (("short_reprepare", _case_short_reprepare), ("policy_revision", _case_policy_revision)):
        try:
            result["cases"][name] = case()
        except Exception as exc:  # Stable machine-readable blocker, without sensitive values.
            code = getattr(exc, "code", None)
            result["cases"][name] = {
                "passed": False,
                "blocker": code or type(exc).__name__,
            }
    result["passed"] = all(item.get("passed") for item in result["cases"].values())
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
