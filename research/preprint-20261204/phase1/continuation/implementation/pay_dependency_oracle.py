#!/usr/bin/env python3
"""Independent PAY dependency oracle over normal, signed CommonW accepts.

The expected set is rebuilt from the PAY action and current authority rows.  It
does not read the candidate dependency declarations (or call the production
derivation/guard) and has no effect/attack/mutant path.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from competition.profiles.w_seed import initialize  # noqa: E402
from competition.support.wire import canonical, raw, strict_verify  # noqa: E402
from competition.w_cases import public_snapshot  # noqa: E402

PAY_MODES = ("CLEAR", "FLAG", "INSUFFICIENT")
PROFILE = "PAY-1"


def _identity(row, namespace, key):
    """Return the authenticated row identity, independently of any op claim."""
    return (namespace, tuple(key), str(row["revision"]), row["ref"])


def _expected_projections(run, op):
    """Reconstruct R(s,A) from current authority state and PAY wire semantics."""
    action = op["action"]
    scope = action["scope"]
    prefix = [scope["domain"], scope["tenant"], scope["scenario"]]
    with run.store.db() as conn:
        def current(namespace, key):
            return run.store.current(conn, PROFILE, namespace, key)

        policy = current("POLICY", prefix)
        task = current("TASK", prefix + [op["task_id"]])
        order_key = prefix + [action["payload"]["order_id"], action["payload"]["stage"]]
        order = current("ORDER", order_key)
        policy_value = policy["record"]["value"]
        history = current("EXPERIENCE", prefix + [policy_value["partition"]])
        behavior = current("BEHAVIOR", prefix + [action["principal"]])

        # PAY's deterministic history rule, reconstructed from rows (not the
        # signed Assessment/Permit and not the implementation's derive call).
        cases = history["record"]["value"]["cases"]
        p = action["payload"]
        cutoff = int(op["assessment"]["value"]["cutoff"])
        task_value = task["record"]["value"]
        feature = (10000 * int(p["amount_minor"])) // int(task_value["max_amount_minor"])
        selected = [c for c in cases if (
            c["scope"] == scope and c["partition"] == policy_value["partition"] and
            c["payer"] == p["payer"] and c["stage"] == p["stage"] and
            c["currency"] == p["currency"] and
            int(c["event_at"]) <= cutoff and int(c["known_at"]) <= cutoff and
            abs(int(c["ratio"]) - feature) <= 1000)]
        selected.sort(key=lambda c: (abs(int(c["ratio"]) - feature), c["case_id"].encode("ascii")))
        selected = selected[:5]
        different = sum(c["action_class"] != "PAY" for c in selected)
        if len(selected) < 3:
            required_review = "LOW_EVIDENCE"
        elif 5 * different >= 4 * len(selected):
            required_review = "ANOMALY"
        else:
            required_review = None

        expected = [
            _identity(policy, "POLICY", prefix),
            _identity(task, "TASK", prefix + [op["task_id"]]),
            _identity(order, "ORDER", order_key),
            _identity(history, "EXPERIENCE", prefix + [policy_value["partition"]]),
            _identity(behavior, "BEHAVIOR", prefix + [action["principal"]]),
        ]
        basis = set(expected)
        actors = run.actors[PROFILE]
        role_map = {"E": ("SOURCE", "SOURCE"), "H": ("HOLDER", "IssueRequest"),
                    "G": ("ISSUER", "Permit"), "X": ("EXECUTOR", "Acceptance"),
                    "U": ("FINANCE", "Authorization")}
        if required_review:
            role_map["V"] = ("ANOMALY", "Review")
        for alias, (role, _purpose) in role_map.items():
            actor = actors[alias]
            key = [actor.kid]
            role_key = prefix + [actor.name, role]
            credentials = (
                _identity(current("KEY", key), "KEY", key),
                _identity(current("ROLE", role_key), "ROLE", role_key),
            )
            expected.extend(credentials)
            if alias in ("H", "E"):
                basis.update(credentials)

        # Preserve the source-envelope edge semantics, while resolving each
        # edge against the current authenticated row rather than trusting it.
        queue = list(order["record"]["value"].get("source_envelope", {}).get("body", {}).get("deps", []))
        source_seen = {}
        seen = {(ns, key) for ns, key, _rev, _ref in expected}
        while queue:
            dep = queue.pop()
            ns, key = dep["namespace"], dep["key"]
            row = current(ns, key)
            actual = _identity(row, ns, key)
            if actual != (ns, tuple(key), str(dep["revision"]), dep["ref"]):
                raise AssertionError("source dependency is not current")
            source_key = (ns, tuple(key))
            prior = source_seen.get(source_key)
            if prior is not None and prior != actual:
                raise AssertionError("inconsistent repeated source dependency")
            source_seen[source_key] = actual
            if source_key not in seen:
                expected.append(actual)
                seen.add(source_key)
            nested = row["record"]["value"].get("source_envelope")
            if nested and prior is None:
                queue.extend(nested["body"].get("deps", []))
    return sorted(set(expected)), sorted(basis.union(source_seen.values())), required_review


def _expected(run, op):
    expected, _, required_review = _expected_projections(run, op)
    return expected, required_review


def _deps(values):
    return sorted((d["namespace"], tuple(d["key"]), str(d["revision"]), d["ref"]) for d in values)


def _run(mode):
    with tempfile.TemporaryDirectory(prefix="pay-dependency-oracle-") as folder:
        run = initialize(Path(folder), pay_mode=mode)
        try:
            op = run.operations[PROFILE]
            expected, review = _expected(run, op)
            ticket = run.w.prepare(PROFILE, op, run.identity_proof(PROFILE, op))
            result = run.w.accept(PROFILE, ticket["ticket_id"], run.accept_proof(PROFILE, ticket["ticket_id"]))
            snap = public_snapshot(run, PROFILE, op["action"]["operation_id"])
            permit = op["permit"]
            # Acceptance verifies the whole chain; additionally verify Permit's
            # actual Ed25519 envelope before comparing its signed body.
            signer = run.actors[PROFILE]["G"]
            strict_verify(signer.pub, raw(permit["sig"], 64), canonical(["ZJJ-SIG-v1", permit["protected"], permit["body"]]))
            permit_deps = _deps(permit["body"]["deps"])
            commit = snap["commit"]["value"]
            commit_deps = _deps(commit["checked_deps"])
            expected_purposes = {review} if review else set()
            actual_purposes = {item["body"]["payload"]["purpose"] for item in op["reviews"]}
            review_match = actual_purposes == expected_purposes
            return {"mode": mode, "passed": (
                result["acceptance_state"] == "COMMITTED" and permit_deps == expected and
                commit_deps == expected and review_match and
                len(expected) == (15 if review is None else 17)),
                "review": review or "NONE", "expected_count": len(expected),
                "permit_count": len(permit_deps), "commit_count": len(commit_deps),
                "permit_match": permit_deps == expected, "commit_match": commit_deps == expected,
                "review_match": review_match,
                "acceptance_state": result["acceptance_state"], "effect_count": snap["effect_count"]}
        finally:
            run.close()


def main():
    results = [_run(mode) for mode in PAY_MODES]
    passed = all(r["passed"] for r in results)
    print(json.dumps({"passed": passed, "modes": results}, sort_keys=True))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
