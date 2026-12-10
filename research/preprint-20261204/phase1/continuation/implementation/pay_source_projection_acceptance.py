#!/usr/bin/env python3
"""Measure how genuine PAY source dependencies enter a fresh CommonW accept."""

import copy
import json
import tempfile
from pathlib import Path

from accepted_projection_matrix import verify_message
from guard_bundle_edges import assert_field, check_acceptance, check_edge_sets
from pay_dependency_oracle import PROFILE, _deps, _expected_projections

from competition.core.trusted_state import prefix
from competition.profiles.w_seed import initialize
from competition.support.wire import b64, canonical, msgref, sortset
from competition.w_cases import public_snapshot


def publish_source_dependencies(run, op, dependencies):
    payload = op["action"]["payload"]
    order_key = prefix(PROFILE) + [payload["order_id"], payload["stage"]]
    with run.store.db() as conn:
        old = run.store.current(conn, PROFILE, "ORDER", order_key)
    record = copy.deepcopy(old["record"])
    value = record["value"]
    envelope = value["source_envelope"]
    envelope["body"]["deps"] = sortset(dependencies)
    envelope["body"]["payload"]["order_revision"] = str(old["revision"] + 1)
    source = run.actors[PROFILE]["E"]
    envelope["sig"] = b64(source.key.sign(canonical(["ZJJ-SIG-v1", envelope["protected"], envelope["body"]])))
    assert_field(verify_message(source, envelope), True, "source signature")
    value["source_ref"] = msgref(envelope)
    ref = run.base.publish(PROFILE, "ORDER", order_key, record)
    with run.store.db() as conn:
        current = run.store.current(conn, PROFILE, "ORDER", order_key)
    assert_field((current["revision"], current["ref"]), (old["revision"] + 1, ref), "source publication")


def publish_source(run, op, aliases):
    dependencies = {}
    with run.store.db() as conn:
        for alias in aliases:
            key = [run.actors[PROFILE][alias].kid]
            row = run.store.current(conn, PROFILE, "KEY", key)
            dependencies[alias] = {
                "namespace": "KEY", "key": key, "revision": str(row["revision"]), "ref": row["ref"],
            }
    publish_source_dependencies(run, op, list(dependencies.values()))
    return dependencies


def run_case(mode, aliases):
    with tempfile.TemporaryDirectory(prefix="pay-source-projection-") as directory:
        run = initialize(Path(directory), pay_mode=mode)
        try:
            original = run.operations[PROFILE]
            before_deps, before_basis, expected_purpose = _expected_projections(run, original)
            published = publish_source(run, original, aliases)
            op = run.fork_operation(PROFILE, original)
            expected_deps, expected_basis, purpose = _expected_projections(run, op)
            assert_field(purpose, expected_purpose, "review purpose after publication")

            # Compare exact non-ORDER rows, since publishing new source evidence
            # legitimately changes the ORDER revision and reference.
            def non_order(rows):
                return {row for row in rows if row[0] != "ORDER"}

            assert_field(non_order(expected_deps), non_order(before_deps), "message set")
            extra_basis = _deps([published["G"]]) if "G" in published else []
            assert_field(non_order(expected_basis), non_order(before_basis).union(extra_basis), "Basis set")
            assert_field(_deps(op["basis"]["value"]["deps"]), expected_basis, "independent Basis")
            assert_field(sorted(review["body"]["payload"]["purpose"] for review in op["reviews"]),
                         [purpose] if purpose else [], "independent review purpose")

            messages = [op[name] for name in (
                "authorization", "issue", "permit", "challenge_request", "challenge", "proof",
            )] + op["reviews"]
            for message in messages:
                assert_field(_deps(message["body"]["deps"]), expected_deps, "independent signed dependencies")

            refs, edges = check_edge_sets(op, run.actors[PROFILE])
            check_acceptance(run, PROFILE, op, refs)
            frozen = public_snapshot(run, PROFILE, op["action"]["operation_id"])["commit"]["value"]
            assert_field(_deps(frozen["checked_deps"]), expected_deps, "independent frozen dependencies")
            return {
                "mode": mode, "source_key_aliases": list(aliases),
                "basis_dependency_delta": len(expected_basis) - len(before_basis),
                "message_dependency_delta": len(expected_deps) - len(before_deps),
                "signed_envelopes": len(messages), "checked_edges": edges, "review_purpose": purpose,
            }
        finally:
            run.close()


if __name__ == "__main__":
    cases = [run_case(mode, aliases) for mode in ("CLEAR", "FLAG", "INSUFFICIENT")
             for aliases in ((), ("E",), ("G",), ("E", "G"))]
    print(json.dumps({"passed": True, "case_count": len(cases), "cases": cases}, sort_keys=True))
