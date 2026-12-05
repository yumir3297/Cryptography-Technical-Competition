#!/usr/bin/env python3
"""Compare two independently issued and intact approval chains offline."""

import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from competition.profiles.w_seed import initialize  # noqa: E402
from competition.support.wire import digest, msgref  # noqa: E402

CASES = (
    ("pay-flag", "PAY-1", {"pay_mode": "FLAG"}),
    ("pay-insufficient", "PAY-1", {"pay_mode": "INSUFFICIENT"}),
    ("ind-inspect", "IND-DEMO-1", {"ind_label": "DEMO_UNCERTAIN"}),
    ("med", "MED-DEMO-1", {}),
)
OBSERVATIONS = ("decision", "status", "profile", "scope", "operation_id",
                "required_reviews", "deps", "deny_witness", "checks")


def issue_alternate(run, profile, original):
    alternate = copy.deepcopy(original)
    signing = copy.copy(run.base)
    signing.operations = {**run.operations, profile: alternate}
    alternate["reviews"] = [
        signing.sign(
            profile, "V", "Review", review["body"]["payload"],
            refs=review["body"]["refs"], deps=review["body"]["deps"],
            iat=int(review["body"]["iat"]), exp=int(review["body"]["exp"]),
        )
        for review in original["reviews"]
    ]
    return signing.resign_chain(profile, alternate, keep_permit_deps=False)


def review_diff(original, alternate):
    left = original["reviews"]
    right = alternate["reviews"]
    if len(left) != len(right) or not left:
        return []
    return [
        sorted(key for key in first["body"] if first["body"][key] != second["body"][key])
        if first["protected"] == second["protected"] else ["protected"]
        for first, second in zip(left, right, strict=True)
    ]


def run_case(label, profile, configuration):
    with tempfile.TemporaryDirectory(prefix="exact-review-reference-") as directory:
        run = initialize(Path(directory), **configuration)
        try:
            original = run.operations[profile]
            alternate = issue_alternate(run, profile, original)
            variants = (original, alternate)
            with run.store.tx() as connection:
                op_id = original["action"]["operation_id"]
                comparison_ref = digest(["local-comparison", profile, op_id])
                event = run.store.event(connection, profile, op_id, "AUTHZ_GUARD", comparison_ref)
                left, right = (run.w.guard.verify(connection, profile, op, event) for op in variants)

            changed_fields = review_diff(original, alternate)
            review_refs = [sorted(msgref(review) for review in op["reviews"]) for op in variants]
            exact_bindings_match = all(
                op[kind]["body"]["payload"]["review_refs"] == refs
                for op, refs in zip(variants, review_refs, strict=True)
                for kind in ("authorization", "issue", "permit")
            )
            comparisons = {
                "context_equal": original["ctx"] == alternate["ctx"],
                "basis_equal": original["basis"] == alternate["basis"],
                "actions_equal": original["action"] == alternate["action"],
                "business_observations_equal": all(left[key] == right[key] for key in OBSERVATIONS),
                "both_authorized": left["decision"] == right["decision"] == "T",
                "review_differs_only_by_message_id": bool(changed_fields)
                and all(fields == ["id"] for fields in changed_fields),
                "review_references_distinct": review_refs[0] != review_refs[1],
                "each_chain_binds_its_own_reviews": exact_bindings_match,
                "audit_chain_references_distinct": left["chain_refs"] != right["chain_refs"],
                "no_acceptance": run.w.counts()["accepts"] == 0,
            }
            return {
                "case": label, "profile": profile, "review_count": len(original["reviews"]),
                "required_purposes": original["required"],
                "passed": all(comparisons.values()), **comparisons,
            }
        finally:
            run.close()


def main():
    results = [run_case(*item) for item in CASES]
    passed = all(result["passed"] for result in results)
    print(json.dumps({"passed": passed, "cases": results}, sort_keys=True))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
