#!/usr/bin/env python3
"""Check the modeled exact reference edges on intact signed Guard inputs."""

import json
import tempfile
from pathlib import Path

from accepted_projection_matrix import CASES, verify_message
from competition.profiles.w_seed import initialize
from competition.support.wire import digest, msgref


def assert_field(value, expected, context):
    if value != expected:
        raise ValueError(f"Guard bundle fixture mismatch: {context}")


def check_edge_sets(operation, actors):
    review_refs = sorted(msgref(review) for review in operation["reviews"])
    auth, issue, permit = (operation[key] for key in ("authorization", "issue", "permit"))
    request, challenge, proof = (operation[key] for key in ("challenge_request", "challenge", "proof"))
    auth_ref, permit_ref, request_ref, challenge_ref = map(msgref, (auth, permit, request, challenge))
    checked = (
        (auth, "U", "Authorization", review_refs, {"review_refs": review_refs}),
        (issue, "H", "IssueRequest", sorted([*review_refs, auth_ref]),
         {"review_refs": review_refs, "authorization_ref": auth_ref}),
        (permit, "G", "Permit", sorted([*review_refs, auth_ref]),
         {"review_refs": review_refs, "authorization_ref": auth_ref}),
        (request, "H", "ChallengeRequest", [permit_ref], {"permit_ref": permit_ref}),
        (challenge, "X", "Challenge", sorted([permit_ref, request_ref]),
         {"permit_ref": permit_ref, "request_ref": request_ref}),
        (proof, "H", "CommitProof", sorted([permit_ref, challenge_ref]),
         {"permit_ref": permit_ref, "challenge_ref": challenge_ref}),
        *((review, "V", "Review", [], {}) for review in operation["reviews"]),
    )
    for message, role, kind, refs, payload_edges in checked:
        assert_field(message["protected"]["type"], kind, f"{kind} type")
        assert_field(verify_message(actors[role], message), True, f"{kind} signature")
        assert_field(message["body"]["refs"], refs, f"{kind} envelope reference set")
        for field, ref in payload_edges.items():
            assert_field(message["body"]["payload"][field], ref, f"{kind}.{field}")
    return sorted(msgref(message) for message, *_ in checked), sum(len(refs) for _, _, _, refs, _ in checked)


def run_case(label, profile, configuration):
    with tempfile.TemporaryDirectory(prefix="guard-bundle-edges-") as directory:
        run = initialize(Path(directory), **configuration)
        try:
            op = run.operations[profile]
            refs, edge_count = check_edge_sets(op, run.actors[profile])
            with run.store.tx() as connection:
                event = run.store.event(connection, profile, op["action"]["operation_id"], "AUTHZ_GUARD", digest(op))
                checked = run.w.guard.verify(connection, profile, op, event)
            assert_field(checked["status"], "AUTHORIZED_GUARD", f"{label} normal Guard decision")
            assert_field(checked["protocol_acceptance"], False, f"{label} Guard boundary")
            assert_field(checked["chain_refs"], refs, f"{label} checked chain")
            return {"case": label, "edges": edge_count, "envelopes": len(refs), "reviews": len(op["reviews"])}
        finally:
            run.close()


def main():
    cases = [run_case(*case) for case in CASES]
    print(json.dumps({
        "passed": True,
        "cases": cases,
        "checked_edges": sum(case["edges"] for case in cases),
        "signed_envelopes": sum(case["envelopes"] for case in cases),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
