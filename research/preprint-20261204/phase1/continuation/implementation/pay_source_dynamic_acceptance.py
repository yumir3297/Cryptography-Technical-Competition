#!/usr/bin/env python3
"""Verify genuine PAY reissuance after a source-only authority row changes."""

import json
import tempfile
from pathlib import Path

from acceptance_deny_matrix import attempt
from guard_bundle_edges import assert_field, check_acceptance, check_edge_sets
from pay_dependency_oracle import PROFILE, _deps, _expected_projections
from pay_source_projection_acceptance import publish_source_dependencies

from competition.core.trusted_state import prefix
from competition.profiles.w_seed import initialize
from competition.w_cases import public_snapshot


def run_case(mode):
    with tempfile.TemporaryDirectory(prefix="pay-source-dynamic-") as directory:
        run = initialize(Path(directory), pay_mode=mode)
        try:
            seed = run.operations[PROFILE]
            key = prefix(PROFILE) + ["source-dynamic-control"]
            record = {
                "version": "2.6", "profile": PROFILE, "kind": "BEHAVIOR_STATE",
                "scope": seed["action"]["scope"],
                "value": {"accepted_count": "0", "count_cap": "32", "inflight": []},
            }
            ref = run.base.publish(PROFILE, "BEHAVIOR", key, record)
            dep = {"namespace": "BEHAVIOR", "key": key, "revision": "1", "ref": ref}
            publish_source_dependencies(run, seed, [dep])
            original = run.fork_operation(PROFILE, seed)
            original_deps, original_basis, original_purpose = _expected_projections(run, original)
            assert_field(set(_deps([dep])) <= set(original_deps) & set(original_basis), True, "initial source row")
            ticket = run.w.prepare(PROFILE, original, run.identity_proof(PROFILE, original))["ticket_id"]

            record["value"]["count_cap"] = "33"
            new_ref = run.base.publish(PROFILE, "BEHAVIOR", key, record)
            assert_field(new_ref != ref, True, "new authority reference")
            assert_field(attempt(run, PROFILE, ticket), {
                "result": "STALE", "business_rows_unchanged": True, "nonce_unchanged": True,
            }, "legitimate update closes old preparation")

            updated = {**dep, "revision": "2", "ref": new_ref}
            publish_source_dependencies(run, seed, [updated])
            new_op = run.fork_operation(PROFILE, seed)
            assert_field(new_op["action"]["operation_id"] != original["action"]["operation_id"],
                         True, "fresh operation")
            expected_deps, expected_basis, purpose = _expected_projections(run, new_op)
            assert_field(purpose, original_purpose, "review purpose")
            for before, after in ((original_deps, expected_deps), (original_basis, expected_basis)):
                expected = {row for row in before if row[0] != "ORDER"} - set(_deps([dep]))
                assert_field({row for row in after if row[0] != "ORDER"}, expected | set(_deps([updated])),
                             "only source row advances outside ORDER")
            assert_field(_deps(new_op["basis"]["value"]["deps"]), expected_basis, "fresh Basis")
            for message in [new_op[name] for name in (
                "authorization", "issue", "permit", "challenge_request", "challenge", "proof",
            )] + new_op["reviews"]:
                assert_field(_deps(message["body"]["deps"]), expected_deps, "signed projection")
            refs, edges = check_edge_sets(new_op, run.actors[PROFILE])
            check_acceptance(run, PROFILE, new_op, refs)
            frozen = public_snapshot(run, PROFILE, new_op["action"]["operation_id"])["commit"]["value"]
            assert_field(_deps(frozen["checked_deps"]), expected_deps, "fresh frozen projection")
            return {"mode": mode, "old_accept": "STALE", "old_nonce_unchanged": True,
                    "old_business_rows_unchanged": True, "frozen_source_revision": 2,
                    "fresh_receipt_verified": True, "review_purpose": purpose, "checked_edges": edges}
        finally:
            run.close()


if __name__ == "__main__":
    print(json.dumps({
        "passed": True, "cases": [run_case(mode) for mode in ("CLEAR", "FLAG", "INSUFFICIENT")],
    }, sort_keys=True))
