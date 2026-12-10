#!/usr/bin/env python3
"""Verify genuine PAY reissuance after a source-only authority row changes."""

import argparse
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from acceptance_deny_matrix import attempt
from acceptance_unknown_matrix import state
from guard_bundle_edges import assert_field, check_acceptance, check_edge_sets
from pay_dependency_oracle import PROFILE, _deps, _expected_projections
from pay_source_projection_acceptance import publish_source_dependencies

from competition.core.trusted_state import prefix
from competition.support.wire import ProtocolError
from competition.profiles.w_seed import initialize
from competition.w_cases import public_snapshot


def replace_while_unreadable(run, ticket, key, record):
    proof = run.accept_proof(PROFILE, ticket)
    nonce = proof["claim"]["nonce"]
    before = state(run, nonce)
    current = run.store.current

    def read_or_unavailable(connection, profile, namespace, requested_key):
        if (profile, namespace, requested_key) == (PROFILE, "BEHAVIOR", key):
            raise ProtocolError("STATE_UNAVAILABLE")
        return current(connection, profile, namespace, requested_key)

    def require_rejection(expected):
        try:
            run.w.accept(PROFILE, ticket, proof)
        except ProtocolError as error:
            assert_field(error.code, expected, "acceptance verdict")
        else:
            raise ValueError(f"Expected refusal: {expected}")
        assert_field(state(run, nonce), before, "business and nonce rollback")

    # C continues to publish through the normal API while the W read is
    # temporarily unavailable. Ending the fault exposes the new current row.
    with patch.object(run.store, "current", side_effect=read_or_unavailable):
        require_rejection("STATE_UNAVAILABLE")
        new_ref = run.base.publish(PROFILE, "BEHAVIOR", key, record)
        require_rejection("STATE_UNAVAILABLE")
    require_rejection("STALE")
    return new_ref


def run_case(mode, *, outage=False):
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
            if outage:
                new_ref = replace_while_unreadable(run, ticket, key, record)
            else:
                new_ref = run.base.publish(PROFILE, "BEHAVIOR", key, record)
                assert_field(attempt(run, PROFILE, ticket), {
                    "result": "STALE", "business_rows_unchanged": True, "nonce_unchanged": True,
                }, "legitimate update closes old preparation")
            assert_field(new_ref != ref, True, "new authority reference")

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
            result = {"mode": mode, "old_accept": "STALE", "old_nonce_unchanged": True,
                      "old_business_rows_unchanged": True, "frozen_source_revision": 2,
                      "fresh_receipt_verified": True, "review_purpose": purpose, "checked_edges": edges}
            if outage:
                result["old_ticket_during_outage"] = ["STATE_UNAVAILABLE", "STATE_UNAVAILABLE"]
            return result
        finally:
            run.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outage", action="store_true", help="publish while the source read is unavailable")
    args = parser.parse_args()
    print(json.dumps({
        "passed": True,
        "cases": [run_case(mode, outage=args.outage) for mode in ("CLEAR", "FLAG", "INSUFFICIENT")],
    }, sort_keys=True))
