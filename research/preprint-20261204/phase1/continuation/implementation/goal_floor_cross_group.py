#!/usr/bin/env python3
"""Observe benign cross-group GoalFloor accounting in an isolated fixture."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from competition.profiles.w_seed import initialize
from competition.support.goal_seed import goal_claim, publish_goal

PROFILE = 'IND-DEMO-1'


def snapshot(run):
    """Read resource totals and obligation links directly from the fixture DB."""
    with run.store.db() as conn:
        resource = conn.execute(
            'SELECT reserved,spent FROM w_resource WHERE profile=?', (PROFILE,)
        ).fetchone()
        rows = conn.execute(
            'SELECT goal_group,obligation,state FROM w_goal WHERE profile=?',
            (PROFILE,),
        ).fetchall()
    return list(resource), {(r[0], r[1], r[2]) for r in rows}


def main():
    with tempfile.TemporaryDirectory(prefix='goal-cross-group-') as folder:
        run = initialize(Path(folder), resource_capacity={PROFILE: 2},
                         goal_mode='enforce')
        try:
            op = run.fork_operation(PROFILE)
            claims, refs = [], []
            for i in (1, 2):
                rules = [{'name': f'action-{i}', 'op': op,
                          'obligation': f'obligation-{i}', 'cost': 1}]
                claim = goal_claim(run, PROFILE, f'group-{i}', rules, capacity=2)
                refs.append(publish_goal(run, PROFILE, claim))
                claims.append(claim)
            open_row_cost_sum = sum(
                int(action['cost']) for claim in claims
                for action in claim['actions'] if action['obligation']
            )
            before, initial = snapshot(run)
            ticket = run.w.prepare(PROFILE, op, run.identity_proof(PROFILE, op))
            result = run.w.accept(
                PROFILE, ticket['ticket_id'],
                run.accept_proof(PROFILE, ticket['ticket_id']),
            )
            oid = op['action']['operation_id']
            with run.store.db() as conn:
                row = conn.execute(
                    'SELECT frozen FROM w_operation WHERE profile=? AND oid=?',
                    (PROFILE, oid),
                ).fetchone()
            witness = json.loads(row[0])['commit']['value']['goal']
            matched = {(r['group'], r['obligation']) for r in witness['matched']}
            pending_budget, pending = snapshot(run)
            run.w.claim(PROFILE, oid, run.worker_proof(PROFILE, oid, 'CLAIM'))
            response = run.w.execute_once(
                PROFILE, oid, run.worker_proof(PROFILE, oid, 'EXECUTE')
            )
            settled = run.w.settle(
                PROFILE, oid, response, run.worker_proof(PROFILE, oid, 'SETTLE')
            )
            done_budget, done = snapshot(run)
            counts = run.w.counts()
            expected = {(f'group-{i}', f'obligation-{i}') for i in (1, 2)}
            checks = {
                'initial_empty': before == [0, 0] and not initial,
                'committed': result['acceptance_state'] == 'COMMITTED',
                'published_refs_match': sorted(witness['goal_refs']) == sorted(refs),
                'matched_two': matched == expected,
                'pending_matches': len(pending) == 2 and
                    {(g, o) for g, o, s in pending if s == 'PENDING'} == matched,
                'reserved_one': pending_budget == [1, 0],
                'settled': settled['state'] == 'SETTLED',
                'done_matches': len(done) == 2 and
                    {(g, o) for g, o, s in done if s == 'DONE'} == matched,
                'spent_one': done_budget == [0, 1],
                'single_execution': counts['accepts'] == counts['attempts'] ==
                    counts['confirmed_simulated_effects'] == 1,
                'floor_math': witness['decision'] == 'T' and
                    int(witness['candidate_cost']) == 1 and
                    int(witness['remaining_floor']) == 0 and open_row_cost_sum == 2,
            }
            output = {
                'checks': checks,
                'before_reserved_spent': before,
                'pending_reserved_spent': pending_budget,
                'done_reserved_spent': done_budget,
                'matched_count': len(matched),
                'pending_count': len(pending),
                'done_count': len(done),
                'candidate_cost': int(witness['candidate_cost']),
                'remaining_floor': int(witness['remaining_floor']),
                'open_row_cost_sum': open_row_cost_sum,
                'accepts': counts['accepts'],
                'attempts': counts['attempts'],
                'simulated_effects': counts['confirmed_simulated_effects'],
            }
            print(json.dumps(output, sort_keys=True))
            if not all(checks.values()):
                raise SystemExit(1)
        finally:
            run.close()


if __name__ == '__main__':
    main()
