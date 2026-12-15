"""Check a review receipt against the exact preapproval candidate and HEAD.

Shared by check-spec-review.py and check-plan-review.py. The receipt holds a
header, one reviewer report that is a complete PASS (advisory findings only,
coverage, nothing unverified) and the reviewed inputs. This mechanical check
cannot authenticate a model invocation, evaluate findings, or establish
freshness of the other inputs. The command owns those checks.

A gate that caps its reviews at two numbers them in the header (`Reviews: 1`
or `Reviews: 2`). It also takes a candidate changed after the second review: `## Dispositions` gives one line per BLOCKER and REQUIRED finding and
one per other change. That receipt is PENDING until the header also carries
`Accepted by: owner, <date>`.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys

INPUTS = '## Reviewed inputs'
NONE = re.compile(r'None\.?')
DISPOSITIONS = '## Dispositions'
PENDING = 'owner decision needed: the candidate changed after the second review and the owner has not accepted the dispositions'


def fingerprint(*files: Path) -> str:
    """One file: the hash of its bytes. Several: the hash of their hashes, in order."""
    head = subprocess.run(['git', '-C', str(files[0].resolve().parent), 'rev-parse',
                           '--verify', 'HEAD'], check=True, capture_output=True).stdout.strip()
    digests = [hashlib.sha256(f.read_bytes()).hexdigest() for f in files]
    digest = digests[0] if len(digests) == 1 else hashlib.sha256('\n'.join(digests).encode()).hexdigest()
    return 'sha256:' + digest + '@git:' + head.decode('ascii')


def bound_candidate(files, recorded, inputs: str, rebind: bool) -> str:
    """The fingerprint the receipt must name.

    With rebind, that is the recorded one when the candidate bytes match and
    the commits since its HEAD change no path listed under the reviewed inputs.
    """
    actual = fingerprint(*files)
    digest, sep, old = (recorded or '').partition('@git:')
    paths = re.findall(r'(?<![\w./-])(?:[\w.-]+/)*[\w-]+\.[A-Za-z0-9]+', inputs)
    if not rebind or recorded == actual or not sep or not paths or digest != actual.partition('@git:')[0]:
        return actual
    repo = str(files[0].resolve().parent)

    def git(*args):
        return subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True)

    changed = git('diff', '--name-only', old, 'HEAD')
    if git('merge-base', '--is-ancestor', old, 'HEAD').returncode or changed.returncode:
        return actual
    touched = any(a == b or a.endswith('/' + b) or b.endswith('/' + a)
                  for a in changed.stdout.split() for b in paths)
    return actual if touched else recorded


def verify_owner_close(files, fields, body, report_heading: str, prefix: str, decision: str,
                       candidate: str) -> list[str]:
    """A candidate changed after its second review. Returns [PENDING] when only the owner's acceptance is missing."""
    expected = {'Candidate': candidate, 'Reviews': '2'}
    errors = [f'{key}: expected {value}, got {fields.get(key)!r}'
              for key, value in expected.items() if fields.get(key) != value]
    if set(fields) - {'Accepted by'} != set(expected) | {'Result', 'BLOCKER', 'REQUIRED', 'Not verified'}:
        errors.append('receipt header has missing or unexpected fields')
    accepted = fields.get('Accepted by')
    if accepted is not None and not re.fullmatch(r'owner, \d{4}-\d{2}-\d{2}', accepted):
        errors.append('Accepted by: expected `owner, <YYYY-MM-DD>`')
    rest, found, inputs = body.partition('\n' + INPUTS + '\n')
    if not found or not inputs.strip() or INPUTS in inputs:
        errors.append('missing reviewed inputs after the dispositions')
    report, found, dispositions = rest.partition('\n' + DISPOSITIONS + '\n')
    if not found or DISPOSITIONS in dispositions:
        errors.append('missing dispositions after the reviewer report')
    if not report.startswith(report_heading + '\n') or len(re.findall(rf'^{report_heading}$', body, re.M)) != 1:
        errors.append('receipt must hold exactly one actual independent reviewer report')
    sections = re.fullmatch(r'(.*?)^### Findings\n(.*?)^### Coverage\n(.*?)^### Not verified\n(.*)',
                            report, re.M | re.S)
    if not sections:
        return errors + ['missing findings, coverage or not-verified section in reviewer report']
    report_header, findings, coverage, not_verified = (part.strip() for part in sections.groups())
    listed = re.findall(rf'^\s*[-*]\s*\**\[{prefix}-(\d+)\]\W*(\w+)', findings, re.M)
    blocking = [number for number, severity in listed if severity in ('BLOCKER', 'REQUIRED')]
    for key in ('Result', 'BLOCKER', 'REQUIRED'):
        value = (('FAIL' if blocking else 'PASS') if key == 'Result'
                 else str(sum(severity == key for _, severity in listed)))
        if fields.get(key) != value or [line for line in report_header.splitlines()
                                        if line.startswith(key + ':')] != [key + ': ' + value]:
            errors.append(f'receipt header, reviewer report and listed findings disagree on {key}')
    if not blocking and not NONE.fullmatch(not_verified):
        errors.append('a PASS report with an unverified item is not a completed review')
    if not re.search(r'^Candidate: \S', report_header, re.M):
        errors.append('reviewer report names no candidate')
    if not coverage:
        errors.append('reviewer report has no coverage')
    if (fields.get('Not verified') == 'None') != bool(NONE.fullmatch(not_verified)):
        errors.append('Not verified: the header says None only when the report does')
    disposed = re.findall(rf'^- \[{prefix}-(\d+)\] (?:Fixed: \S|Owner: {decision}-\d)', dispositions, re.M)
    if sorted(disposed) != sorted(blocking):
        errors.append(f'dispositions must give one `Fixed:` or `Owner: {decision}-n` line for each BLOCKER and REQUIRED finding')
    if not blocking and not re.search(r'^- Changed: \S', dispositions, re.M):
        errors.append('dispositions after a PASS must give a `Changed:` line for each change')
    return errors or ([] if accepted else [PENDING])


def verify(files, receipt: Path, title: str, report_heading: str, prefix: str,
           decision: str, rebind: bool = False) -> list[str]:
    """`decision` is the id prefix of the owner decisions a disposition may name.

    `rebind` accepts a receipt whose HEAD only unrelated commits moved (`bound_candidate`).
    """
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
    candidate = bound_candidate(files, fields.get('Candidate'), blocks[2].partition('\n' + INPUTS + '\n')[2], rebind)
    if 'Reviews' in fields:
        if fields['Reviews'] == '2' and re.search(rf'^{DISPOSITIONS}$', blocks[2], re.M):
            return verify_owner_close(files, fields, blocks[2], report_heading, prefix, decision, candidate)
        if fields.pop('Reviews') not in ('1', '2'):
            return ['Reviews: expected 1 or 2']
    expected = {'Candidate': candidate, 'Result': 'PASS', 'BLOCKER': '0',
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
    if errors == [PENDING]:
        print(f'{label} REVIEW RECEIPT PENDING: {PENDING}')
        return 3
    if errors:
        for error in errors:
            print(f'FAIL: {error}', file=sys.stderr)
        return 1
    header = re.split(r'\n[ \t]*\n', args.receipt.read_text(encoding='utf-8').strip(), maxsplit=2)[1]
    accepted = re.search(r'^Accepted by: ', header, re.M)
    moved = re.search(r'^Candidate: (.*)$', header, re.M).group(1) != fingerprint(*files)
    match = 'candidate matches; HEAD moved, reviewed inputs unchanged' if moved else 'candidate and HEAD match'
    print(f"{label} REVIEW RECEIPT {'ACCEPTED BY OWNER' if accepted else 'PASS'} ({match})")
    return 0
