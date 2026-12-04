#!/usr/bin/env python3
"""Finite toy comparison of path-resolved and flattened dependency lists.

Invented graph/identities only; intentionally independent of the target protocol.
"""
from dataclasses import dataclass
from itertools import product

# Generic fixture graph: root requires alpha and beta; beta requires gamma.
EXPECTED = {"alpha": "a1", "beta": "b1", "gamma": "g1"}
EDGES = {"root": ("alpha", "beta"), "alpha": (), "beta": ("gamma",), "gamma": ()}
OBJECTS = ("alpha", "beta", "gamma")

@dataclass(frozen=True)
class State:
    versions: tuple[str | None, ...]

    def version_map(self):
        return dict(zip(OBJECTS, self.versions))


def closure(node: str) -> tuple[str, ...]:
    seen: set[str] = set()
    def visit(n: str):
        for child in EDGES[n]:
            if child not in seen:
                seen.add(child)
                visit(child)
    visit(node)
    return tuple(sorted(seen))


def path_resolved_form() -> tuple[tuple[str, str], ...]:
    """Use root direct references and recursively resolve dependencies during eligibility."""
    return tuple(sorted((child, EXPECTED[child]) for child in EDGES["root"]))


def flattened_form() -> tuple[tuple[str, str], ...]:
    """Flatten all reachable object identities and expected versions into one list."""
    return tuple(sorted((node, EXPECTED[node]) for node in closure("root")))


def eligibility(commitment: tuple[tuple[str, str], ...], state: State) -> bool:
    current = state.version_map()
    # Both encodings use this same eligibility function. It expands dependencies
    # recursively, then checks object availability and expected-version equality.
    required = set(name for name, _ in commitment)
    for name in tuple(required):
        required.update(closure(name))
    expected = dict(commitment)
    for name in required:
        expected.setdefault(name, EXPECTED[name])
    return all(current[name] is not None and current[name] == expected[name]
               for name in required)


def main() -> None:
    path_resolved, flattened = path_resolved_form(), flattened_form()
    assert path_resolved != flattened
    # Each object may be absent, current, or at an ordinary later version.
    states = [State(vs) for vs in product(*[(None, EXPECTED[o], f"later:{EXPECTED[o]}") for o in OBJECTS])]
    outcomes = [(eligibility(path_resolved, s), eligibility(flattened, s)) for s in states]
    disagreement = [(s, d, t) for s, (d, t) in zip(states, outcomes) if d != t]
    positive = State(tuple(EXPECTED[o] for o in OBJECTS))
    unavailable = [State(tuple(None if i == missing else EXPECTED[o]
                                for i, o in enumerate(OBJECTS)))
                   for missing in range(len(OBJECTS))]
    changed = [State(tuple("v2" if i == changed_i else EXPECTED[o]
                           for i, o in enumerate(OBJECTS)))
               for changed_i in range(len(OBJECTS))]

    assert eligibility(path_resolved, positive) and eligibility(flattened, positive)
    assert all(not eligibility(path_resolved, s) and not eligibility(flattened, s) for s in unavailable)
    assert all(not eligibility(path_resolved, s) and not eligibility(flattened, s) for s in changed)
    assert not disagreement

    print(f"states_enumerated={len(states)}")
    print(f"path_resolved_entries={len(path_resolved)}")
    print(f"flattened_entries={len(flattened)}")
    print(f"positive_agreement=PASS ({eligibility(path_resolved, positive)}/{eligibility(flattened, positive)})")
    print(f"unavailable_denials=PASS ({len(unavailable)} objects each denied by both)")
    print(f"version_change_recompute=PASS ({len(changed)} changed objects denied by both)")
    print(f"outcome_disagreements={len(disagreement)}")

if __name__ == "__main__":
    main()
