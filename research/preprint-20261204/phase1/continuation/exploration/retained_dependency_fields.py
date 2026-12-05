#!/usr/bin/env python3
"""Enumerate dependency-byte projections over intact signed fixture chains."""

import json
import sys
import tempfile
from functools import cache
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from competition.profiles.authorization_seed import initialize  # noqa: E402
from competition.support.wire import canonical, digest, msgref, rec_ref  # noqa: E402

CASES = (
    ("pay-clear", "PAY-1", {"pay_mode": "CLEAR"}),
    ("pay-flag", "PAY-1", {"pay_mode": "FLAG"}),
    ("pay-insufficient", "PAY-1", {"pay_mode": "INSUFFICIENT"}),
    ("ind-release", "IND-DEMO-1", {"ind_label": "DEMO_NORMAL"}),
    ("ind-quarantine", "IND-DEMO-1", {"ind_label": "DEMO_DEFECT"}),
    ("ind-inspect", "IND-DEMO-1", {"ind_label": "DEMO_UNCERTAIN"}),
    ("med", "MED-DEMO-1", {}),
)
MESSAGE_FIELDS = ("authorization", "issue", "permit", "challenge_request", "challenge", "proof")


def reconstructable_fields(op):
    basis = op["basis"]
    basis_ref = rec_ref(basis)
    messages = {field: op[field] for field in MESSAGE_FIELDS}
    messages.update({f"review_{i}": review for i, review in enumerate(op["reviews"], 1)})
    by_ref = {msgref(message): name for name, message in messages.items()}
    if len(by_ref) != len(messages):
        raise ValueError("Duplicate message reference")

    direct = {name: frozenset(map(canonical, message["body"]["deps"])) for name, message in messages.items()}
    basis_deps = frozenset(map(canonical, basis["value"]["deps"]))
    points_to_basis = set()
    edges = {}
    for name, message in messages.items():
        body = message["body"]
        edges[name] = tuple(by_ref[ref] for ref in body["refs"])
        ctx = body["payload"].get("ctx")
        if ctx is not None:
            if ctx["basis_ref"] != basis_ref:
                raise ValueError("Context does not authenticate the supplied Basis")
            points_to_basis.add(name)

    @cache
    def reachable(name):
        return frozenset({name}).union(*(reachable(child) for child in edges[name]))

    closure = {name: reachable(name) for name in messages}
    if not all(nodes & points_to_basis for nodes in closure.values()):
        raise ValueError("A signed object cannot reach the Basis")

    def enum(include_basis):
        sufficient = []
        for count in range(len(messages) + 1):
            for retained in combinations(sorted(messages), count):
                included = frozenset(retained)
                baseline = basis_deps if include_basis else frozenset()
                if all(
                    baseline.union(*(direct[provider] for provider in nodes & included)) == direct[name]
                    for name, nodes in closure.items()
                ):
                    sufficient.append(retained)
        if not sufficient:
            raise ValueError("Original fields cannot reconstruct the declarations")
        minimum = len(sufficient[0])
        return {
            "sufficient_subsets": len(sufficient),
            "minimum_fields": minimum,
            "minimum_subsets": [list(subset) for subset in sufficient if len(subset) == minimum],
        }

    return {
        "messages": len(messages),
        "basis_entries": len(basis_deps),
        "message_entries": sorted(set(map(len, direct.values()))),
        "basis_reachable_from_each_message": True,
        "direct_basis_context": sorted(points_to_basis),
        "subsets_per_configuration": 2 ** len(messages),
        "with_basis": enum(include_basis=True),
        "without_basis": enum(include_basis=False),
    }


def run_case(label, profile, configuration):
    with tempfile.TemporaryDirectory(prefix="retained-dependency-fields-") as directory:
        run = initialize(Path(directory), **configuration)
        try:
            op = run.operations[profile]
            with run.store.tx() as connection:
                oid = op["action"]["operation_id"]
                event = run.store.event(connection, profile, oid, "AUTHZ_GUARD", digest(op))
                checked = run.service.verifier.verify(connection, profile, op, event)
                if checked["decision"] != "T":
                    raise ValueError("Expected a valid signed fixture")
                projection = reconstructable_fields(op)
            return {"case": label, "profile": profile, **projection}
        finally:
            run.close()


def main():
    cases = [run_case(*case) for case in CASES]
    print(json.dumps({
        "cases": cases,
        "configurations": 2 * len(cases),
        "subsets_examined": 2 * sum(item["subsets_per_configuration"] for item in cases),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
