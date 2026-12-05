#!/usr/bin/env python3
"""Cross-check signed CommonW accepts against authority-derived projections."""

import json
import tempfile
from pathlib import Path

from pay_dependency_oracle import _deps, _expected_projections
from scene_dependency_oracle import _expected as expected_scene

from competition.profiles.w_seed import initialize
from competition.support.wire import action_hash, canonical, msgref, raw, rec_ref, strict_verify
from competition.w_cases import public_snapshot

CASES = (
    ("PAY-CLEAR", "PAY-1", {"pay_mode": "CLEAR"}),
    ("PAY-FLAG", "PAY-1", {"pay_mode": "FLAG"}),
    ("PAY-INSUFFICIENT", "PAY-1", {"pay_mode": "INSUFFICIENT"}),
    ("IND-RELEASE", "IND-DEMO-1", {"ind_label": "DEMO_NORMAL"}),
    ("IND-QUARANTINE", "IND-DEMO-1", {"ind_label": "DEMO_DEFECT"}),
    ("IND-INSPECT", "IND-DEMO-1", {"ind_label": "DEMO_UNCERTAIN"}),
    ("MED-DEFAULT", "MED-DEMO-1", {}),
)


def verify_message(actor, message):
    header, body = message["protected"], message["body"]
    if (header["issuer"], header["kid"]) != (actor.name, actor.kid):
        return False
    strict_verify(actor.pub, raw(message["sig"], 64), canonical(["ZJJ-SIG-v1", header, body]))
    return True


def run_case(label, profile, configuration):
    with tempfile.TemporaryDirectory(prefix="accepted-projection-matrix-") as folder:
        run = initialize(Path(folder), **configuration)
        try:
            op = run.operations[profile]
            if profile == "PAY-1":
                expected, expected_basis, purpose = _expected_projections(run, op)
            else:
                expected, purpose, _ = expected_scene(run, profile, op)
                expected_basis = expected
            purposes = [purpose] if purpose else []
            op_id = op["action"]["operation_id"]
            policy_ref, = [ref for ns, _, _, ref in expected if ns == "POLICY"]
            context = {key: op["action"][key] for key in (
                "scope", "operation_id", "principal", "holder", "holder_kid", "executor",
            )}
            context.update(action_hash=action_hash(profile, op["action"]),
                           policy_ref=policy_ref, basis_ref=rec_ref(op["basis"]))
            messages = [(alias, op[field]) for alias, field in (
                ("U", "authorization"), ("H", "issue"), ("G", "permit"),
                ("H", "challenge_request"), ("X", "challenge"), ("H", "proof"),
            )] + [("V", review) for review in op["reviews"]]
            refs = {
                "review_refs": sorted(map(msgref, op["reviews"])),
                "authorization_ref": msgref(op["authorization"]),
                "permit_ref": msgref(op["permit"]),
                "proof_ref": msgref(op["proof"]),
            }
            actors = run.actors[profile]
            before = run.w.counts()
            ticket = run.w.prepare(profile, op, run.identity_proof(profile, op))["ticket_id"]
            accepted = run.w.accept(profile, ticket, run.accept_proof(profile, ticket))
            snapshot = public_snapshot(run, profile, op_id)
            commit = snapshot["commit"]
            frozen = commit["value"]
            receipt = snapshot["operation"]["receipt"]
            receipt_payload = receipt["body"]["payload"]
            counts = run.w.counts()
            effects = {key: counts[key] - before[key] for key in (
                "accepts", "outbox", "attempts", "exec_invocations",
            )}
            checks = {
                "committed": accepted["acceptance_state"] == "COMMITTED",
                "basis_projection": _deps(op["basis"]["value"]["deps"]) == expected_basis,
                "basis_review_purposes": op["basis"]["value"]["required_reviews"] == purposes,
                "actual_review_purposes": sorted(review["body"]["payload"]["purpose"] for review in op["reviews"]) == purposes,
                "signed_message_projections": all(
                    verify_message(actors[alias], message) and _deps(message["body"]["deps"]) == expected
                    for alias, message in messages
                ),
                "commit_projection": _deps(frozen["checked_deps"]) == expected,
                "commit_context": frozen["ctx"] == context and frozen["action"] == op["action"],
                "commit_references": all(frozen[key] == value for key, value in refs.items()),
                "signed_receipt_commit": verify_message(actors["X"], receipt)
                and receipt_payload["commit_record_ref"] == snapshot["commit_ref"] == rec_ref(commit)
                and all(receipt_payload[key] == value for key, value in refs.items()),
                "effect_delta": effects == {"accepts": 1, "outbox": 1, "attempts": 0, "exec_invocations": 0},
            }
            return {
                "case": label, "profile": profile, "review_purposes": purposes,
                "basis_dependencies": len(expected_basis), "message_dependencies": len(expected),
                "checked_signed_messages": len(messages), "effect_delta": effects,
                "checks": checks, "passed": all(checks.values()),
            }
        finally:
            run.close()


def main():
    cases = [run_case(*case) for case in CASES]
    passed = all(case["passed"] for case in cases)
    print(json.dumps({
        "passed": passed, "case_count": len(cases), "cases": cases,
        "signed_messages": sum(case["checked_signed_messages"] for case in cases),
    }, sort_keys=True))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
