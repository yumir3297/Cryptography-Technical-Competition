#!/usr/bin/env python3
"""Check which source dependency row kinds can contain a source envelope."""

import ast
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[5]


def namespace_mapping():
    module = ast.parse((ROOT / "competition/profiles/authorization_pay.py").read_text())
    mappings = [
        ast.literal_eval(node.value)
        for node in ast.walk(module)
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "expected_kind" for target in node.targets)
    ]
    mapping, = mappings
    return mapping


def legacy_namespaces():
    module = ast.parse((ROOT / "competition/support/pay_records.py").read_text())
    checker = next(node for node in module.body
                   if isinstance(node, ast.FunctionDef) and node.name == "legacy_dep_structure")
    conditions = [
        ast.literal_eval(node.comparators[0])
        for node in ast.walk(checker)
        if isinstance(node, ast.Compare)
        and isinstance(node.left, ast.Name) and node.left.id == "ns"
        and len(node.ops) == 1 and isinstance(node.ops[0], ast.In)
        and isinstance(node.comparators[0], ast.Set)
    ]
    namespaces, = conditions
    return namespaces


def main():
    contract = ROOT / "system_dev/v26/contracts/pay1.schema.json"
    definitions = json.loads(contract.read_text())["$defs"]
    mapping = namespace_mapping()
    legacy = legacy_namespaces()
    supported = sorted(legacy & mapping.keys())
    nested = []
    flat = []
    for namespace in supported:
        if namespace == "BEHAVIOR":
            # BEHAVIOR uses the adapter's closed field check rather than JSON Schema.
            tree = ast.parse((ROOT / "competition/profiles/authorization_pay.py").read_text())
            if not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                       and node.func.id == "fields" and len(node.args) == 2
                       and isinstance(node.args[0], ast.Name) and node.args[0].id == "value"
                       and isinstance(node.args[1], ast.Set)
                       and ast.literal_eval(node.args[1]) == {"accepted_count", "count_cap", "inflight"}
                       for node in ast.walk(tree)):
                raise ValueError("BEHAVIOR closed-field check has changed")
            flat.append(namespace)
            continue
        value = definitions["Record_" + mapping[namespace]]["properties"]["value"]
        if "$ref" in value:
            value = definitions[value["$ref"].removeprefix("#/$defs/")]
        if value["additionalProperties"] is not False:
            raise ValueError(f"{namespace} no longer has a closed value schema")
        (nested if "source_envelope" in value["properties"] else flat).append(namespace)

    if nested != ["ORDER"] or legacy - set(mapping) != {"CONFIG"}:
        raise ValueError("PAY source row classification has changed")
    print(json.dumps({
        "closed_flat_namespaces": flat,
        "legacy_namespaces_without_load_support": sorted(legacy - set(mapping)),
        "source_envelope_namespaces": nested,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
