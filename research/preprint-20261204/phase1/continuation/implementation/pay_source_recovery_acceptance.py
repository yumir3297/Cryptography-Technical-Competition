#!/usr/bin/env python3
"""Verify failure and same-ticket recovery for an authenticated PAY source row."""

import json
import tempfile
from pathlib import Path

from acceptance_unknown_matrix import state, unavailable_row
from accepted_projection_matrix import verify_message
from guard_bundle_edges import assert_field, check_edge_sets
from pay_dependency_oracle import PROFILE, _deps, _expected_projections
from pay_source_projection_acceptance import publish_source_dependencies

from competition.core.trusted_state import enc, prefix
from competition.profiles.w_seed import initialize
from competition.support.wire import ProtocolError, rec_ref
from competition.w_cases import public_snapshot


def run_case(mode, namespace):
    with tempfile.TemporaryDirectory(prefix="pay-source-recovery-") as directory:
        run = initialize(Path(directory), pay_mode=mode)
        try:
            seed = run.operations[PROFILE]
            source_key = prefix(PROFILE) + ["source-recovery-control"]
            row = {
                "version": "2.6", "profile": PROFILE, "kind": "BEHAVIOR_STATE",
                "scope": seed["action"]["scope"],
                "value": {"accepted_count": "0", "count_cap": "32", "inflight": []},
            }
            ref = run.base.publish(PROFILE, "BEHAVIOR", source_key, row)
            dep = {"namespace": "BEHAVIOR", "key": source_key, "revision": "1", "ref": ref}
            publish_source_dependencies(run, seed, [dep])
            operation = run.fork_operation(PROFILE, seed)
            payload = operation["action"]["payload"]
            fault_key = source_key if namespace == "BEHAVIOR" else prefix(PROFILE) + [
                payload["order_id"], payload["stage"],
            ]
            expected, basis, purpose = _expected_projections(run, operation)
            assert_field(_deps(operation["basis"]["value"]["deps"]), basis, "Basis")
            assert_field(set(_deps([dep])) <= set(expected), True, "source-only dependency")
            refs, edges = check_edge_sets(operation, run.actors[PROFILE])
            ticket = run.w.prepare(PROFILE, operation, run.identity_proof(PROFILE, operation))["ticket_id"]
            proof = run.accept_proof(PROFILE, ticket)
            nonce = proof["claim"]["nonce"]
            before = state(run, nonce)
            with unavailable_row(run, "a_current", "profile=? AND namespace=? AND key=?",
                                 (PROFILE, namespace, enc(fault_key))):
                try:
                    run.w.accept(PROFILE, ticket, proof)
                except ProtocolError as error:
                    rejected = error.code
                else:
                    raise ValueError("Expected unavailable authority row to block acceptance")
                assert_field(rejected, "STATE_UNAVAILABLE", "outage refusal")
                assert_field(state(run, nonce), before, "transaction and nonce rollback")
            result = run.w.accept(PROFILE, ticket, proof)
            assert_field(result["acceptance_state"], "COMMITTED", "same-ticket recovery")
            assert_field(state(run, nonce)[1], 1, "nonce consumed only on recovery")
            snapshot = public_snapshot(run, PROFILE, operation["action"]["operation_id"])
            commit = snapshot["commit"]
            assert_field(_deps(commit["value"]["checked_deps"]), expected, "recovered projection")
            with run.store.db() as conn:
                stored = conn.execute("SELECT frozen FROM w_operation WHERE oid=?",
                                      (operation["action"]["operation_id"],)).fetchone()
            assert_field(json.loads(stored["frozen"])["guard"]["chain_refs"], refs, "recovered Guard references")
            receipt = result["acceptance"]
            assert_field(verify_message(run.actors[PROFILE]["X"], receipt), True, "X signature")
            assert_field(receipt["body"]["payload"]["commit_record_ref"], rec_ref(commit), "receipt binding")
            counts = run.w.counts()
            assert_field(tuple(counts[k] for k in ("accepts", "outbox", "attempts", "exec_invocations")),
                         (1, 1, 0, 0), "no effect dispatch")
            return {"mode": mode, "missing_namespace": namespace, "outage_result": rejected,
                    "rollback_preserved": True, "same_ticket_and_proof": True,
                    "frozen_source_revision": 1, "receipt_verified": True,
                    "review_purpose": purpose, "checked_edges": edges}
        finally:
            run.close()


if __name__ == "__main__":
    print(json.dumps({
        "passed": True,
        "cases": [run_case(mode, namespace) for mode in ("CLEAR", "FLAG", "INSUFFICIENT")
                  for namespace in ("BEHAVIOR", "ORDER")],
    }, sort_keys=True))
