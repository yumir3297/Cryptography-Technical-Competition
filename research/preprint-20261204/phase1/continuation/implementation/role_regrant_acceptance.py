#!/usr/bin/env python3
"""Check legitimate ROLE revocation, regrant and fresh issuance through CommonW."""

import json
import tempfile
from pathlib import Path

from acceptance_deny_matrix import attempt
from acceptance_unknown_matrix import PROFILES

from competition.core.trusted_state import ROLES, enc, prefix
from competition.profiles.w_seed import initialize
from competition.w_cases import public_snapshot

AFTER_REGRANT = {"PAY-1": "DEP_CONFLICT", "IND-DEMO-1": "BASIS_BINDING", "MED-DEMO-1": "BASIS_BINDING"}


def grant_versions(run, profile, key):
    with run.store.db() as connection:
        rows = connection.execute(
            "SELECT blob FROM a_journal WHERE kind='CONTROL' AND profile=? ORDER BY seq", (profile,),
        )
        history = []
        for row in rows:
            payload = json.loads(row["blob"])
            claim = payload["certificate"]["claim"]
            if claim["namespace"] == "ROLE" and claim["key"] == key:
                history.append((payload["revision"], claim["active"], payload["ref"]))
        current = connection.execute(
            "SELECT revision, active, ref FROM a_current WHERE profile=? AND namespace='ROLE' AND key=?",
            (profile, enc(key)),
        ).fetchone()
    return history, tuple(current)


def run_case(profile):
    with tempfile.TemporaryDirectory(prefix="role-regrant-acceptance-") as folder:
        run = initialize(Path(folder))
        try:
            op = run.operations[profile]
            key = prefix(profile) + [run.actors[profile]["G"].name, ROLES[profile]["G"]]
            old_grant, = [dep for dep in op["permit"]["body"]["deps"]
                          if dep["namespace"] == "ROLE" and dep["key"] == key]
            ticket = run.w.prepare(profile, op, run.identity_proof(profile, op))["ticket_id"]

            revoke_ref = run.base.update_role(profile, "G", active=False)
            revoked = attempt(run, profile, ticket)
            regrant_ref = run.base.update_role(profile, "G", active=True)
            old_after_regrant = attempt(run, profile, ticket)

            fresh = run.fork_operation(profile, op)
            new_id = fresh["action"]["operation_id"]
            signed_grant, = [dep for dep in fresh["permit"]["body"]["deps"]
                             if dep["namespace"] == "ROLE" and dep["key"] == key]
            new_ticket = run.w.prepare(profile, fresh, run.identity_proof(profile, fresh))["ticket_id"]
            fresh_result = attempt(run, profile, new_ticket)
            snapshot = public_snapshot(run, profile, new_id)
            frozen_grant, = [dep for dep in snapshot["commit"]["value"]["checked_deps"]
                             if dep["namespace"] == "ROLE" and dep["key"] == key]

            history, current = grant_versions(run, profile, key)
            counts = run.w.counts()
            rejected_with_rollback = {"business_rows_unchanged": True, "nonce_unchanged": True}
            checks = {
                "revocation_rejected": revoked == {"result": "REVOKED", **rejected_with_rollback},
                "old_regrant_rejected": old_after_regrant == {"result": AFTER_REGRANT[profile], **rejected_with_rollback},
                "publications_match_revisions": history == [
                    (1, True, old_grant["ref"]), (2, False, revoke_ref), (3, True, regrant_ref),
                ] and current == (3, 1, regrant_ref) and len({ref for _, _, ref in history}) == 3,
                "fresh_operation_committed": new_id != op["action"]["operation_id"]
                and fresh_result["result"] == "COMMITTED",
                "frozen_grant_matches_fresh_permit": signed_grant == frozen_grant
                and frozen_grant["revision"] == "3" and frozen_grant["ref"] == regrant_ref,
                "only_one_acceptance_no_effect": (
                    counts["accepts"], counts["outbox"], counts["attempts"], counts["exec_invocations"],
                ) == (1, 1, 0, 0),
            }
            return {
                "profile": profile, "revoked": revoked, "old_after_regrant": old_after_regrant,
                "expected_after_regrant": AFTER_REGRANT[profile],
                "fresh_after_regrant": fresh_result["result"],
                "versions": [[rev, active] for rev, active, _ in history],
                "checks": checks, "passed": all(checks.values()),
            }
        finally:
            run.close()


def main():
    cases = [run_case(profile) for profile in PROFILES]
    passed = all(case["passed"] for case in cases)
    print(json.dumps({"passed": passed, "case_count": len(cases), "cases": cases}, sort_keys=True))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
