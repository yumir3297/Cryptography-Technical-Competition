#!/usr/bin/env python3
"""Compare the bounded PAY worklist semantics with an independent set rule."""

import itertools
import json
import tempfile
from pathlib import Path

from competition.core.trusted_state import prefix
from competition.profiles.w_seed import initialize
from competition.w_cases import public_snapshot

from guard_bundle_edges import assert_field, check_acceptance, check_edge_sets
from pay_dependency_oracle import PROFILE, _deps, _expected_projections
from pay_source_projection_acceptance import publish_source_dependencies


def walk(root, with_same_source, limit):
    queue = list(root)
    seen = set()
    while queue:
        if len(seen) >= limit:
            return "LIMIT", seen
        item = queue.pop()
        if item in seen:
            continue
        seen.add(item)
        if item in with_same_source:
            queue.extend(root)
    return "COMPLETE", seen


def verify_worklist_rule():
    cases = 0
    for size in range(9):
        root = tuple(range(size))
        for bits in itertools.product((False, True), repeat=size):
            nested = {item for item, present in zip(root, bits) if present}
            for limit in range(1, 10):
                verdict, seen = walk(root, nested, limit)
                completes = size < limit or (size == limit and not nested)
                assert_field(verdict == "COMPLETE", completes, "bounded worklist verdict")
                assert_field(seen <= set(root), True, "no newly introduced coordinate")
                if completes:
                    assert_field(seen, set(root), "exact completed closure")
                cases += 1
    root = tuple(range(64))
    assert_field(walk(root, set(), 64), ("COMPLETE", set(root)), "64 coordinates")
    for item in root:
        assert_field(walk(root, {item}, 64), ("LIMIT", set(root)), "64 coordinates with a repeated list")
    verdict, seen = walk(tuple(range(65)), set(), 64)
    assert_field((verdict, len(seen)), ("LIMIT", 64), "65 coordinates")
    return {"exhaustive_small_cases": cases, "limit": 64, "abstract_boundary_cases": 66}


def accept_current_source(size):
    with tempfile.TemporaryDirectory(prefix="pay-source-boundary-") as directory:
        run = initialize(Path(directory), pay_mode="CLEAR")
        try:
            seed = run.operations[PROFILE]
            action = seed["action"]
            key_prefix = prefix(PROFILE)
            with run.store.db() as conn:
                record = run.store.current(conn, PROFILE, "BEHAVIOR", key_prefix + [action["principal"]])["record"]
            deps = []
            for index in range(size):
                key = key_prefix + [f"closure-control-{index:02d}"]
                ref = run.base.publish(PROFILE, "BEHAVIOR", key, record)
                deps.append({"namespace": "BEHAVIOR", "key": key, "revision": "1", "ref": ref})

            publish_source_dependencies(run, seed, deps)
            op = run.fork_operation(PROFILE, seed)
            expected_deps, expected_basis, purpose = _expected_projections(run, op)
            assert_field(purpose, None, "CLEAR review purpose")
            for actual in (expected_deps, expected_basis):
                assert_field(set(_deps(deps)) <= set(actual), True, "all source rows present")
            assert_field(_deps(op["basis"]["value"]["deps"]), expected_basis, "independent Basis")
            for field in ("authorization", "issue", "permit", "challenge_request", "challenge", "proof"):
                assert_field(_deps(op[field]["body"]["deps"]), expected_deps, f"{field} dependencies")
            refs, edges = check_edge_sets(op, run.actors[PROFILE])
            check_acceptance(run, PROFILE, op, refs)
            frozen = public_snapshot(run, PROFILE, op["action"]["operation_id"])["commit"]["value"]
            assert_field(_deps(frozen["checked_deps"]), expected_deps, "independent frozen dependencies")
            return {"source_rows": len(deps), "basis_rows": len(expected_basis),
                    "frozen_rows": len(expected_deps), "checked_edges": edges}
        finally:
            run.close()


if __name__ == "__main__":
    print(json.dumps({
        "passed": True,
        "abstract": verify_worklist_rule(),
        "native": [accept_current_source(size) for size in (63, 64)],
    }, sort_keys=True))
