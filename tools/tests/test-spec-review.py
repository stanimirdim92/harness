#!/usr/bin/env python3
"""Receipt shape and candidate identity tests; no model invocation."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

CHECKER = Path(__file__).resolve().parents[2] / 'claude/skills/spec-driven-development/scripts/check-spec-review.py'
module_spec = importlib.util.spec_from_file_location('spec_review', CHECKER)
checker = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(checker)


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git('init', '-q')
        self.git('commit', '--allow-empty', '-qm', 'base')
        self.spec = self.root / 'T-SPEC.md'
        self.spec.write_text('# Test\n\nStatus: Draft\n')
        self.receipt = self.root / 'T-definition-review.md'
        self.identity = checker.fingerprint(self.spec)
        self.good = f'''# Specification review receipt

Candidate: {self.identity}
Result: PASS
BLOCKER: 0
REQUIRED: 0
Not verified: None

## Independent specification review
Candidate: {self.identity}
Result: PASS
BLOCKER: 0
REQUIRED: 0
ADVISORY: 0

### Findings
None

### Coverage
Fixture source and candidate read.

### Not verified
None

## Reviewed inputs
- docs/tickets/T/T-intake.md
'''
        self.receipt.write_text(self.good)

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', *args],
                       check=True, capture_output=True)

    def test_exact_draft_passes(self):
        self.assertEqual(checker.verify(self.spec, self.receipt), [])

    def test_changed_draft_fails(self):
        self.spec.write_text(self.spec.read_text() + 'changed requirement\n')
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_changed_head_fails(self):
        self.git('commit', '--allow-empty', '-qm', 'changed base')
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_blocker_or_required_or_nonpass_fails(self):
        for old, new in [('BLOCKER: 0', 'BLOCKER: 1'), ('REQUIRED: 0', 'REQUIRED: 1'),
                         ('Result: PASS', 'Result: FAIL'), ('Result: PASS', 'Result: BLOCKED')]:
            with self.subTest(new=new):
                self.receipt.write_text(self.good.replace(old, new, 1))
                self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_duplicate_field_fails(self):
        self.receipt.write_text(self.good.replace('Result: PASS', 'Result: PASS\nResult: PASS', 1))
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_missing_report_fails(self):
        self.receipt.write_text(self.good.split('## Independent specification review')[0])
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_header_does_not_override_reviewer_failure(self):
        header, report = self.good.split('## Independent specification review', 1)
        self.receipt.write_text(header + '## Independent specification review' + report.replace('Result: PASS', 'Result: FAIL'))
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_report_not_verified_fails(self):
        self.receipt.write_text(self.good.replace('### Not verified\nNone', '### Not verified\nMissing source'))
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_not_verified_item_after_none_fails(self):
        self.receipt.write_text(self.good.replace(
            '### Not verified\nNone', '### Not verified\nNone\nFigma frames 12 and 14 were not read.'))
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_listed_blocker_with_zero_counts_fails(self):
        for severity in ('BLOCKER', 'REQUIRED', '[BLOCKER]', '**REQUIRED**'):
            with self.subTest(severity=severity):
                self.receipt.write_text(self.good.replace(
                    '### Findings\nNone', f'### Findings\n- [SR-1] {severity} REQ-001: the lock key differs per writer'))
                self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_empty_coverage_fails(self):
        self.receipt.write_text(self.good.replace('Fixture source and candidate read.\n', ''))
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_second_report_fails(self):
        second = self.good.split('\n\n', 2)[2].split('## Reviewed inputs')[0]
        second = second.replace('Result: PASS', 'Result: FAIL').replace('BLOCKER: 0', 'BLOCKER: 2')
        self.receipt.write_text(self.good + '\n' + second)
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_advisory_findings_pass(self):
        self.receipt.write_text(self.good.replace('ADVISORY: 0', 'ADVISORY: 1').replace(
            '### Findings\nNone', '### Findings\n- [SR-1] ADVISORY REQ-001: name the REQUIRED column order; no BLOCKER follows from it'))
        self.assertEqual(checker.verify(self.spec, self.receipt), [])

    def test_advisory_count_mismatch_fails(self):
        self.receipt.write_text(self.good.replace('ADVISORY: 0', 'ADVISORY: 2'))
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_findings_text_without_ids_fails(self):
        self.receipt.write_text(self.good.replace('### Findings\nNone', '### Findings\n- the export skips authorization'))
        self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_missing_reviewed_inputs_fails(self):
        for tail in ('', '\n\n## Reviewed inputs\n'):
            with self.subTest(tail=tail):
                self.receipt.write_text(self.good.split('\n\n## Reviewed inputs')[0] + tail)
                self.assertTrue(checker.verify(self.spec, self.receipt))

    def test_none_with_full_stop_passes(self):
        self.receipt.write_text(self.good.replace('### Findings\nNone', '### Findings\nNone.').replace(
            '### Not verified\nNone', '### Not verified\nNone.'))
        self.assertEqual(checker.verify(self.spec, self.receipt), [])

    def test_crlf_receipt_passes(self):
        self.receipt.write_bytes(self.good.replace('\n', '\r\n').encode())
        self.assertEqual(checker.verify(self.spec, self.receipt), [])

    def second_fail(self, accepted=True):
        """The receipt after a second-review FAIL: two blocking findings, each with a disposition."""
        reviewed = 'sha256:' + '0' * 64 + '@git:' + self.identity.split('@git:')[1]
        return f'''# Specification review receipt

Candidate: {self.identity}
Result: FAIL
BLOCKER: 1
REQUIRED: 1
Not verified: None
Reviews: 2
{'Accepted by: owner, 2026-01-05' if accepted else ''}'''.rstrip() + f'''

## Independent specification review
Candidate: {reviewed}
Result: FAIL
BLOCKER: 1
REQUIRED: 1
ADVISORY: 1

### Findings
- [SR-1] BLOCKER REQ-002: the lock key differs per writer
- [SR-2] REQUIRED REQ-004: no scenario covers the empty list
- [SR-3] ADVISORY REQ-001: name the column order

### Coverage
Fixture source and candidate read.

### Not verified
None

## Dispositions
- [SR-1] Fixed: REQ-002 now names one lock key
- [SR-2] Owner: DEC-007

## Reviewed inputs
- docs/tickets/T/T-intake.md
'''

    def cli(self):
        return subprocess.run(['python3', str(CHECKER), 'check', str(self.spec), str(self.receipt)],
                              capture_output=True, text=True)

    def test_second_fail_accepted_by_owner_passes(self):
        self.receipt.write_text(self.second_fail())
        self.assertEqual(checker.verify(self.spec, self.receipt), [])
        result = self.cli()
        self.assertEqual(result.returncode, 0)
        self.assertIn('ACCEPTED BY OWNER', result.stdout)
        self.assertNotIn('RECEIPT PASS', result.stdout)

    def test_second_fail_without_acceptance_is_pending(self):
        self.receipt.write_text(self.second_fail(accepted=False))
        self.assertTrue(checker.verify(self.spec, self.receipt))
        result = self.cli()
        self.assertEqual(result.returncode, 3)
        self.assertIn('SPEC REVIEW RECEIPT PENDING', result.stdout)

    def test_second_fail_binds_the_bytes_the_owner_saw(self):
        self.receipt.write_text(self.second_fail())
        self.spec.write_text(self.spec.read_text() + 'changed requirement\n')
        self.assertEqual(self.cli().returncode, 1)

    def test_second_fail_rejects_a_wrong_shape(self):
        for old, new in [('Reviews: 2', 'Reviews: 1'), ('Reviews: 2', 'Reviews: 3'), ('Reviews: 2\n', ''),
                         ('Result: FAIL', 'Result: PASS'), ('Result: FAIL', 'Result: BLOCKED'),
                         ('BLOCKER: 1', 'BLOCKER: 0'), ('REQUIRED: 1', 'REQUIRED: 2'),
                         ('- [SR-2] Owner: DEC-007\n', ''),
                         ('- [SR-2] Owner: DEC-007', '- [SR-2] Owner: accepted'),
                         ('- [SR-2] Owner: DEC-007', '- [SR-2] Owner: TD-007'),
                         ('- [SR-1] Fixed: REQ-002 now names one lock key', '- [SR-1] Fixed:'),
                         ('- [SR-2] Owner: DEC-007', '- [SR-2] Owner: DEC-007\n- [SR-3] Fixed: REQ-001'),
                         ('## Dispositions\n', ''),
                         ('Accepted by: owner, 2026-01-05', 'Accepted by: the session'),
                         ('### Not verified\nNone', '### Not verified\nFigma frame 12 was not read.'),
                         ('- [SR-1] BLOCKER REQ-002: the lock key differs per writer\n', '')]:
            with self.subTest(old=old, new=new):
                self.receipt.write_text(self.second_fail().replace(old, new, 1))
                errors = checker.verify(self.spec, self.receipt)
                self.assertTrue(errors)
                self.assertEqual(self.cli().returncode, 1, errors)

    def test_second_fail_reports_unverified_items(self):
        self.receipt.write_text(self.second_fail().replace('Not verified: None', 'Not verified: See report').replace(
            '### Not verified\nNone', '### Not verified\nFigma frame 12 was not read.'))
        self.assertEqual(checker.verify(self.spec, self.receipt), [])

    def changed_after_pass(self):
        """A second-review PASS, then an owner override changed the spec."""
        reviewed = 'sha256:' + '0' * 64 + '@git:' + self.identity.split('@git:')[1]
        return self.good.replace('Not verified: None', 'Not verified: None\nReviews: 2', 1).replace(
            f'review\nCandidate: {self.identity}', f'review\nCandidate: {reviewed}').replace(
            '\n## Reviewed inputs', '\n## Dispositions\n- Changed: DEC-004 now takes the owner\'s option B\n\n## Reviewed inputs')

    def test_change_after_a_second_pass_goes_to_the_owner(self):
        self.receipt.write_text(self.changed_after_pass())
        self.assertEqual(self.cli().returncode, 3)
        self.receipt.write_text(self.changed_after_pass().replace('Reviews: 2', 'Reviews: 2\nAccepted by: owner, 2026-01-05'))
        self.assertEqual(self.cli().returncode, 0)

    def test_change_after_a_second_pass_names_the_change(self):
        for old, new in [("- Changed: DEC-004 now takes the owner's option B\n", ''),
                         ('### Not verified\nNone', '### Not verified\nFigma frame 12 was not read.')]:
            with self.subTest(old=old):
                self.receipt.write_text(self.changed_after_pass().replace(old, new, 1))
                self.assertEqual(self.cli().returncode, 1)

    def test_pass_receipt_carries_the_review_number(self):
        for line, code in (('Reviews: 1', 0), ('Reviews: 2', 0), ('Reviews: 0', 1), ('Reviews: 3', 1),
                           ('Accepted by: owner, 2026-01-05', 1),
                           ('Reviews: 1\nAccepted by: owner, 2026-01-05', 1)):
            with self.subTest(line=line):
                self.receipt.write_text(self.good.replace('Not verified: None', 'Not verified: None\n' + line, 1))
                self.assertEqual(self.cli().returncode, code)

    def test_first_fail_is_never_owner_closed(self):
        self.receipt.write_text(self.second_fail().replace('Reviews: 2', 'Reviews: 1'))
        self.assertEqual(self.cli().returncode, 1)

    def test_missing_receipt_is_cli_blocked(self):
        self.receipt.unlink()
        result = subprocess.run(['python3', str(CHECKER), 'check', str(self.spec), str(self.receipt)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('SPEC REVIEW BLOCKED', result.stderr)


if __name__ == '__main__':
    unittest.main()
