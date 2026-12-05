#!/usr/bin/env python3
"""Count successful authoritative current reads in isolated normal acceptance."""
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from competition.profiles.w_seed import initialize
from competition.w_cases import public_snapshot
from acceptance_unknown_matrix import PROFILES


def case(profile):
    with tempfile.TemporaryDirectory(prefix='current-ns-trace-') as folder:
        run = initialize(Path(folder))
        try:
            op = run.operations[profile]
            counts = {'prepare': Counter(), 'accept': Counter()}
            guard_inputs = []
            phase = 'prepare'
            source = run.w.source
            original_current = source.current
            original_verify = run.w.guard.verify
            def current(c, p, ns, key):
                value = original_current(c, p, ns, key)
                counts[phase][ns] += 1
                return value
            def verify(c, p, guarded_op, event):
                guard_inputs.append(sorted({d['namespace'] for d in guarded_op['deps']}))
                return original_verify(c, p, guarded_op, event)
            identity = run.identity_proof(profile, op)
            with patch.object(source, 'current', current), patch.object(run.w.guard, 'verify', verify):
                ticket = run.w.prepare(profile, op, identity)['ticket_id']
                proof = run.accept_proof(profile, ticket)
                phase = 'accept'
                result = run.w.accept(profile, ticket, proof)
            snap = public_snapshot(run, profile, op['action']['operation_id'])
            declared = sorted({d['namespace'] for d in op['deps']})
            frozen = sorted({d['namespace'] for d in snap['commit']['value']['checked_deps']})
            observed = set(counts['prepare']) | set(counts['accept'])
            checks = {'committed': result['acceptance_state'] == 'COMMITTED',
                      'normal_outbox': snap['outbox']['state'] == 'PENDING',
                      'one_acceptance_outbox_no_attempt_effect': tuple(snap['counts'][x] for x in ('accepts','outbox','attempts','exec_invocations')) == (1,1,0,0),
                      'no_tool_effect': snap['effect_count'] == 0,
                      'guard_inputs_match_declared': bool(guard_inputs) and all(x == declared for x in guard_inputs),
                      'frozen_matches_declared_namespaces': frozen == declared}
            return {'profile': profile, 'successful_current_calls': {k: dict(sorted(v.items())) for k,v in counts.items()},
                    'guard_input_namespaces': declared, 'frozen_checked_namespaces': frozen,
                    'observed_not_declared': sorted(observed - set(declared)), 'guard_invocations': len(guard_inputs),
                    'checks': checks, 'passed': all(checks.values())}
        finally:
            run.close()

if __name__ == '__main__':
    cases = [case(p) for p in PROFILES]
    print(json.dumps({'passed': all(c['passed'] for c in cases), 'cases': cases}, sort_keys=True))
    sys.exit(not all(c['passed'] for c in cases))
