#!/usr/bin/env python3
"""Paired authorized audit and claim under transient source unavailability."""
import json
import tempfile
from pathlib import Path
from acceptance_unknown_matrix import availability_fault, state
from competition.profiles.w_seed import initialize
from competition.support.wire import ProtocolError, rec_ref, envelope
from competition.support.schema import COMPETITION_PROTO



def case(profile):
    with tempfile.TemporaryDirectory(prefix='audit-claim-') as folder:
        run = initialize(Path(folder))
        try:
            op = run.operations[profile]
            oid = op['action']['operation_id']
            ticket = run.w.prepare(profile, op, run.identity_proof(profile, op))['ticket_id']
            accepted = run.w.accept(profile, ticket, run.accept_proof(profile, ticket))
            before_counts = run.w.counts()
            proof = run.worker_proof(profile, oid, 'CLAIM')
            before, nonce = state(run, proof['claim']['nonce'])
            observed = None
            with availability_fault(run, profile, op, 'source_unreadable'):
                audit = run.w.audit(profile, oid, run.read_proof(profile, oid, 'AUDIT'))
                try:
                    run.w.claim(profile, oid, proof)
                except ProtocolError as exc:
                    observed = exc.code
                after, nonce_after = state(run, proof['claim']['nonce'])
                fault_counts = run.w.counts()
            receipt = audit['acceptance']
            who = run.actors[profile]['X']
            envelope(receipt, {who.kid: who}, now=int(receipt['body']['iat']), proto=COMPETITION_PROTO)
            first = run.w.claim(profile, oid, run.worker_proof(profile, oid, 'CLAIM'))
            retry = run.w.claim(profile, oid, run.worker_proof(profile, oid, 'CLAIM'))
            counts = run.w.counts()
            checks = {
                'signed_pending': accepted['receipt_state'] == 'SIGNED' and accepted['dispatch_state'] == 'PENDING',
                'audit_original_commit_and_signed_binding': rec_ref(audit['commit']) == proof['claim']['commit_ref'] == receipt['body']['payload']['commit_record_ref'],
                'fault_expected': observed == 'STATE_UNAVAILABLE',
                'accepted_state_unchanged': before == after and nonce == nonce_after == 0,
                'fault_counts_unchanged': all(before_counts[k] == fault_counts[k] for k in ('accepts', 'outbox', 'attempts', 'exec_invocations')),
                'same_attempt_on_retry': bool(first.get('attempt_id')) and first.get('attempt_id') == retry.get('attempt_id'),
                'one_attempt_no_execution': counts['attempts'] == 1 and counts['exec_invocations'] == 0,
            }
            return {'profile': profile, 'observed_code': observed, 'checks': checks, 'passed': all(checks.values())}
        finally:
            run.close()

if __name__ == '__main__':
    cases = [case(p) for p in ('IND-DEMO-1', 'MED-DEMO-1')]
    passed = all(c['passed'] for c in cases)
    print(json.dumps({'cases': cases, 'passed': passed}, sort_keys=True))
    raise SystemExit(0 if passed else 1)
