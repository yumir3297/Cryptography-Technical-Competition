#!/usr/bin/env python3
"""Positive G7 oracle for normal freeze and idempotent acceptance retry.

Each profile gets a fresh seeded corpus.  The fixture exercises only the real
prepare/accept path; it never claims, executes, settles, guards, or derives an
operation and therefore cannot create a simulated external effect.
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
from competition.support.wire import action_hash, msgref, rec_ref, require  # noqa: E402
from competition.w_cases import public_snapshot  # noqa: E402


PROFILES = ("PAY-1", "IND-DEMO-1", "MED-DEMO-1")


def _dep(dep):
    """Normalize a dependency to its authenticated identity and version."""
    return (dep["namespace"], tuple(dep["key"]), str(dep["revision"]), dep["ref"])


def _message_refs(op):
    names = ("reviews", "authorization", "permit", "issue", "challenge_request", "challenge", "proof")
    messages = []
    for name in names:
        value = op[name]
        if name == "reviews":
            messages.extend(value)
        else:
            messages.append(value)
    return {name: msgref(value) for name, value in zip(
        ["review:%d" % i for i in range(len(op["reviews"]))] + list(names[1:]), messages
    )}


def _refs_ok(op, refs):
    for name, ref in refs.items():
        if name.startswith("review:"):
            value = op["reviews"][int(name.split(":", 1)[1])]
        else:
            value = op[name]
        if ref != msgref(value):
            return False
    return True


def _logical_state(snapshot):
    """Fields that must be byte-for-byte stable across an acceptance retry."""
    return {
        "counts": snapshot["counts"],
        "outbox": snapshot["outbox"],
        "reservations": snapshot["reservations"],
        "attempts": snapshot["counts"]["attempts"],
    }


def _run(profile):
    with tempfile.TemporaryDirectory(prefix="g7-normal-freeze-") as folder:
        run = initialize(Path(folder))
        try:
            op = run.operations[profile]
            # Compute expected authenticated references from the seeded wire,
            # before W accepts or freezes anything.
            expected_ctx = {key: op["action"][key] for key in (
                "scope", "operation_id", "principal", "holder", "holder_kid", "executor"
            )}
            expected_ctx.update(
                action_hash=action_hash(profile, op["action"]),
                policy_ref=op["ctx"]["policy_ref"],
                basis_ref=rec_ref(op["basis"]),
            )
            refs = _message_refs(op)
            expected_deps = sorted(_dep(dep) for dep in op["deps"])

            ticket = run.w.prepare(profile, op, run.identity_proof(profile, op))
            first = run.w.accept(
                profile, ticket["ticket_id"], run.accept_proof(profile, ticket["ticket_id"])
            )
            require(first["acceptance_state"] == "COMMITTED", "G7_COMMIT")
            oid = op["action"]["operation_id"]
            before_retry = public_snapshot(run, profile, oid)

            frozen = before_retry["commit"]["value"]
            acceptance = before_retry["operation"]["receipt"]
            permit_deps = sorted(_dep(dep) for dep in op["permit"]["body"]["deps"])
            frozen_deps = sorted(_dep(dep) for dep in frozen["checked_deps"])
            commit_ref = before_retry["commit_ref"]
            exact_acceptance_ref = acceptance["body"]["payload"]["commit_record_ref"] == commit_ref
            exact_commit_refs = (
                frozen["permit_ref"] == refs["permit"]
                and frozen["proof_ref"] == refs["proof"]
                and frozen["authorization_ref"] == refs["authorization"]
                and frozen["review_refs"] == sorted(refs[name] for name in refs if name.startswith("review:"))
            )

            # A fresh ticket/challenge is the normal lost-response retry.  W
            # must return the original signed acceptance without new business
            # state or an attempt.
            retry_ticket = run.w.prepare(profile, op, run.identity_proof(profile, op))
            retry = run.w.accept(
                profile, retry_ticket["ticket_id"], run.accept_proof(profile, retry_ticket["ticket_id"])
            )
            after_retry = public_snapshot(run, profile, oid)
            logical_unchanged = _logical_state(before_retry) == _logical_state(after_retry)

            return {
                "passed": all((
                    frozen["ctx"] == expected_ctx,
                    frozen["action"] == op["action"],
                    permit_deps == expected_deps,
                    frozen_deps == expected_deps,
                    _refs_ok(op, refs),
                    exact_commit_refs,
                    exact_acceptance_ref,
                    before_retry["commit"] == after_retry["commit"],
                    acceptance == after_retry["operation"]["receipt"],
                    retry["acceptance_state"] == "COMMITTED",
                    logical_unchanged,
                    after_retry["effect_count"] == 0,
                )),
                "checks": {
                    "ctx": frozen["ctx"] == expected_ctx,
                    "action": frozen["action"] == op["action"],
                    "permit_deps": permit_deps == expected_deps,
                    "commit_deps": frozen_deps == expected_deps,
                    "message_refs": _refs_ok(op, refs),
                    "commit_message_refs": exact_commit_refs,
                    "acceptance_commit_ref": exact_acceptance_ref,
                    "commit_frozen": before_retry["commit"] == after_retry["commit"],
                    "acceptance_frozen": acceptance == after_retry["operation"]["receipt"],
                    "retry_committed": retry["acceptance_state"] == "COMMITTED",
                    "logical_state_unchanged": logical_unchanged,
                    "no_effect": after_retry["effect_count"] == 0,
                },
                "counts": after_retry["counts"],
                "profiles": {"profile": profile, "commit_deps": len(frozen["checked_deps"]), "message_refs": len(refs)},
            }
        finally:
            run.close()


def main():
    results = {profile: _run(profile) for profile in PROFILES}
    passed = all(item["passed"] for item in results.values())
    print(json.dumps({"passed": passed, "profiles": results}, sort_keys=True))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
