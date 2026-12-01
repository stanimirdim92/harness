#!/usr/bin/env python3
"""Plan receipt shape and candidate identity tests; no model invocation.

The receipt grammar is shared with the spec receipt and tested in
test-spec-review.py. These cases cover what differs: the plan headings, the
PLAN finding ids and a candidate of two files.
"""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

CHECKER = Path(__file__).resolve().parents[2] / 'claude/skills/planning-and-task-breakdown/scripts/check-plan-review.py'
module_spec = importlib.util.spec_from_file_location('plan_review', CHECKER)
checker = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(checker)


class PlanReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git('init', '-q')
        self.git('commit', '--allow-empty', '-qm', 'base')
        self.plan = self.root / 'T-plan.md'
        self.plan.write_text('# Plan\n\nStatus: Draft\n')
        self.todo = self.root / 'T-todo.md'
        self.todo.write_text('## T001: First task\n')
        self.receipt = self.root / 'T-plan-review.md'
        self.identity = checker.fingerprint(self.plan, self.todo)
        self.good = f'''# Plan review receipt

Candidate: {self.identity}
Result: PASS
BLOCKER: 0
REQUIRED: 0
Not verified: None

## Independent plan review
Candidate: {self.identity}
Result: PASS
BLOCKER: 0
REQUIRED: 0
ADVISORY: 0

### Findings
None

### Coverage
Fixture plan, todo and spec read.

### Not verified
None

## Reviewed inputs
- docs/tickets/T/T-SPEC.md
'''
        self.receipt.write_text(self.good)

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', *args],
                       check=True, capture_output=True)

    def verify(self):
        return checker.verify([self.plan, self.todo], self.receipt)

    def test_exact_candidate_passes(self):
        self.assertEqual(self.verify(), [])

    def test_owner_cannot_close_a_plan_review(self):
        """The two-review cap and the owner's acceptance belong to the spec gate only."""
        failed = self.good.replace('Result: PASS', 'Result: FAIL').replace('REQUIRED: 0', 'REQUIRED: 1').replace(
            'Not verified: None\n', 'Not verified: None\nReviews: 2\nAccepted by: owner, 2026-01-05\n', 1).replace(
            '### Findings\nNone', '### Findings\n- [PLAN-1] REQUIRED T001: no verification command').replace(
            '\n## Reviewed inputs', '\n## Dispositions\n- [PLAN-1] Fixed: T001 names the command\n\n## Reviewed inputs')
        self.receipt.write_text(failed)
        self.assertTrue(self.verify())

    def test_changed_plan_fails(self):
        self.plan.write_text(self.plan.read_text() + '- [ ] T002 added\n')
        self.assertTrue(self.verify())

    def test_changed_todo_fails(self):
        self.todo.write_text('## T001: Changed task\n')
        self.assertTrue(self.verify())

    def test_changed_head_fails(self):
        self.git('commit', '--allow-empty', '-qm', 'changed base')
        self.assertTrue(self.verify())

    def test_plan_without_todo_has_its_own_identity(self):
        alone = checker.fingerprint(self.plan)
        self.assertNotEqual(alone, self.identity)
        self.receipt.write_text(self.good.replace(self.identity, alone))
        self.assertEqual(checker.verify([self.plan], self.receipt), [])
        self.assertTrue(self.verify())

    def test_swapped_files_fail(self):
        self.assertTrue(checker.verify([self.todo, self.plan], self.receipt))

    def test_spec_receipt_heading_fails(self):
        self.receipt.write_text(self.good.replace('# Plan review receipt', '# Specification review receipt'))
        self.assertTrue(self.verify())

    def test_nonpass_fails(self):
        for old, new in [('BLOCKER: 0', 'BLOCKER: 1'), ('Result: PASS', 'Result: FAIL'),
                         ('### Not verified\nNone', '### Not verified\nRecon report missing')]:
            with self.subTest(new=new):
                self.receipt.write_text(self.good.replace(old, new))
                self.assertTrue(self.verify())

    def test_listed_blocker_with_zero_counts_fails(self):
        self.receipt.write_text(self.good.replace(
            '### Findings\nNone', '### Findings\n- [PLAN-1] BLOCKER T002: the tests fail until T003'))
        self.assertTrue(self.verify())

    def test_advisory_findings_pass(self):
        self.receipt.write_text(self.good.replace('ADVISORY: 0', 'ADVISORY: 1').replace(
            '### Findings\nNone', '### Findings\n- [PLAN-1] ADVISORY T001: name the fixture file'))
        self.assertEqual(self.verify(), [])

    def test_spec_finding_ids_are_not_plan_findings(self):
        self.receipt.write_text(self.good.replace('ADVISORY: 0', 'ADVISORY: 1').replace(
            '### Findings\nNone', '### Findings\n- [SR-1] ADVISORY T001: name the fixture file'))
        self.assertTrue(self.verify())


if __name__ == '__main__':
    unittest.main()
