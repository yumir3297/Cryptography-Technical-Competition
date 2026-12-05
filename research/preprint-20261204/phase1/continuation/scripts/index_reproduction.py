#!/usr/bin/env python3
"""Index completed case records from batch directories against a clean checkout.

Usage: index_reproduction.py CHECKOUT PORTFOLIO_RELATIVE_TO_CHECKOUT BATCH [BATCH ...]
Prints JSON on success; incomplete cases without metadata are ignored.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if len(sys.argv) < 4:
        raise ValueError(__doc__)
    checkout = Path(sys.argv[1]).resolve(strict=True)
    relative = Path(sys.argv[2])
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('portfolio must be relative to checkout')
    portfolio = (checkout / relative).resolve(strict=True)
    portfolio.relative_to(checkout)
    def git(*args):
        return subprocess.check_output(['git', '-C', str(checkout), *args], text=True).strip()
    if Path(git('rev-parse', '--show-toplevel')).resolve() != checkout or git('status', '--porcelain', '--untracked-files=all'):
        raise ValueError('checkout must be the clean repository root')
    commit = git('rev-parse', 'HEAD')
    catalog_bytes = (portfolio / 'scripts/reproduction_checks.json').read_bytes()
    cases = json.loads(catalog_bytes)['cases']
    by_id = {c['id']: c for c in cases}
    if len(by_id) != len(cases):
        raise ValueError('duplicate catalogue id')
    records = {}
    for batch_ordinal, batch_arg in enumerate(sys.argv[3:], 1):
        batch = Path(batch_arg).resolve(strict=True)
        for metadata in sorted(batch.glob('*/metadata.json')):
            record = json.loads(metadata.read_bytes())
            ident = record['id']
            if ident not in by_id or metadata.parent.name != ident or ident in records:
                raise ValueError(f'unknown, misplaced or duplicate record: {ident}')
            case = by_id[ident]
            pins = case.get('pinned_checkouts', [])
            if case.get('cwd', '').startswith('@scratch@'):
                expected_git = {}
            elif pins and case.get('cwd') == pins[0]['path']:
                expected_git = {'root': record['case']['pinned_checkouts'][0]['path'], 'commit': pins[0]['commit']}
            else:
                expected_git = {'root': str(checkout), 'commit': commit}
            if record['git'] != expected_git:
                raise ValueError(f'checkout mismatch: {ident}')
            expected_inputs = {}
            for value in case.get('inputs', []):
                expanded = value.replace('@root@', str(checkout)).replace('@portfolio@', str(portfolio))
                source = Path(expanded)
                if not source.is_absolute():
                    source = checkout / source
                source = source.resolve(strict=True)
                key = str(source.relative_to(checkout))
                expected_inputs[key] = digest(source.read_bytes())
            if record['input_hashes'] != expected_inputs:
                raise ValueError(f'input hash mismatch: {ident}')
            stdout = (metadata.parent / 'stdout.log').read_bytes()
            stderr = (metadata.parent / 'stderr.log').read_bytes()
            output = (stdout + stderr).decode('utf-8', errors='replace')
            required = {p: bool(re.search(p, output, re.MULTILINE)) for p in case.get('require', [])}
            forbidden = {p: bool(re.search(p, output, re.MULTILINE)) for p in case.get('forbid', [])}
            if (record['status'] != 'PASS' or record['group'] != case['group'] or
                record['exit'] != case.get('expected_exit', 0) or record['expected_exit'] != case.get('expected_exit', 0) or
                record['require_matches'] != required or record['forbid_matches'] != forbidden or
                not all(required.values()) or any(forbidden.values())):
                raise ValueError(f'case validation failed: {ident}')
            if 'stdout_equal_file' in case:
                target = case['stdout_equal_file'].replace('@root@', str(checkout)).replace('@portfolio@', str(portfolio))
                target = Path(target)
                if not target.is_absolute():
                    target = checkout / target
                if not record['stdout_equal'] or stdout != target.read_bytes():
                    raise ValueError(f'stdout mismatch: {ident}')
            fields = ('id', 'group', 'status', 'start_utc', 'end_utc', 'exit', 'expected_exit', 'require_matches', 'forbid_matches')
            item = {k: record[k] for k in fields}
            item.update(stdout_sha256=digest(stdout), stderr_sha256=digest(stderr), batch_ordinal=batch_ordinal)
            if 'stdout_equal_file' in case:
                item['byte_identical_stdout'] = True
            records[ident] = item
    missing = set(by_id) - set(records)
    if missing:
        raise ValueError(f'missing completed records: {sorted(missing)}')
    checks = [records[c['id']] for c in cases]
    print(json.dumps({'clean_checkout_commit': commit, 'catalog_sha256': digest(catalog_bytes),
        'registered_checks': len(cases), 'passed_checks': len(checks),
        'counts_by_group': dict(Counter(c['group'] for c in checks)), 'checks': checks}, indent=2, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f'index failed: {exc}')
