#!/usr/bin/env python3
"""Validate a published ACP authentication flow with the pinned schemas."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

SOURCE_COMMIT = "7fdd78df677a94dce04c770644b0fbbb1401272b"
VERSION = "2026-04-17"
EXAMPLES = (
    ("create_authentication_session_request_with_channel_and_acquirer_details", "DelegateAuthenticationCreateRequest"),
    ("create_authentication_session_response_pending", "DelegateAuthenticationSession"),
    ("authenticate_request_fingerprint_success", "DelegateAuthenticationAuthenticateRequest"),
    ("authenticate_response_frictionless_authenticated", "DelegateAuthenticationSession"),
    ("retrieve_session_response_authenticated", "DelegateAuthenticationSessionWithResult"),
)


def load(path):
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    checkout = parser.parse_args().checkout.resolve()
    revision = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
    if revision != SOURCE_COMMIT:
        raise ValueError(f"Expected ACP {SOURCE_COMMIT}, found {revision}")
    status = subprocess.check_output(["git", "-C", str(checkout), "status", "--porcelain"], text=True)
    if status:
        raise ValueError("Expected a clean reference checkout")
    schema, schema_sha = load(checkout / f"spec/{VERSION}/json-schema/schema.delegate_authentication.json")
    examples, examples_sha = load(checkout / f"examples/{VERSION}/examples.delegate_authentication.json")
    Draft202012Validator.check_schema(schema)
    def validate(definition, instance):
        validator = Draft202012Validator(
            {**schema, "$ref": f"#/$defs/{definition}"}, format_checker=FormatChecker(),
        )
        return [
            {"keyword": error.validator, "schema_path": list(error.absolute_schema_path)}
            for error in validator.iter_errors(instance)
        ]

    outcomes = {key: validate(definition, examples[key]) for key, definition in EXAMPLES}
    retrieval_key, retrieval_definition = EXAMPLES[-1]
    definitions = schema["$defs"]
    embedded = definitions[retrieval_definition]["examples"][0]
    embedded_errors = validate(retrieval_definition, embedded)
    expected_error = [{"keyword": "additionalProperties", "schema_path": ["allOf", 0, "additionalProperties"]}]

    request, pending, _, authenticated, retrieval = (examples[key] for key, _ in EXAMPLES)
    session_matches = (
        pending["authentication_session_id"]
        == authenticated["authentication_session_id"]
        == retrieval["authentication_session_id"]
    )
    phases_match = [row["status"] for row in (pending, authenticated, retrieval)] == [
        "pending", "authenticated", "authenticated",
    ]
    result = retrieval["authentication_result"]
    checks = {
        "four_flow_examples_validate": all(not outcomes[key] for key, _ in EXAMPLES[:-1]),
        "retrieval_conflict_observed": outcomes[retrieval_key] == expected_error,
        "embedded_retrieval_conflict_observed": embedded_errors == expected_error,
        "result_value_validates_alone": not validate("AuthenticationResult", result),
        "session_id_matches_across_responses": session_matches,
        "pending_then_authenticated": phases_match,
        "create_contains_checkout_session": bool(request["checkout_session_id"]),
        "result_contains_3ds_fields": {"three_ds_cryptogram", "transaction_id", "version"} <= result.keys(),
    }
    passed = all(checks.values())
    print(json.dumps({
        "passed": passed, "reference_commit": revision, "schema_version": VERSION,
        "schema_sha256": schema_sha, "examples_sha256": examples_sha,
        "example_validation": outcomes, "embedded_retrieval_errors": embedded_errors,
        "matched_examples": sum(not errors for errors in outcomes.values()),
        "checks": checks,
    }, sort_keys=True))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
