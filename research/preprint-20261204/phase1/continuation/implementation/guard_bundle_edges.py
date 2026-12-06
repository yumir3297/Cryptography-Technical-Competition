#!/usr/bin/env python3
"""Check the modeled exact reference edges on intact signed Guard inputs."""

import argparse
import json
import tempfile
from pathlib import Path

from accepted_projection_matrix import CASES, verify_message
from competition.profiles.w_seed import initialize
from competition.support.wire import digest, msgref, rec_ref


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


def check_acceptance(run, profile, op, chain_refs):
    oid = op["action"]["operation_id"]
    prepared = run.w.prepare(profile, op, run.identity_proof(profile, op))
    ticket = prepared["ticket_id"]
    result = run.w.accept(profile, ticket, run.accept_proof(profile, ticket))
    assert_field(result["acceptance_state"], "COMMITTED", "fresh acceptance")
    with run.store.db() as connection:
        row = connection.execute(
            "SELECT frozen, request_ref FROM w_operation WHERE profile=? AND oid=?", (profile, oid)
        ).fetchone()
    if row is None:
        raise ValueError("Guard bundle fixture has no newly committed row")
    frozen = json.loads(row["frozen"])
    commit = frozen["commit"]
    projection = {
        "ctx": op["ctx"],
        "authorization_ref": msgref(op["authorization"]),
        "review_refs": sorted(msgref(review) for review in op["reviews"]),
        "permit_ref": msgref(op["permit"]),
        "proof_ref": msgref(op["proof"]),
    }
    assert_field(row["request_ref"], digest(["COMP-APP-CALL-v1", profile, op]), "request digest")
    assert_field(row["request_ref"], prepared["request_ref"], "ticket-to-commit digest")
    assert_field(frozen["guard"]["chain_refs"], chain_refs, "final Guard chain")
    assert_field(frozen["op"], op, "frozen signed packet")
    assert_field(commit["value"]["checked_deps"], frozen["guard"]["deps"], "frozen dependencies")
    assert_field({key: commit["value"][key] for key in projection}, projection, "COMMIT references")
    receipt = result["acceptance"]
    assert_field(verify_message(run.actors[profile]["X"], receipt), True, "receipt signature")
    body = receipt["body"]["payload"]
    assert_field({key: body[key] for key in projection}, projection, "receipt references")
    assert_field(body["commit_record_ref"], rec_ref(commit), "receipt commit digest")
    counts = run.w.counts()
    keys = ("accepts", "outbox", "attempts", "exec_invocations", "settlements")
    assert_field(tuple(counts[key] for key in keys), (1, 1, 0, 0, 0), "acceptance effects")


def run_case(label, profile, configuration, *, accept=False):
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
            result = {"case": label, "edges": edge_count, "envelopes": len(refs), "reviews": len(op["reviews"])}
            if accept:
                check_acceptance(run, profile, op, refs)
                result["checked_frozen_acceptance"] = True
            return result
        finally:
            run.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--accept", action="store_true", help="also verify fresh acceptance and its signed receipt")
    args = parser.parse_args()
    cases = [run_case(*case, accept=args.accept) for case in CASES]
    print(json.dumps({
        "passed": True,
        "cases": cases,
        "checked_edges": sum(case["edges"] for case in cases),
        "signed_envelopes": sum(case["envelopes"] for case in cases),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
