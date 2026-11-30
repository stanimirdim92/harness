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

    def test_missing_receipt_is_cli_blocked(self):
        self.receipt.unlink()
        result = subprocess.run(['python3', str(CHECKER), 'check', str(self.spec), str(self.receipt)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('SPEC REVIEW BLOCKED', result.stderr)


if __name__ == '__main__':
    unittest.main()
