#!/usr/bin/env python3
"""Positive, isolated CommonW schedule fixture.

This is deliberately a local simulator fixture: it starts a fresh seeded
corpus in a temporary directory, never calls a tool effect endpoint, and
asserts only successful signed transitions.  The first schedule accepts a
prepared operation and then legitimately republishes the U role in C; the
second derives a fresh genuine chain from that publication and accepts it.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path


REPO = Path(__file__).resolve().parents[5]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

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


def _current_dependencies(run, dependencies):
    """Return the authenticated current C view for COMMIT dependencies."""
    result = {}
    with run.store.db() as conn:
        for dependency in dependencies:
            current = run.store.current(
                conn,
                PROFILE,
                dependency["namespace"],
                dependency["key"],
            )
            result[(dependency["namespace"], tuple(dependency["key"]))] = {
                "revision": str(current["revision"]),
                "ref": current["ref"],
            }
    return result


def _accept(run, operation):
    ticket = run.w.prepare(
        PROFILE, operation, run.identity_proof(PROFILE, operation)
    )
    return run.w.accept(
        PROFILE, ticket["ticket_id"], run.accept_proof(PROFILE, ticket["ticket_id"])
    )


def main():
    with tempfile.TemporaryDirectory(prefix="common-w-positive-") as folder:
        run = initialize(Path(folder))
        try:
            original = run.operations[PROFILE]

            # Schedule 1: prepare -> accept -> legitimate C publication.
            first_ticket = run.w.prepare(
                PROFILE, original, run.identity_proof(PROFILE, original)
            )
            first = run.w.accept(
                PROFILE,
                first_ticket["ticket_id"],
                run.accept_proof(PROFILE, first_ticket["ticket_id"]),
            )
            require(first["acceptance_state"] == "COMMITTED", "FIXTURE_COMMIT")
            first_frozen = _operation_row(run, original["action"]["operation_id"])
            first_deps = first_frozen["commit"]["value"]["checked_deps"]
            first_authority = _current_dependencies(run, first_deps)

            # This is a normal trusted C update, not a direct database edit.
            published_ref = run.base.update_role(PROFILE, "U", True)
            current_after_publication = _current_dependencies(run, first_deps)
            changed = [
                key
                for key in first_authority
                if first_authority[key] != current_after_publication[key]
            ]
            require(changed, "FIXTURE_PUBLICATION_ADVANCED")
            u_key = next(
                key
                for key in first_authority
                if key[0] == "ROLE"
                and key[1][-2:] == (run.actors[PROFILE]["U"].name, "LINE_OPERATOR")
            )
            require(
                first_authority[u_key]["revision"] == "1"
                and current_after_publication[u_key]["revision"] == "2"
                and current_after_publication[u_key]["ref"] == published_ref,
                "FIXTURE_U_PUBLICATION",
            )

            # COMMIT is immutable: C's later current revision cannot rewrite it.
            frozen_after_publication = _operation_row(
                run, original["action"]["operation_id"]
            )
            require(
                frozen_after_publication == first_frozen,
                "FIXTURE_COMMIT_FROZEN",
            )
            require(
                _current_dependencies(run, first_deps) != first_authority,
                "FIXTURE_CURRENT_CHANGED",
            )

            # Schedule 2 uses a separate seeded corpus: publish first, then
            # derive a fresh genuine issue, prepare it, and accept it.  Keeping
            # it separate avoids conflating a post-accept mutable scene row
            # with the independent positive publication schedule.
            with tempfile.TemporaryDirectory(prefix="common-w-positive-fresh-") as fresh_folder:
                fresh_run = initialize(Path(fresh_folder))
                try:
                    fresh_ref = fresh_run.base.update_role(PROFILE, "U", True)
                    fresh = fresh_run.fork_operation(PROFILE)
                    second = _accept(fresh_run, fresh)
                    require(
                        second["acceptance_state"] == "COMMITTED",
                        "FIXTURE_FRESH_COMMIT",
                    )
                    second_frozen = _operation_row(fresh_run, fresh["action"]["operation_id"])
                    second_deps = second_frozen["commit"]["value"]["checked_deps"]
                    second_current = _current_dependencies(fresh_run, second_deps)
                    require(
                        all(
                            second_current[(d["namespace"], tuple(d["key"]))]
                            == {"revision": d["revision"], "ref": d["ref"]}
                            for d in second_deps
                        ),
                        "FIXTURE_FRESH_CURRENT_BINDING",
                    )
                finally:
                    fresh_run.close()

            result = {
                "passed": True,
                "profile": PROFILE,
                "schedules": {
                    "prepare_accept_publication": {
                        "acceptance_state": first["acceptance_state"],
                        "commit_checked_deps": len(first_deps),
                        "published_namespace": "ROLE",
                        "published_alias": "U",
                        "published_ref": published_ref,
                        "advanced_dependencies": len(changed),
                        "commit_frozen_after_publication": True,
                        "effect_count": run.w.counts()["exec_invocations"],
                    },
                    "publication_fresh_issue_prepare_accept": {
                        "acceptance_state": second["acceptance_state"],
                        "commit_checked_deps": len(second_deps),
                        "published_ref": fresh_ref,
                        "fresh_operation": True,
                        "current_dependency_binding": True,
                        "effect_count": run.w.counts()["exec_invocations"],
                    },
                },
                "counts": run.w.counts(),
                "scope": "isolated seeded local simulator; no effect endpoint called",
            }
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        finally:
            run.close()


if __name__ == "__main__":
    main()
