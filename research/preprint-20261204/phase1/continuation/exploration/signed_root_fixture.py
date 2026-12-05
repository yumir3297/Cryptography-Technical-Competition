#!/usr/bin/env python3
"""Compare offline research encodings against dependency sets from intact fixtures."""

import json
import tempfile
from collections import Counter
from pathlib import Path

from retained_dependency_fields import CASES, MESSAGE_FIELDS

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from competition.profiles.authorization_seed import initialize
from competition.support.wire import b64, canonical, digest, msgref, raw

ROOT_DOMAIN = "RESEARCH-G6-COMPLETE-DEPS-v1"
SIGN_DOMAIN = "RESEARCH-G6-CONSENT-v1"


def candidate_envelopes(operation, messages, deps):
    root_context = {
        "profile": messages[0]["protected"]["profile"],
        "context": operation["ctx"],
        "interpretation": "complete-explicit-dependencies-v1",
    }
    root = {**root_context, "deps": deps}
    root_ref = digest([ROOT_DOMAIN, root])
    private_keys = {kid: Ed25519PrivateKey.generate() for kid in {msg["protected"]["kid"] for msg in messages}}
    public_keys = {kid: key.public_key() for kid, key in private_keys.items()}
    direct, compact = [], []
    for message in messages:
        signer = message["protected"]["kid"]
        fields = {
            **root_context,
            "role_message_type": message["protected"]["type"],
            "original_envelope_ref": msgref(message),
            "signer": signer,
        }
        for representation, contents, output in (
            ("direct", {"deps": deps}, direct),
            ("root", {"root_ref": root_ref}, compact),
        ):
            body = {"representation": representation, **fields, **contents}
            sig = private_keys[signer].sign(canonical([SIGN_DOMAIN, body]))
            output.append({"body": body, "sig": b64(sig)})
    return root_context, direct, compact, root, root_ref, public_keys


def read_current(run, profile, expected):
    with run.store.db() as connection:
        return {
            (dep["namespace"], tuple(dep["key"])): (
                str(row["revision"]), row["ref"],
            )
            for dep in expected
            for row in [run.store.current(connection, profile, dep["namespace"], dep["key"])]
        }


def decisions(envelopes, keys, root_context, root_store, expected, current):
    for envelope in envelopes:
        body = envelope["body"]
        keys[body["signer"]].verify(raw(envelope["sig"], 64), canonical([SIGN_DOMAIN, body]))
        if any(body[field] != value for field, value in root_context.items()):
            raise ValueError("Consent context mismatch")
    if envelopes[0]["body"]["representation"] == "root":
        refs = {env["body"]["root_ref"] for env in envelopes}
        if len(refs) != 1:
            raise ValueError("Signers committed to different roots")
        reference, = refs
        root = root_store.get(reference)
        if root is None:
            return "UNKNOWN"
        if digest([ROOT_DOMAIN, root]) != reference or any(
            root[field] != value for field, value in root_context.items()
        ):
            raise ValueError("Root context or content binding mismatch")
        represented = [root["deps"]]
    else:
        represented = [envelope["body"]["deps"] for envelope in envelopes]
    if any(canonical(deps) != canonical(expected) for deps in represented):
        return "REJECT"
    for dep in expected:
        coordinate = (dep["namespace"], tuple(dep["key"]))
        if coordinate not in current:
            return "UNKNOWN"
        if current[coordinate] != (dep["revision"], dep["ref"]):
            return "REJECT"
    return "ACCEPT"


def run_case(label, profile, configuration):
    with tempfile.TemporaryDirectory(prefix="signed-root-fixture-") as directory:
        run = initialize(Path(directory), **configuration)
        try:
            op = run.operations[profile]
            with run.store.tx() as connection:
                event = run.store.event(connection, profile, op["action"]["operation_id"], "AUTHZ_GUARD", digest(op))
                guard = run.service.verifier.verify(connection, profile, op, event)
            if guard["decision"] != "T":
                raise ValueError("Expected a valid original fixture")
            deps = guard["deps"]
            messages = [op[field] for field in MESSAGE_FIELDS] + list(op["reviews"])
            if any(canonical(message["body"]["deps"]) != canonical(deps) for message in messages):
                raise ValueError("Original declarations disagree with the Guard")
            ctx, direct, compact, root, root_ref, keys = candidate_envelopes(op, messages, deps)
            current = read_current(run, profile, deps)
            run.update_role(profile, "G")
            later = read_current(run, profile, deps)
            changed = [key for key in current if current[key] != later[key]]
            if len(changed) != 1 or changed[0][0] != "ROLE":
                raise ValueError("Expected one updated G role")
            unknown = dict(current)
            unknown.pop(changed[0])
            states = (
                ("current", current, {root_ref: root}, ("ACCEPT", "ACCEPT")),
                ("role_updated", later, {root_ref: root}, ("REJECT", "REJECT")),
                ("role_unavailable", unknown, {root_ref: root}, ("UNKNOWN", "UNKNOWN")),
                ("root_unavailable", current, {}, ("ACCEPT", "UNKNOWN")),
            )
            outcomes = {}
            for state, view, root_store, expected in states:
                outcome = (
                    decisions(direct, keys, ctx, root_store, deps, view),
                    decisions(compact, keys, ctx, root_store, deps, view),
                )
                if outcome != expected:
                    raise ValueError(f"{label} {state}: got {outcome}, expected {expected}")
                outcomes[state] = list(outcome)
            n = len(messages)
            root_bytes = len(canonical(root))
            direct_bytes = sum(len(canonical(envelope)) for envelope in direct)
            reference_bytes = sum(len(canonical(envelope)) for envelope in compact)
            return {
                "case": label, "dependency_count": len(deps), "messages": n,
                "distinct_signers": len(keys), "outcomes_direct_then_root": outcomes,
                "direct_signed_bytes": direct_bytes, "root_reference_signed_bytes": reference_bytes,
                "root_object_bytes": root_bytes, "root_cold_shared_bytes": reference_bytes + root_bytes,
                "root_cold_separate_bytes": reference_bytes + n * root_bytes,
            }
        finally:
            run.close()


def main():
    cases = [run_case(*case) for case in CASES]
    smaller = Counter()
    for case in cases:
        for mode in ("root_cold_shared_bytes", "root_cold_separate_bytes", "root_reference_signed_bytes"):
            smaller[mode] += case[mode] < case["direct_signed_bytes"]
    print(json.dumps({
        "passed": True, "case_count": len(cases), "same_result_comparisons": 3 * len(cases),
        "root_outage_differences": len(cases), "root_smaller_counts": dict(smaller), "cases": cases,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
