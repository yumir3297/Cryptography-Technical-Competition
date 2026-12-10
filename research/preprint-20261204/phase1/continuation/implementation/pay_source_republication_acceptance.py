#!/usr/bin/env python3
"""Check PAY acceptance across repeated authenticated ORDER publications."""

import json
import tempfile
from pathlib import Path

from acceptance_deny_matrix import attempt
from guard_bundle_edges import assert_field, check_acceptance, check_edge_sets
from pay_dependency_oracle import PROFILE, _deps, _expected_projections
from pay_source_projection_acceptance import publish_source, publish_source_dependencies

from competition.core.trusted_state import prefix
from competition.profiles.w_seed import initialize
from competition.w_cases import public_snapshot


def run_case(mode):
    with tempfile.TemporaryDirectory(prefix="pay-source-republication-") as directory:
        run = initialize(Path(directory), pay_mode=mode)
        try:
            seed = run.operations[PROFILE]
            payload = seed["action"]["payload"]
            order_key = prefix(PROFILE) + [payload["order_id"], payload["stage"]]
            source_rows = list(publish_source(run, seed, ("G",)).values())
            first = run.fork_operation(PROFILE, seed)
            ticket = run.w.prepare(PROFILE, first, run.identity_proof(PROFILE, first))["ticket_id"]
            first_deps, first_basis, first_purpose = _expected_projections(run, first)
            references = []
            for edition in (2, 3, 4):
                if edition != 2:
                    publish_source_dependencies(run, seed, source_rows)
                with run.store.db() as conn:
                    row = run.store.current(conn, PROFILE, "ORDER", order_key)
                    assert_field(row["revision"], edition, "ORDER publication revision")
                    references.append(row["ref"])
                    source = row["record"]["value"]["source_envelope"]
                    assert_field(source["body"]["deps"], source_rows, "same source row")
            assert_field(len(set(references)), 3, "three distinct publications")
            assert_field(attempt(run, PROFILE, ticket), {
                "result": "ASSESSMENT_MISMATCH", "business_rows_unchanged": True, "nonce_unchanged": True,
            }, "old prepared edition")

            fresh = run.fork_operation(PROFILE, seed)
            deps, basis, purpose = _expected_projections(run, fresh)
            assert_field(purpose, first_purpose, "review purpose")
            for before, after in ((first_deps, deps), (first_basis, basis)):
                assert_field([row for row in before if row[0] != "ORDER"],
                             [row for row in after if row[0] != "ORDER"], "only ORDER changes")
                order_rows = [row for row in after if row[0] == "ORDER"]
                assert_field(order_rows, [("ORDER", tuple(order_key), "4", references[-1])],
                             "latest exact ORDER row")
            assert_field(_deps(fresh["basis"]["value"]["deps"]), basis, "fresh Basis")
            refs, edges = check_edge_sets(fresh, run.actors[PROFILE])
            check_acceptance(run, PROFILE, fresh, refs)
            commit = public_snapshot(run, PROFILE, fresh["action"]["operation_id"])["commit"]["value"]
            assert_field(_deps(commit["checked_deps"]), deps, "fresh frozen dependencies")
            return {"mode": mode, "published_order_revisions": [2, 3, 4],
                    "source_dependency_unchanged": True, "old_accept": "ASSESSMENT_MISMATCH",
                    "old_business_rows_unchanged": True, "old_nonce_unchanged": True,
                    "frozen_order_revision": 4, "fresh_receipt_verified": True,
                    "review_purpose": purpose, "checked_edges": edges}
        finally:
            run.close()


if __name__ == "__main__":
    print(json.dumps({
        "passed": True, "cases": [run_case(mode) for mode in ("CLEAR", "FLAG", "INSUFFICIENT")],
    }, sort_keys=True))
