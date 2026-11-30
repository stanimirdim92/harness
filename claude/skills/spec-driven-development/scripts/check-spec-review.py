#!/usr/bin/env python3
"""Check a spec review receipt against the exact preapproval candidate and HEAD.

The receipt holds a header, one reviewer report that is a complete PASS (advisory
findings only, coverage, nothing unverified) and the reviewed inputs. This
mechanical check cannot authenticate a model invocation, evaluate findings, or
establish freshness of the other inputs. The command owns those checks.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys

REPORT = '## Independent specification review'
INPUTS = '## Reviewed inputs'
NONE = re.compile(r'None\.?')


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
    report, found, inputs = blocks[2].partition('\n' + INPUTS + '\n')
    if not found or not inputs.strip() or INPUTS in inputs:
        errors.append('missing reviewed inputs after the reviewer report')
    if not report.startswith(REPORT + '\n') or len(re.findall(rf'^{REPORT}$', blocks[2], re.M)) != 1:
        errors.append('receipt must hold exactly one actual independent reviewer report')
    sections = re.fullmatch(r'(.*?)^### Findings\n(.*?)^### Coverage\n(.*?)^### Not verified\n(.*)',
                            report, re.M | re.S)
    if not sections:
        return errors + ['missing findings, coverage or not-verified section in reviewer report']
    report_header, findings, coverage, not_verified = (part.strip() for part in sections.groups())
    for key in ('Candidate', 'Result', 'BLOCKER', 'REQUIRED'):
        matching = [line for line in report_header.splitlines() if line.startswith(key + ':')]
        if matching != [key + ': ' + expected[key]]:
            errors.append(f'actual reviewer report disagrees on {key}')
    advisory = re.search(r'^ADVISORY: ([0-9]+)$', report_header, re.M)
    if not advisory:
        errors.append('missing advisory count in reviewer report')
    # A PASS report lists advisory findings only, one `- [SR-n] ADVISORY` line each.
    listed = re.findall(r'^\s*[-*]\s*\**\[SR-\d+\]\W*(\w+)', findings, re.M)
    if any(severity != 'ADVISORY' for severity in listed):
        errors.append('reviewer report lists a finding that is not ADVISORY')
    if advisory and len(listed) != int(advisory.group(1)):
        errors.append('listed findings do not match the advisory count')
    if not listed and not NONE.fullmatch(findings):
        errors.append('findings must be None or [SR-n] lines')
    # Detail is indented. Any other top-level line could hold a finding the count above missed.
    if listed and any(line[0] not in ' \t' and not re.match(r'[-*]\s*\**\[SR-\d+\]', line)
                      for line in findings.splitlines() if line.strip()):
        errors.append('every top-level findings line must be a `- [SR-n]` line')
    if not coverage:
        errors.append('reviewer report has no coverage')
    if not NONE.fullmatch(not_verified):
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
