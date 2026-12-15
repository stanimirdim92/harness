#!/usr/bin/env python3
"""Fixture tests for claude/skills/spec-driven-development/scripts/check-ledger.py.

The clean ticket must pass with no warning. Each other case reproduces one way
LD-365's records drifted after planning: decisions added to the spec with no
replan, a deferred gap with no tracked home, a todo that never caught up, and
a decision that broke an older Never rule without saying so.
"""
import importlib.util
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / 'claude' / 'skills' / 'spec-driven-development'
          / 'scripts' / 'check-ledger.py')
spec = importlib.util.spec_from_file_location('cl', SCRIPT)
cl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cl)

SPEC = """Status: Approved

### Requirement: REQ-001 — Months are stored
Source: AB-12

## Material Decisions

### DEC-001 — Keep the old table
- Decision: this ticket does not change `old_snapshots` or its writer.

## Boundaries
- Never: delete `legacy_total` or other old metric columns.
"""

PLAN = """# Implementation Plan: Months

Status: Approved
Spec: docs/specs/AB-12-SPEC.md
Spec revision: git-commit:abc123:docs/specs/AB-12-SPEC.md

## Task Index

- [x] T001 (S, ws-main, deps: —) [REQ-001]: months are stored
- [~] ~~T002~~ superseded by T001
"""

TODO = """## T001: Months are stored

**Status:** Done

**Acceptance criteria:**
- [x] a month row exists

## T002: Old store

**Status:** Pending

**Acceptance criteria:**
- [ ] rows are insert-only
"""

OPEN = """# Open items: AB-12

| Id | Item | Kind | Owner | Disposition |
|---|---|---|---|---|
| OPEN-001 | Timezone column | deferred gap | owner | Accepted — months are UTC |
"""


def run(spec=SPEC, pinned=SPEC, plan=PLAN, todo=TODO, open_items=OPEN, commits=(), ship=False):
    return cl.check(spec, pinned, plan, todo, open_items, list(commits), ship)


def messages(items):
    return ' | '.join(m for _, _, m in items)


class CheckLedger(unittest.TestCase):
    def test_owner_amendment_before_repin(self):
        spec = SPEC.replace('Months are stored', 'Months use UTC') + (
            '\n### DEC-002 — UTC\n- Decided by: owner, 2026-12-13\n- Amends: REQ-001\n')
        check = lambda text: cl.amendment_errors(text, SPEC, PLAN, 'DEC-002')
        self.assertEqual(check(spec), [])
        draft_plan = PLAN.replace('Status: Approved', 'Status: Draft')
        self.assertEqual(cl.amendment_errors(spec, SPEC, draft_plan, 'DEC-002'), [])
        draft_spec = SPEC.replace('Status: Approved', 'Status: Draft')
        self.assertTrue(cl.amendment_errors(spec, draft_spec, PLAN, 'DEC-002'))
        for bad in (spec.replace('owner,', 'default,'), spec.replace('UTC', 'stored').replace('use', 'are'),
                    spec.replace('Amends: REQ-001', 'Amends: REQ-002'),
                    spec + '\n### Requirement: REQ-002 — extra\n'):
            self.assertTrue(check(bad), bad)

    def test_strikethrough_in_prose_does_not_supersede_a_task(self):
        self.assertTrue(run(ship=True, plan=PLAN + '\nSee ~~T001~~.\n',
                            todo=TODO.replace('Done', 'Pending'))[0])

    def test_duplicate_approval_headers_block_ship(self):
        for field in ('spec', 'plan'):
            for status in ('Approved', 'Needs replan'):
                doc = SPEC if field == 'spec' else PLAN
                doc = doc.replace('Status: Approved', f'Status: Approved\n**Status:** {status}')
                args = {'spec': doc, 'pinned': doc} if field == 'spec' else {'plan': doc}
                self.assertIn('Status', messages(run(ship=True, **args)[0]))

    def test_duplicate_packet_and_index_ids_block_ship(self):
        for args in (dict(todo=TODO + '\n## T001: other\n**Status:** Done\n'),
                     dict(plan=PLAN + '\n- [x] T001 (S) [REQ-001]: duplicate\n')):
            self.assertIn('duplicate T001', messages(run(ship=True, **args)[0]))

    def test_no_active_tasks_blocks_ship(self):
        plan = PLAN.replace('- [x] T001', '- [~] ~~T001~~ superseded by T002')
        self.assertIn('active task', messages(run(plan=plan, todo=None, ship=True)[0]))

    def test_replacement_chain_must_end_at_an_active_task(self):
        plan = PLAN.replace('superseded by T001', 'superseded by T003')
        for target in ('T002', 'T099'):
            broken = plan + f'- [~] ~~T003~~ superseded by {target}\n'
            self.assertIn('T003', messages(run(plan=broken, ship=True)[0]))
        valid = plan + '- [~] ~~T003~~ superseded by T001\n'
        self.assertEqual(run(plan=valid, ship=True)[0], [])

    def test_clean_ticket_passes(self):
        fail, warn = run(ship=True)
        self.assertEqual(fail, [], messages(fail))
        self.assertEqual(warn, [], messages(warn))

    def test_ship_requires_approval_and_exact_pin(self):
        for changes in (dict(spec=SPEC.replace('are stored', 'are discarded')),
                        dict(spec=SPEC.replace('Approved', 'Needs reapproval')),
                        dict(plan=PLAN.replace('Approved', 'Needs replan')),
                        dict(plan=None), dict(todo=None), dict(todo='')):
            with self.subTest(changes=changes):
                self.assertTrue(run(ship=True, **changes)[0])
        updated = SPEC + 'Editorial correction'
        self.assertFalse(run(ship=True, spec=updated, pinned=updated)[0])

    def test_ship_requires_unambiguous_done(self):
        for state in ('Blocked', 'Done later', 'Done\n**Status:** Pending'):
            self.assertTrue(run(ship=True, todo=TODO.replace('Done', state))[0])

    def test_external_evidence_must_match_index_and_cannot_override_local_work(self):
        for todo, ids, ok in ((None, ['T001'], True), (None, ['T003'], False),
                              (TODO.replace('Done', 'Pending'), ['T001'], False)):
            failures, _ = cl.check(SPEC, SPEC, PLAN, todo, OPEN, [], True, ids)
            self.assertEqual(not failures, ok, failures)

    def test_new_decision_after_pin_fails(self):
        fail, _ = run(spec=SPEC + '\n### DEC-002 — One row per crawl\n- Decision: x\n')
        self.assertIn('DEC-002', messages(fail))

    def test_new_decision_is_fine_once_plan_needs_replan(self):
        fail, _ = run(spec=SPEC + '\n### DEC-002 — One row per crawl\n', plan=PLAN.replace('Status: Approved', 'Status: Needs replan'))
        self.assertEqual(fail, [], messages(fail))

    def test_unresolvable_pin_fails(self):
        fail, _ = run(pinned=None)
        self.assertIn('pin', messages(fail))

    def test_deferred_note_without_open_id_fails(self):
        fail, _ = run(plan=PLAN + '\nKnown gap, deferred: no timezone column, for /review to weigh.\n')
        self.assertIn('OPEN-###', messages(fail))

    def test_deferred_note_with_open_id_passes(self):
        fail, _ = run(plan=PLAN + '\nKnown gap, deferred as OPEN-001.\n')
        self.assertEqual(fail, [], messages(fail))

    def test_deferral_word_inside_backticks_passes(self):
        fail, _ = run(todo=TODO + '\n- [x] the test helper `deferred()` resolves the expand request\n')
        self.assertEqual(fail, [], messages(fail))

    def test_prose_deferral_without_open_id_still_fails(self):
        fail, _ = run(todo=TODO + '\n- [ ] the timezone column is deferred to later\n')
        self.assertIn('OPEN-###', messages(fail))

    def test_prose_deferral_beside_a_backticked_name_still_fails(self):
        fail, _ = run(todo=TODO + '\n- [ ] `deferred()` stays; the retry is deferred to later\n')
        self.assertIn('OPEN-###', messages(fail))

    def test_reference_to_missing_open_item_fails(self):
        fail, _ = run(plan=PLAN + '\nDeferred as OPEN-009.\n')
        self.assertIn('OPEN-009', messages(fail))

    def test_open_item_without_owner_or_disposition_fails(self):
        fail, _ = run(open_items=OPEN + '| OPEN-002 | Replay overwrites | question |  | — |\n')
        self.assertIn('OPEN-002', messages(fail))

    def test_open_item_blocks_ship_only(self):
        rows = OPEN + '| OPEN-002 | Failing test at line 566 | failing test | owner | Open |\n'
        self.assertEqual(run(open_items=rows)[0], [])
        self.assertIn('OPEN-002', messages(run(open_items=rows, ship=True)[0]))

    def test_packet_without_status_fails(self):
        fail, _ = run(todo=TODO.replace('**Status:** Done\n', '', 1))
        self.assertIn('T001', messages(fail))

    def test_pending_task_blocks_ship_unless_superseded(self):
        todo = TODO.replace('**Status:** Done', '**Status:** Pending', 1)
        self.assertEqual(run(todo=todo)[0], [])
        fail = messages(run(todo=todo, ship=True)[0])
        self.assertIn('T001', fail)
        self.assertNotIn('T002', fail)

    def test_decision_touching_never_rule_warns_without_amends(self):
        dec = '\n### DEC-002 — Drop old columns\n- Decision: drop `legacy_total` from `old_snapshots`.\n'
        _, warn = run(spec=SPEC + dec, pinned=SPEC + dec)
        self.assertIn('DEC-002', messages(warn))
        _, warn = run(spec=SPEC + dec + '- Amends: DEC-001, Boundaries Never, by owner decision.\n',
                      pinned=SPEC + dec)
        self.assertEqual(warn, [], messages(warn))

    def test_decision_breaking_earlier_untouched_decision_warns(self):
        spec = SPEC + ('\n### DEC-002 — Calendar months win; the old cycle is untouched\n'
                       '- Context: `old_writer` copies rows into `cycle_table`.\n'
                       '\n### DEC-003 — Drop columns\n- Decision: `old_writer` stops writing them.\n')
        _, warn = run(spec=spec, pinned=spec)
        self.assertIn('DEC-003', messages(warn))
        self.assertNotIn('DEC-002 names', messages(warn))

    def test_rule_from_a_later_decision_does_not_warn(self):
        spec = SPEC + ('\n### DEC-002 — Months table\n- Decision: write `months_table`.\n'
                       '\n### DEC-003 — Months table is never rebuilt\n- Decision: `months_table` is never rebuilt.\n')
        _, warn = run(spec=spec, pinned=spec)
        self.assertEqual(warn, [], messages(warn))

    def test_spec_prose_about_deferral_is_not_scanned(self):
        fail, _ = run(spec=SPEC + '\nA wide read cache is deferred, not rejected.\n')
        self.assertEqual(fail, [], messages(fail))

    def test_unrecorded_unplanned_commit_warns(self):
        commits = [('a1b2c3d4e5', 'Drop old columns', ''), ('f6e5d4c3b2', 'Store months', 'T001')]
        _, warn = run(commits=commits)
        self.assertIn('a1b2c3d', messages(warn))
        self.assertNotIn('f6e5d4c', messages(warn))
        _, warn = run(commits=commits, open_items=OPEN + '| OPEN-002 | a1b2c3d drop old columns | unplanned commit | owner | Done — DEC-002 |\n')
        self.assertEqual(warn, [], messages(warn))

    def test_ship_cli_checks_committed_records_and_repin(self):
        import subprocess
        import sys
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                return subprocess.check_output(['git', '-c', 'user.name=t', '-c', 'user.email=t@t',
                                                *args], cwd=tmp, text=True).strip()

            def check_exit(expected, *args):
                result = subprocess.run([sys.executable, SCRIPT, 'AB-12', '--base', 'HEAD', *args],
                                        cwd=tmp, text=True, capture_output=True)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

            git('init', '-q', '-b', 'main')
            root = Path(tmp) / 'docs/tickets/AB-12'
            root.mkdir(parents=True)
            spec = root / 'AB-12-SPEC.md'
            plan = root / 'AB-12-plan.md'
            spec.write_text(SPEC)
            git('add', '.')
            git('commit', '-qm', 'spec')
            template = PLAN.replace('docs/specs/', 'docs/tickets/AB-12/')
            plan.write_text(template.replace('abc123', git('rev-parse', 'HEAD')))
            (root / 'AB-12-todo.md').write_text(TODO)
            (root / 'AB-12-open.md').write_text(OPEN)
            git('add', '.')
            git('commit', '-qm', 'plan')
            check_exit(0, '--ship')
            git('rm', '-q', 'docs/tickets/AB-12/AB-12-open.md')
            check_exit(1, '--ship')
            git('restore', '--staged', '--worktree', 'docs/tickets/AB-12/AB-12-open.md')
            spec.write_text(SPEC.replace('Months are stored', 'Months use UTC') + (
                '\n### DEC-002 — UTC\n- Decided by: owner, 2026-12-13\n- Amends: REQ-001\n'))
            check_exit(0, '--amendment', 'DEC-002')
            git('commit', '-qam', 'amend')
            check_exit(1, '--ship')
            plan.write_text(template.replace('abc123', git('rev-parse', 'HEAD')))
            check_exit(1, '--ship')
            git('commit', '-qam', 'repin')
            check_exit(0, '--ship')

    def test_docs_and_review_file_commits_are_not_listed(self):
        import os, subprocess, tempfile
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                g = lambda *a: subprocess.run(['git', '-c', 'user.email=t@t', '-c', 'user.name=t', *a],
                                              check=True, capture_output=True)
                g('init', '-q', '-b', 'main'); g('commit', '-q', '--allow-empty', '-m', 'base')
                for path, msg in (('docs/reviews/LD-9.sarif', 'review: LD-9 round 1 findings'),
                                  ('docs/reviews/LD-9-0a1b2c3d.sarif', 'review: LD-9 older round file'),
                                  ('docs/tasks/LD-9-open.md', 'docs(LD-9): owner rulings'),
                                  ('app.py', 'fix(LD-9): guard the export')):
                    Path(path).parent.mkdir(parents=True, exist_ok=True)
                    Path(path).write_text('x\n')
                    g('add', '-A'); g('commit', '-q', '-m', msg)
                subjects = [c[1] for c in cl.branch_commits('LD-9', 'main~4')]
            finally:
                os.chdir(cwd)
        self.assertEqual(subjects, ['fix(LD-9): guard the export'])

    def test_missing_open_file_is_empty_register(self):
        fail, _ = run(open_items=None)
        self.assertEqual(fail, [], messages(fail))
        fail, _ = run(open_items=None, plan=PLAN + '\nfollow-up: retry the failed jobs\n')
        self.assertIn('OPEN-###', messages(fail))


if __name__ == '__main__':
    unittest.main()
