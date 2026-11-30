#!/usr/bin/env python3
"""Check a spec review receipt against the exact preapproval candidate and HEAD.

This mechanical check cannot authenticate a model invocation, evaluate findings,
or establish freshness of external sources. The command owns those checks.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys


def fingerprint(spec: Path) -> str:
    head = subprocess.run(['git', '-C', str(spec.resolve().parent), 'rev-parse',
                           '--verify', 'HEAD'], check=True, capture_output=True).stdout.strip()
    return 'sha256:' + hashlib.sha256(spec.read_bytes()).hexdigest() + '@git:' + head.decode('ascii')


def verify(spec: Path, receipt: Path) -> list[str]:
    text = receipt.read_text(encoding='utf-8')
    # Only the header, never the quoted report, may supply the receipt fields.
    blocks = re.split(r'\n[ \t]*\n', text.strip(), maxsplit=2)
    if len(blocks) != 3 or blocks[0] != '# Specification review receipt':
        return ['missing receipt heading, header or reviewer report']
    fields = {}
    for line in blocks[1].splitlines():
        key, sep, value = line.partition(': ')
        if not sep or key in fields:
            return ['malformed or duplicate receipt field']
        fields[key] = value
    expected = {'Candidate': fingerprint(spec), 'Result': 'PASS', 'BLOCKER': '0',
                'REQUIRED': '0', 'Not verified': 'None'}
    errors = [f'{key}: expected {value}, got {fields.get(key)!r}'
              for key, value in expected.items() if fields.get(key) != value]
    if set(fields) != set(expected):
        errors.append('receipt header has missing or unexpected fields')
    report = blocks[2]
    lines = report.splitlines()
    if not lines or lines[0] != '## Independent specification review':
        errors.append('missing actual independent reviewer report')
    report_header = report.split('### Findings', 1)[0].splitlines()
    for key in ('Candidate', 'Result', 'BLOCKER', 'REQUIRED'):
        matching = [line for line in report_header if line.startswith(key + ':')]
        if matching != [key + ': ' + expected[key]]:
            errors.append(f'actual reviewer report disagrees on {key}')
    if not re.search(r'^ADVISORY: [0-9]+$', '\n'.join(report_header), re.M):
        errors.append('missing advisory count in reviewer report')
    if '### Findings' not in report or '### Coverage' not in report:
        errors.append('missing findings or coverage in reviewer report')
    if not re.search(r'^### Not verified\n(?:[ \t]*\n)?None[ \t]*$', report, re.M):
        errors.append('reviewer did not report complete verification')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('fingerprint')
    p.add_argument('spec', type=Path)
    p = sub.add_parser('check')
    p.add_argument('spec', type=Path)
    p.add_argument('receipt', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'fingerprint':
            print(fingerprint(args.spec))
            return 0
        errors = verify(args.spec, args.receipt)
    except (OSError, UnicodeError, subprocess.CalledProcessError) as exc:
        print(f'SPEC REVIEW BLOCKED: {exc}', file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print(f'FAIL: {error}', file=sys.stderr)
        return 1
    print('SPEC REVIEW RECEIPT PASS (candidate and HEAD match)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
