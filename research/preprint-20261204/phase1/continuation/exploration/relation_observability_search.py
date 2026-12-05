#!/usr/bin/env python3
"""Finite, offline observability search over the frozen G6 relation groups.

This is a diagnostic experiment over a hand-declared abstract corpus.  It does
not model protocol messages, mutations, exploits, replay, vulnerabilities,
verifier weakening, or real inputs.  The ten coordinates are the group names
frozen in ``G6_RELATION_GROUPS.md`` and each row has an independently declared
business verdict and audit label.

For all 2**10 subsets, the script checks whether each retained projection
class has one value for (1) the business verdict and (2) the pair
(business verdict, audit label).  A passing subset is therefore only a
single-valued lookup on this finite corpus; it is not a global or
actual-semantics claim.  The corpus and all subset rows are printed as stable
JSON so the result can be independently checked with pairwise difference
hitting sets.
"""

from __future__ import annotations

import json
from itertools import combinations
from typing import Any, Iterable


GROUPS = (
    "operation_context",
    "source_evidence_decision_input",
    "authorization_semantics",
    "specific_approval_attribution",
    "issuer_dependency_commitment",
    "independent_dependency_derivation",
    "coverage_conflict_determination",
    "denial_scope",
    "acceptance_currentness",
    "freeze_receipt_attribution",
)


def row(scenario_id: str, values: tuple[str, ...], verdict: str, audit: str) -> dict[str, Any]:
    assert len(values) == len(GROUPS)
    return {
        "scenario_id": scenario_id,
        "observations": list(values),
        "verdict": verdict,
        "audit": audit,
    }


# Values are abstract observation labels only.  In particular, no row is a
# serialized message or a concrete input.  Rows A/E deliberately agree on the
# business result while differing in approval attribution (group 4).
CORPUS = (
    row("verified_normal", (
        "ctx:stable", "evidence:checked", "auth:valid", "approval:delegated",
        "issuer:fixed", "derive:complete", "coverage:exact", "denial:none",
        "current:yes", "receipt:bound",
    ), "ACCEPT", "approval:delegated"),
    row("verified_normal_direct_approval", (
        "ctx:stable", "evidence:checked", "auth:valid", "approval:direct",
        "issuer:fixed", "derive:complete", "coverage:exact", "denial:none",
        "current:yes", "receipt:bound",
    ), "ACCEPT", "approval:direct"),
    row("ordinary_publication", (
        "ctx:stable", "evidence:ordinary", "auth:valid", "approval:delegated",
        "issuer:fixed", "derive:complete", "coverage:exact", "denial:none",
        "current:yes", "receipt:bound",
    ), "ACCEPT", "publication:ordinary"),
    row("ordinary_publication_pending", (
        "ctx:stable", "evidence:ordinary", "auth:valid", "approval:delegated",
        "issuer:fixed", "derive:complete", "coverage:exact", "denial:none",
        "current:pending", "receipt:bound",
    ), "UNKNOWN", ""),
    row("pending_approval", (
        "ctx:stable", "evidence:checked", "auth:pending", "approval:pending",
        "issuer:fixed", "derive:complete", "coverage:exact", "denial:none",
        "current:yes", "receipt:bound",
    ), "UNKNOWN", ""),
    row("unknown_source", (
        "ctx:stable", "evidence:unknown", "auth:valid", "approval:delegated",
        "issuer:fixed", "derive:complete", "coverage:unknown", "denial:none",
        "current:yes", "receipt:bound",
    ), "UNKNOWN", ""),
    row("business_reject_conflict", (
        "ctx:stable", "evidence:checked", "auth:invalid", "approval:delegated",
        "issuer:fixed", "derive:complete", "coverage:conflict", "denial:active",
        "current:yes", "receipt:bound",
    ), "REJECT", "denial:active"),
    row("business_reject_currentness", (
        "ctx:stable", "evidence:checked", "auth:invalid", "approval:delegated",
        "issuer:fixed", "derive:complete", "coverage:conflict", "denial:active",
        "current:no", "receipt:bound",
    ), "REJECT", "denial:active"),
    row("verified_with_distinct_receipt", (
        "ctx:stable", "evidence:checked", "auth:valid", "approval:delegated",
        "issuer:fixed", "derive:complete", "coverage:exact", "denial:none",
        "current:yes", "receipt:archived",
    ), "ACCEPT", "receipt:archived"),
)


def projection(values: Iterable[str], mask: int) -> tuple[str, ...]:
    return tuple(value for index, value in enumerate(values) if mask & (1 << index))


def conflicts(mask: int, label_fields: tuple[str, ...]) -> tuple[int, tuple[dict[str, Any], ...]]:
    classes: dict[tuple[str, ...], set[tuple[str, ...]]] = {}
    for item in CORPUS:
        key = projection(item["observations"], mask)
        label = tuple(item[field] for field in label_fields)
        classes.setdefault(key, set()).add(label)
    conflict_classes = tuple(
        {"projection": list(key), "labels": [list(label) for label in sorted(labels)]}
        for key, labels in sorted(classes.items()) if len(labels) > 1
    )
    return len(conflict_classes), conflict_classes


def subset_record(mask: int) -> dict[str, Any]:
    business_count, business_detail = conflicts(mask, ("verdict",))
    joint_count, joint_detail = conflicts(mask, ("verdict", "audit"))
    return {
        "mask": f"{mask:010b}",
        "kept_groups": [GROUPS[index] for index in range(len(GROUPS)) if mask & (1 << index)],
        "projection_class_count": len({projection(item["observations"], mask) for item in CORPUS}),
        "business_conflicting_class_count": business_count,
        "joint_conflicting_class_count": joint_count,
        "business_pass": business_count == 0,
        "joint_pass": joint_count == 0,
        "business_conflicts": list(business_detail),
        "joint_conflicts": list(joint_detail),
    }


def inclusion_minima(records: list[dict[str, Any]], field: str) -> list[list[str]]:
    passing = [set(record["kept_groups"]) for record in records if record[field]]
    minima = [candidate for candidate in passing if not any(other < candidate for other in passing)]
    return [sorted(candidate, key=GROUPS.index) for candidate in sorted(minima, key=lambda x: (len(x), sorted(x)))]


def cardinality_minimum(records: list[dict[str, Any]], field: str) -> int | None:
    sizes = [len(record["kept_groups"]) for record in records if record[field]]
    return min(sizes) if sizes else None


def minimum_cardinality_subsets(records: list[dict[str, Any]], field: str) -> list[str]:
    minimum = cardinality_minimum(records, field)
    if minimum is None:
        return []
    return [record["mask"] for record in records if record[field] and len(record["kept_groups"]) == minimum]


def named_contrasts() -> list[dict[str, Any]]:
    contrasts = []
    for left, right in combinations(CORPUS, 2):
        differing = [
            GROUPS[index]
            for index, (a, b) in enumerate(zip(left["observations"], right["observations"]))
            if a != b
        ]
        if left["verdict"] != right["verdict"] or left["audit"] != right["audit"]:
            contrasts.append({
                "left": left["scenario_id"],
                "right": right["scenario_id"],
                "differing_groups": differing,
                "business_labels": [left["verdict"], right["verdict"]],
                "joint_labels": [[left["verdict"], left["audit"]], [right["verdict"], right["audit"]]],
            })
    return contrasts


def main() -> None:
    records = [subset_record(mask) for mask in range(1 << len(GROUPS))]
    output = {
        "experiment": "g6_relation_observability_search",
        "scope": "finite_synthetic_abstract_corpus_only",
        "groups": list(GROUPS),
        "subset_count": len(records),
        "corpus": list(CORPUS),
        "named_input_contrasts": named_contrasts(),
        "summary": {
            "business_passing_subset_count": sum(record["business_pass"] for record in records),
            "joint_passing_subset_count": sum(record["joint_pass"] for record in records),
            "business_distinct_projection_class_counts": sorted({record["projection_class_count"] for record in records}),
            "joint_distinct_projection_class_counts": sorted({record["projection_class_count"] for record in records}),
            "business_cardinality_minimum": cardinality_minimum(records, "business_pass"),
            "joint_cardinality_minimum": cardinality_minimum(records, "joint_pass"),
            "business_minimum_cardinality_subsets": minimum_cardinality_subsets(records, "business_pass"),
            "joint_minimum_cardinality_subsets": minimum_cardinality_subsets(records, "joint_pass"),
            "distinct_business_output_labels": sorted({item["verdict"] for item in CORPUS}),
            "distinct_joint_output_labels": sorted({(item["verdict"], item["audit"]) for item in CORPUS}),
            "business_inclusion_minima": inclusion_minima(records, "business_pass"),
            "joint_inclusion_minima": inclusion_minima(records, "joint_pass"),
        },
        "subsets": records,
    }
    print(json.dumps(output, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
