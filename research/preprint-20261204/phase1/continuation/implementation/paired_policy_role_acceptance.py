#!/usr/bin/env python3
"""Check intact IND Guard bundles after both POLICY and G ROLE publication."""

import json
import tempfile
from pathlib import Path

from competition.core.trusted_state import ROLES, prefix
from competition.profiles.w_seed import initialize
from competition.support.wire import require

from shared_policy_positive import PROFILE, _accept, _current
from three_policy_lifecycles import audit, publish_policy_and_issue, read_committed


def case(order):
    with tempfile.TemporaryDirectory(prefix="paired-policy-role-") as directory:
        run = initialize(Path(directory))
        try:
            seed = run.operations[PROFILE]
            policy_key = prefix(PROFILE)
            role_key = policy_key + [run.actors[PROFILE]["G"].name, ROLES[PROFILE]["G"]]
            previous = {
                "POLICY": _current(run, "POLICY", policy_key),
                "ROLE": _current(run, "ROLE", role_key),
            }
            if order == "role_then_policy":
                run.base.update_role(PROFILE, "G")
                operation = publish_policy_and_issue(run, seed, 2)
            else:
                intermediate = publish_policy_and_issue(run, seed, 2)
                run.base.update_role(PROFILE, "G")
                operation = run.fork_operation(PROFILE, intermediate)
            current = {
                "POLICY": _current(run, "POLICY", policy_key),
                "ROLE": _current(run, "ROLE", role_key),
            }
            for namespace in previous:
                require(int(current[namespace]["revision"]) == int(previous[namespace]["revision"]) + 1,
                        "FIXTURE_PAIRED_PUBLICATION")
                require(current[namespace]["ref"] != previous[namespace]["ref"], "FIXTURE_DISTINCT_REFS")

            result = _accept(run, operation)
            require(result["receipt_state"] == "SIGNED", "FIXTURE_SIGNED_RECEIPT")
            frozen = read_committed(run, operation, 2)
            deps = frozen["commit"]["value"]["checked_deps"]
            for namespace, key in (("POLICY", policy_key), ("ROLE", role_key)):
                dep, = [row for row in deps if row["namespace"] == namespace and row["key"] == key]
                require({field: dep[field] for field in ("revision", "ref")} == current[namespace],
                        "FIXTURE_CURRENT_PAIR")
            audit(run, operation, frozen)
            counts = run.w.counts()
            require(tuple(counts[key] for key in ("accepts", "outbox", "attempts", "exec_invocations"))
                    == (1, 1, 0, 0), "FIXTURE_SINGLE_ACCEPT")
            return {"order": order, "frozen_current_pair": True, "receipt_bound": True,
                    "revisions": {namespace: value["revision"] for namespace, value in current.items()}}
        finally:
            run.close()


if __name__ == "__main__":
    cases = [case(order) for order in ("policy_then_role", "role_then_policy")]
    print(json.dumps({"passed": True, "profile": PROFILE, "cases": cases}, sort_keys=True))
