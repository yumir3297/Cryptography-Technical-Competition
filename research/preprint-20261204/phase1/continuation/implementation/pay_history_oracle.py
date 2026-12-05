#!/usr/bin/env python3
"""Defensive differential check of the PAY history classifier on synthetic rows."""

import json
import sys
from collections import Counter
from fractions import Fraction
from itertools import permutations, product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from competition.support.pay_records import history_int_v2  # noqa: E402

SCOPE = {"domain": "lab", "tenant": "tenant-1", "scenario": "payment"}
ACTION = {
    "scope": SCOPE,
    "payload": {"payer": "payer-a", "stage": "final", "currency": "CNY", "amount_minor": "1"},
}
POLICY = {"partition": "partition-a"}
CUTOFF = 100

# Minimum differing-case counts that trigger FLAG at each eligible support.
FLAG_AT = {3: 3, 4: 4, 5: 4}
EXPECTED_INTENT = {
    "CLEAR": (),
    "FLAG": ("ANOMALY",),
    "INSUFFICIENT": ("LOW_EVIDENCE",),
}


def case(case_id, action_class="PAY", ratio=3333, **changes):
    return dict(
        {
            "case_id": case_id,
            "intent": f"intent-{case_id}",
            "scope": SCOPE,
            "partition": POLICY["partition"],
            "payer": ACTION["payload"]["payer"],
            "stage": ACTION["payload"]["stage"],
            "currency": ACTION["payload"]["currency"],
            "event_at": "98",
            "known_at": "99",
            "ratio": str(ratio),
            "action_class": action_class,
            "revision": "1",
            "label": "CONFIRMED_GOOD",
        },
        **changes,
    )


def expected_result(actions):
    support = len(actions)
    different = actions.count("HOLD")
    if support < 3:
        return "INSUFFICIENT"
    return "FLAG" if different >= FLAG_AT[support] else "CLEAR"


def main():
    counts = Counter()
    modes = Counter()
    mismatches = []

    def check(group, rows, selected, amount=1, maximum=3, cutoff=CUTOFF):
        payload = dict(ACTION["payload"], amount_minor=str(amount))
        action = dict(ACTION, payload=payload)
        actual = history_int_v2(
            action, {"max_amount_minor": str(maximum)}, POLICY, {"cases": list(rows)}, str(cutoff),
        )
        selected_classes = [row["action_class"] for row in selected]
        outcome = expected_result(selected_classes)
        expected = {
            "feature": str(int(Fraction(amount, maximum) * 10000)),
            "selected_cases": tuple(row["case_id"] for row in selected),
            "support": str(len(selected)),
            "different": str(selected_classes.count("HOLD")),
            "result": outcome,
            "required_reviews": EXPECTED_INTENT[outcome],
        }
        counts[group] += 1
        modes[outcome] += 1
        if vars(actual) != expected:
            mismatches.append({
                "group": group, "case_ids": [row["case_id"] for row in rows],
                "expected": expected, "actual": vars(actual),
            })

    for support in range(6):
        for actions in product(("PAY", "HOLD"), repeat=support):
            selected = tuple(case(f"case-{index}", label) for index, label in enumerate(actions))
            check("all_class_vectors", selected[::-1], selected)

    # The dropped case is a HOLD. Choosing it over a PAY would change CLEAR to FLAG.
    ranked = (
        case("x", "HOLD"),
        case("a", "HOLD", 3334),
        case("b", "HOLD", 3332),
        case("y", "PAY", 3335),
        case("c", "PAY", 4333),
        case("z", "HOLD", 2333),
    )
    for ordering in permutations(ranked):
        check("cap_and_rank_permutations", ordering, ranked[:5])

    eligible = (case("near", "HOLD"), case("edge-high", "PAY", 4333), case("edge-low", "PAY", 2333))
    excluded = (
        case("other-scope", scope=dict(SCOPE, tenant="tenant-2")),
        case("other-partition", partition="partition-b"),
        case("other-payer", payer="payer-b"),
        case("other-stage", stage="other"),
        case("other-currency", currency="USD"),
        case("later-event", event_at="101", known_at="101"),
        case("later-knowledge", event_at="100", known_at="101"),
        case("outside-high", ratio=4334),
        case("outside-low", ratio=2332),
    )
    for mask in range(1 << len(excluded)):
        rows = tuple(row for index, row in enumerate(excluded) if mask & (1 << index))
        check("eligibility_filter_subsets", rows + eligible[::-1], eligible)

    on_cutoff = case("on-cutoff", event_at="100", known_at="100")
    for cutoff in (99, 100, 101):
        check("cutoff_equality", (on_cutoff,), () if cutoff < 100 else (on_cutoff,), cutoff=cutoff)

    for amount, maximum, feature in ((1, 10001, 0), (1, 3, 3333), (2, 3, 6666), (3, 3, 10000)):
        row = case("equal-feature", ratio=feature)
        check("feature_floor", (row,), (row,), amount=amount, maximum=maximum)

    result = {
        "passed": not mismatches,
        "cases": sum(counts.values()),
        "groups": dict(counts),
        "expected_modes": dict(modes),
        "mismatch_count": len(mismatches),
        "sample_mismatches": mismatches[:20],
    }
    print(json.dumps(result, sort_keys=True))
    return int(bool(mismatches))


if __name__ == "__main__":
    raise SystemExit(main())
