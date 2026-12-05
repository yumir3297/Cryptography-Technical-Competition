#!/usr/bin/env python3
"""Independent G7 scene dependency oracle over normal IND/MED accepts.

The expected set is rebuilt directly from the seeded authority rows and the
scene binding constants.  It deliberately does not call ``derive`` or read
the candidate operation dependency declaration.  The fixture only prepares
and accepts; it never claims, executes, settles, or invokes a tool effect.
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
from competition.support.scene_contract import PROFILES, ROLES  # noqa: E402
from competition.support.wire import canonical, raw, strict_verify  # noqa: E402
from competition.w_cases import public_snapshot  # noqa: E402


CASES = (
    ("IND-NORMAL", "IND-DEMO-1", "DEMO_NORMAL"),
    ("IND-INSPECT", "IND-DEMO-1", "DEMO_UNCERTAIN"),
    ("MED", "MED-DEMO-1", "DEMO_A"),
)


def _identity(row, namespace, key):
    return (namespace, tuple(key), str(row["revision"]), row["ref"])


def _expected(run, profile, op):
    """Build the four scene authority coordinates and authenticated grants."""
    action = op["action"]
    scope = action["scope"]
    prefix = [scope["domain"], scope["tenant"], scope["scenario"]]
    payload = action["payload"]
    scene_ns = PROFILES[profile][2]
    scene_key = (
        prefix + [payload["line_id"], payload["unit_id"]]
        if profile == "IND-DEMO-1"
        else prefix + [payload["synthetic_patient_id"], payload["encounter_id"]]
    )
    with run.store.db() as conn:
        def current(namespace, key):
            return run.store.current(conn, profile, namespace, key)

        policy = current("POLICY", prefix)
        task = current("TASK", prefix + [op["task_id"]])
        scene = current(scene_ns, scene_key)
        behavior = current("BEHAVIOR", prefix + [action["principal"]])
        expected = [
            _identity(policy, "POLICY", prefix),
            _identity(task, "TASK", prefix + [op["task_id"]]),
            _identity(scene, scene_ns, scene_key),
            _identity(behavior, "BEHAVIOR", prefix + [action["principal"]]),
        ]

        # H/E/G/X/U always participate.  INSPECT adds V for IND; MED always
        # requires its clinical reviewer.  READER is a separate authority row,
        # because every listed subject reads the scene/business data.
        aliases = ["H", "E", "G", "X", "U"]
        needs_review = profile == "MED-DEMO-1" or payload.get("route") == "INSPECT"
        if needs_review:
            aliases.append("V")
        for alias in aliases:
            actor = run.actors[profile][alias]
            key_key = [actor.kid]
            role_key = prefix + [actor.name, ROLES[profile][alias]]
            expected.extend((
                _identity(current("KEY", key_key), "KEY", key_key),
                _identity(current("ROLE", role_key), "ROLE", role_key),
            ))
            reader_key = prefix + [actor.name, "READER"]
            if alias != "E" and (alias != "V" or needs_review):
                expected.append(_identity(current("ROLE", reader_key), "ROLE", reader_key))
    review = "CLINICAL_REVIEW" if profile == "MED-DEMO-1" else ("QUALITY_REVIEW" if needs_review else None)
    return sorted(set(expected)), review, scene_key


def _deps(values):
    return sorted((d["namespace"], tuple(d["key"]), str(d["revision"]), d["ref"]) for d in values)


def _run(label, profile, scene_label):
    with tempfile.TemporaryDirectory(prefix="scene-dependency-oracle-") as folder:
        kwargs = {"ind_label": scene_label} if profile == "IND-DEMO-1" else {}
        run = initialize(Path(folder), **kwargs)
        try:
            op = run.operations[profile]
            expected, review, scene_key = _expected(run, profile, op)
            ticket = run.w.prepare(profile, op, run.identity_proof(profile, op))
            result = run.w.accept(profile, ticket["ticket_id"], run.accept_proof(profile, ticket["ticket_id"]))
            snap = public_snapshot(run, profile, op["action"]["operation_id"])
            permit = op["permit"]
            signer = run.actors[profile]["G"]
            strict_verify(signer.pub, raw(permit["sig"], 64), canonical([
                "ZJJ-SIG-v1", permit["protected"], permit["body"]
            ]))
            permit_deps = _deps(permit["body"]["deps"])
            commit_deps = _deps(snap["commit"]["value"]["checked_deps"])
            actual_purposes = {item["body"]["payload"]["purpose"] for item in op["reviews"]}
            expected_purposes = {review} if review else set()
            count = 21 if review else 18
            passed = all((
                result["acceptance_state"] == "COMMITTED",
                permit_deps == expected,
                commit_deps == expected,
                actual_purposes == expected_purposes,
                len(expected) == count,
                snap["effect_count"] == 0,
            ))
            return {
                "case": label, "profile": profile, "scene_key": scene_key,
                "passed": passed, "review": review or "NONE",
                "expected_count": len(expected), "permit_count": len(permit_deps),
                "commit_count": len(commit_deps), "permit_match": permit_deps == expected,
                "commit_match": commit_deps == expected,
                "review_match": actual_purposes == expected_purposes,
                "acceptance_state": result["acceptance_state"], "effect_count": snap["effect_count"],
            }
        finally:
            run.close()


def main():
    results = [_run(*case) for case in CASES]
    passed = all(item["passed"] for item in results)
    print(json.dumps({"passed": passed, "cases": results}, sort_keys=True))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
