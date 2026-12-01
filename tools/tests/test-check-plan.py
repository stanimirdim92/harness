#!/usr/bin/env python3
"""Fixture tests for claude/skills/planning-and-task-breakdown/scripts/check-plan.py.

The clean plan must pass with no warning. Each other case breaks one link
between spec, plan index and todo packets: a dropped requirement, an invented
one, a dangling dependency, a missing packet field.
"""
import importlib.util
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / 'claude' / 'skills' / 'planning-and-task-breakdown'
          / 'scripts' / 'check-plan.py')
spec = importlib.util.spec_from_file_location('cp', SCRIPT)
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

SPEC = """Status: Approved

### Requirement: REQ-001 — Reminders are sent
Source: AB-12

### Requirement: REQ-002 — Reminders are logged
Source: AB-12

### Requirement: REQ-003 — Withdrawn: SMS
Withdrawn on review.
"""

PLAN = """# Implementation Plan: Invoice reminders

Status: Draft
Spec: docs/specs/AB-12-SPEC.md
Spec revision: git-commit:abc123:docs/specs/AB-12-SPEC.md
Not yet planned: None

## Task Index

- [ ] T001 (S, ws-main, deps: —) [REQ-001]: overdue invoices get one reminder

### CP-001 — Checkpoint: reminder contract stable

- [x] T002 (M, ws-main, deps: T001, CP-001) [REQ-002, TD-001]: each reminder is logged
- [~] ~~T003~~ superseded by T002
"""

PACKET = """## {tid}: {title}

**Status:** Pending

**Requirements:** {ids}

**Acceptance criteria:**
- [ ] it works

**Verification:**
- [ ] Tests pass: composer test

**Files/areas likely touched:**
- `app/Reminders.php`
"""

TODO = (PACKET.format(tid='T001', title='Send', ids='REQ-001')
        + PACKET.format(tid='T002', title='Log', ids='REQ-002, TD-001'))


def run(plan=PLAN, spec=SPEC, todo=TODO):
    fail, warn = cp.check(plan, spec, [('todo', todo)] if todo is not None else [])
    return [m for _, _, m in fail], [m for _, _, m in warn]


class CheckPlan(unittest.TestCase):
    def test_clean_plan_passes_without_warnings(self):
        self.assertEqual(run(), ([], []))

    def test_header_fields(self):
        fail, _ = run(PLAN.replace('Spec revision: git-commit:abc123:docs/specs/AB-12-SPEC.md\n', ''))
        self.assertIn('no `Spec revision:` line in the header', fail)

    def test_index_line_form_ids_and_dependencies(self):
        fail, _ = run(PLAN.replace('(S, ws-main, deps: —) ', ''))
        self.assertTrue(any('T001: index line must read' in m for m in fail))
        fail, _ = run(PLAN.replace('[REQ-001]: overdue', '[]: overdue'))
        self.assertIn('T001: names no REQ-### or TD-### id', fail)
        fail, _ = run(PLAN.replace('deps: T001, CP-001', 'deps: T009'))
        self.assertIn('T002 depends on T009, which the plan does not define', fail)

    def test_spec_coverage_both_ways(self):
        fail, _ = run(PLAN.replace('[REQ-002, TD-001]', '[TD-001]'))
        self.assertIn('REQ-002 has no task', fail)
        fail, _ = run(PLAN.replace('[REQ-001]', '[REQ-001, REQ-009]'))
        self.assertIn('T001 names REQ-009, which the spec does not have', fail)
        # REQ-003 is withdrawn: no task needed, as the clean case already shows.

    def test_deferred_modules_turn_a_gap_into_a_warning(self):
        plan = PLAN.replace('Not yet planned: None', 'Not yet planned: reporting').replace('[REQ-002, TD-001]', '[TD-001]')
        fail, warn = run(plan)
        self.assertEqual(fail, [])
        self.assertTrue(any('REQ-002 has no task' in m for m in warn))

    def test_packets_match_the_index(self):
        fail, _ = run(todo=PACKET.format(tid='T001', title='Send', ids='REQ-001'))
        self.assertIn('T002 has no packet in the todo file', fail)
        fail, _ = run(todo=TODO + PACKET.format(tid='T004', title='Extra', ids='REQ-001'))
        self.assertIn('T004 has a packet but no Task Index line', fail)

    def test_packet_fields(self):
        fail, _ = run(todo=TODO.replace('**Verification:**', '**Checks:**', 1))
        self.assertIn('T001: no **Verification:** line', fail)
        fail, _ = run(todo=TODO.replace('**Status:** Pending', '**Status:** Started', 1))
        self.assertIn("T001: Status is 'Started', not Pending or Done", fail)
        _, warn = run(todo=TODO.replace('**Files/areas likely touched:**', '**Files:**', 1))
        self.assertTrue(any('plan coverage cannot score it' in m for m in warn))
        _, warn = run(todo=TODO.replace('**Requirements:** REQ-001', '**Requirements:** REQ-002', 1))
        self.assertTrue(any('T001: packet names REQ-002' in m for m in warn))

    def test_a_dependency_cycle_fails(self):
        plan = PLAN.replace('(S, ws-main, deps: —)', '(S, ws-main, deps: T002)')
        fail, _ = run(plan)
        self.assertIn('dependency cycle: T001 → T002 → T001', fail)
        fail, _ = run(PLAN.replace('(S, ws-main, deps: —)', '(S, ws-main, deps: T001)'))
        self.assertIn('dependency cycle: T001 → T001', fail)

    def test_a_file_is_created_before_it_is_used(self):
        # T001 uses the file T002 creates, and does not depend on T002.
        todo = (PACKET.format(tid='T001', title='Send', ids='REQ-001')
                + PACKET.format(tid='T002', title='Log', ids='REQ-002, TD-001')
                .replace('- `app/Reminders.php`', '- `app/Reminders.php` (new)'))
        _, warn = run(todo=todo)
        self.assertEqual(warn, ['T001: uses `app/Reminders.php`, which T002 creates; T001 must depend on T002'])
        # The other way round is in order: T002 depends on T001.
        todo = (PACKET.format(tid='T001', title='Send', ids='REQ-001')
                .replace('- `app/Reminders.php`', '- `app/Reminders.php` (new)')
                + PACKET.format(tid='T002', title='Log', ids='REQ-002, TD-001'))
        self.assertEqual(run(todo=todo)[1], [])

    def test_a_checkpoint_orders_the_tasks_above_it(self):
        plan = PLAN.replace('deps: T001, CP-001', 'deps: CP-001')
        todo = (PACKET.format(tid='T001', title='Send', ids='REQ-001')
                .replace('- `app/Reminders.php`', '- `app/Reminders.php` (new)')
                + PACKET.format(tid='T002', title='Log', ids='REQ-002, TD-001'))
        self.assertEqual(run(plan, todo=todo)[1], [])

    def test_files_are_checked_on_disk_with_a_root(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            check = lambda todo: [m for _, _, m in cp.check(PLAN, SPEC, [('todo', todo)], root)[1]]
            missing = '`app/Reminders.php` does not exist; correct the path or mark it (new)'
            self.assertEqual(check(TODO), [f'T001: {missing}', f'T002: {missing}'])
            new = TODO.replace('- `app/Reminders.php`', '- `app/Reminders.php` (new)', 1)
            self.assertEqual(check(new), [])
            (root / 'app').mkdir()
            (root / 'app/Reminders.php').write_text('')
            self.assertEqual(check(TODO), [])
            self.assertEqual(check(new), ['T001: `app/Reminders.php` is marked (new) but exists'])
            # A Done task is not checked: its files may be created or deleted already.
            done = new.replace('**Status:** Pending', '**Status:** Done', 1)
            self.assertEqual(check(done), [])
            # A glob names no single file.
            self.assertEqual(check(TODO.replace('`app/Reminders.php`', '`lang/*/x.php`')), [])

    def test_shorthand_file_paths_warn(self):
        todo = TODO.replace("- `app/Reminders.php`", "- `app/Http/Controllers/Api/`, `Http/Requests/`, `Data/`", 1)
        _, warn = run(todo=todo)
        self.assertTrue(any('`Http/Requests/` is shorthand' in m for m in warn))
        self.assertTrue(any('`Data/` is shorthand' in m for m in warn))
        _, warn = run(todo=TODO.replace("- `app/Reminders.php`", "- `lang/en/*.php`, `lang/de/*.php`", 1))
        self.assertEqual(warn, [])

    def test_bugfix_plan_needs_a_root_cause_trace(self):
        bugfix = SPEC.replace('Status: Approved', 'Status: Approved\nChange kind: Bugfix')
        fail, _ = run(spec=bugfix)
        self.assertTrue(any('Root-Cause Trace' in m for m in fail))
        trace = ('### Root-Cause Trace\n- Trigger: `routes/api.php:12`\n- Path:\n  1. `app/Feed.php:30` — loads posts\n'
                 '- Fault: `app/Feed.php:41` — drops the first post\n- Other paths: none, `rg -n order` finds one caller\n'
                 '- Proof: `tests/FeedTest.php:8`\n\n')
        plan = PLAN.replace('## Task Index', trace + '## Task Index')
        self.assertEqual(run(plan=plan, spec=bugfix)[0], [])
        fail, _ = run(plan=plan.replace('`app/Feed.php:41` — drops', 'the order line drops'), spec=bugfix)
        self.assertIn('Root-Cause Trace: the Fault names no `file:line`', fail)
        self.assertEqual(run()[0], [])            # a feature spec needs no trace

    def test_a_cited_design_reaches_a_task_packet(self):
        figma = SPEC.replace('Source: AB-12\n\n### Requirement: REQ-002', 'Source: AB-12; Figma `1:2`\n\n### Requirement: REQ-002')
        message = ('REQ-001 cites a Figma design, and no task for it has a Figma `Design:` pointer; '
                   '/build would dispatch it without the Figma tools')
        self.assertEqual(run(spec=figma)[1], [message])
        # Node ids in another pointer are not a design pointer.
        loose = TODO.replace('**Verification:**', '- Shared contract/invariant: Figma `1:2`\n\n**Verification:**', 1)
        self.assertEqual(run(spec=figma, todo=loose)[1], [message])
        # `Design: None` on every task for the requirement is a recorded decision.
        none = TODO.replace('**Verification:**', '- Design: None\n\n**Verification:**', 1)
        self.assertEqual(run(spec=figma, todo=none), ([], []))
        for pointer in ('- Design: `Figma AbC123 node 1:2`', '- Design: Figma https://www.figma.com/design/AbC123/?node-id=1-2'):
            todo = TODO.replace('**Verification:**', pointer + '\n\n**Verification:**', 1)
            self.assertEqual(run(spec=figma, todo=todo), ([], []))
        # Another bullet that starts with "Design" is not the pointer, and does not hide one below it.
        tokens = TODO.replace('**Verification:**', '- Design tokens: `app.css`\n\n**Verification:**', 1)
        self.assertEqual(run(spec=figma, todo=tokens)[1], [message])
        both = TODO.replace('**Verification:**', '- Design tokens: `app.css`\n- Design: `Figma AbC123 node 1:2`\n\n**Verification:**', 1)
        self.assertEqual(run(spec=figma, todo=both), ([], []))
        # A scenario line cites the design as well as a Source line does.
        scenario = SPEC.replace('Source: AB-12\n\n### Requirement: REQ-002',
                                'Source: AB-12\n#### Scenario: label\n- THEN it matches https://www.figma.com/design/AbC123/?node-id=1-2\n\n'
                                '### Requirement: REQ-002')
        self.assertEqual(run(spec=scenario)[1], [message])
        # Without the todo file there is no packet to read.
        self.assertEqual(run(spec=figma, todo=None)[1], [])

    def test_without_spec_or_todo_only_the_plan_is_checked(self):
        fail, warn = cp.check(PLAN, None, [])
        self.assertEqual((fail, warn), ([], []))


if __name__ == '__main__':
    unittest.main(verbosity=1)
