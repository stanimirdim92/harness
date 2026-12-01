"""Check a review receipt against the exact preapproval candidate and HEAD.

Shared by check-spec-review.py and check-plan-review.py. The receipt holds a
header, one reviewer report that is a complete PASS (advisory findings only,
coverage, nothing unverified) and the reviewed inputs. This mechanical check
cannot authenticate a model invocation, evaluate findings, or establish
freshness of the other inputs. The command owns those checks.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys

INPUTS = '## Reviewed inputs'
NONE = re.compile(r'None\.?')


def fingerprint(*files: Path) -> str:
    """One file: the hash of its bytes. Several: the hash of their hashes, in order."""
    head = subprocess.run(['git', '-C', str(files[0].resolve().parent), 'rev-parse',
                           '--verify', 'HEAD'], check=True, capture_output=True).stdout.strip()
    digests = [hashlib.sha256(f.read_bytes()).hexdigest() for f in files]
    digest = digests[0] if len(digests) == 1 else hashlib.sha256('\n'.join(digests).encode()).hexdigest()
    return 'sha256:' + digest + '@git:' + head.decode('ascii')


def verify(files, receipt: Path, title: str, report_heading: str, prefix: str) -> list[str]:
    text = receipt.read_text(encoding='utf-8')
    # Only the header, never the quoted report, may supply the receipt fields.
    blocks = re.split(r'\n[ \t]*\n', text.strip(), maxsplit=2)
    if len(blocks) != 3 or blocks[0] != title:
        return ['missing receipt heading, header or reviewer report']
    fields = {}
    for line in blocks[1].splitlines():
        key, sep, value = line.partition(': ')
        if not sep or key in fields:
            return ['malformed or duplicate receipt field']
        fields[key] = value
    expected = {'Candidate': fingerprint(*files), 'Result': 'PASS', 'BLOCKER': '0',
                'REQUIRED': '0', 'Not verified': 'None'}
    errors = [f'{key}: expected {value}, got {fields.get(key)!r}'
              for key, value in expected.items() if fields.get(key) != value]
    if set(fields) != set(expected):
        errors.append('receipt header has missing or unexpected fields')
    report, found, inputs = blocks[2].partition('\n' + INPUTS + '\n')
    if not found or not inputs.strip() or INPUTS in inputs:
        errors.append('missing reviewed inputs after the reviewer report')
    if not report.startswith(report_heading + '\n') or len(re.findall(rf'^{report_heading}$', blocks[2], re.M)) != 1:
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
    # A PASS report lists advisory findings only, one `- [<prefix>-n] ADVISORY` line each.
    listed = re.findall(rf'^\s*[-*]\s*\**\[{prefix}-\d+\]\W*(\w+)', findings, re.M)
    if any(severity != 'ADVISORY' for severity in listed):
        errors.append('reviewer report lists a finding that is not ADVISORY')
    if advisory and len(listed) != int(advisory.group(1)):
        errors.append('listed findings do not match the advisory count')
    if not listed and not NONE.fullmatch(findings):
        errors.append(f'findings must be None or [{prefix}-n] lines')
    if not coverage:
        errors.append('reviewer report has no coverage')
    if not NONE.fullmatch(not_verified):
        errors.append('reviewer did not report complete verification')
    return errors


def main(description, label, verify_files, names):
    """`names` are the candidate's file arguments; all after the first are optional."""
    parser = argparse.ArgumentParser(description=description)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('fingerprint', 'check'):
        p = sub.add_parser(command)
        p.add_argument(names[0], type=Path)
        for name in names[1:]:
            p.add_argument('--' + name, type=Path)
        if command == 'check':
            p.add_argument('receipt', type=Path)
    args = parser.parse_args()
    files = [f for f in (getattr(args, name) for name in names) if f]
    try:
        if args.command == 'fingerprint':
            print(fingerprint(*files))
            return 0
        errors = verify_files(files, args.receipt)
    except (OSError, UnicodeError, subprocess.CalledProcessError) as exc:
        print(f'{label} REVIEW BLOCKED: {exc}', file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print(f'FAIL: {error}', file=sys.stderr)
        return 1
    print(f'{label} REVIEW RECEIPT PASS (candidate and HEAD match)')
    return 0
