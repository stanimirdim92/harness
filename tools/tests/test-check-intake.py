#!/usr/bin/env python3
"""Intake shape, derived handoff and scope identity tests; no model invocation."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CHECKER = Path(__file__).resolve().parents[2] / 'claude/skills/intake/scripts/check-intake.py'
module_spec = importlib.util.spec_from_file_location('check_intake', CHECKER)
checker = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(checker)

PENDING = '''# Intake: WF-1 — Export users

Intake format: 2
Fetched: 2026-12-01
Coverage: Complete
Grilling: Pending
Handoff: Pending owner

## Issue
Status: Ready for Development

## Sources
Tickets: 2 unique discovered; enumeration complete — 2 fully read, 0 partially read, 0 unread.
- WF-1 — ticket: main — read — updated 2026-11-30T10:00Z — description, AC1-AC3, 2 comment pages
- WF-2 — ticket: child of WF-1; blocks WF-1 — read — no revision — description, 0 comments
- Figma AbC123 node 1:2 — required reference — read — version 77 — export dialog, 3 states

## Requirements and acceptance criteria
- The admin page gets an "Export users" action. (Source: WF-1 description)
- AC1: the file is named users.csv. (Source: WF-1 AC1)
- AC3 (failure): the import fails when the table is unreadable. (Source: WF-1 AC3) Amended by OD-1.

## Constraints and preserved behavior
- Other users still cannot export. (Source: WF-2 description; Figma AbC123 node 1:2)

## Terms and domain rules
- Archived user: a user with a deletion date; the export includes them. (Source: OD-2)

## Relevant context
- No instruction attempts found.

## Confirmed decisions
- OD-1 (owner, 2026-12-01): the import reads a cached copy and fails only when cache and table are both down. Amends: WF-1 AC3.
- OD-2 (owner, 2026-12-01): archived users are exported.

## Open decisions
- None.

## Questions for /spec
- Fact: which module owns the existing exports?
- Decision: which website the page shows for an advertiser with two; waits for the current resolver.

## Blockers
- None.

## Confirmation
Pending.

## Next action
Ask the owner to confirm the scope above.
'''


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'WF-1-intake.md'

    def write(self, text):
        self.path.write_text(text, encoding='utf-8')
        return self.path

    def confirmed(self, text=PENDING):
        """The text with a confirmation bound to its scope, stated as ready."""
        identity = checker.identity(checker.parse(text))
        block = ('Confirmed by: human (this session)\nConfirmed at: 2026-12-01\n'
                 f'Scope identity: {identity}\nConfirmation source: conversation, 2026-12-01\n')
        return (text.replace('Grilling: Pending', 'Grilling: Confirmed')
                .replace('Handoff: Pending owner', 'Handoff: Ready for spec')
                .replace('## Confirmation\nPending.\n', '## Confirmation\n' + block))

    def result(self, text):
        return checker.check(self.write(text))

    def assertMalformed(self, text, fragment):
        code, lines = self.result(text)
        self.assertEqual(code, 2, lines)
        self.assertTrue(any(fragment in line for line in lines), lines)

    # --- the three ordinary results -------------------------------------
    def test_confirmed_complete_intake_is_ready(self):
        self.assertEqual(self.result(self.confirmed())[0], 0)

    def test_unconfirmed_scope_is_pending_owner_and_not_ready(self):
        code, lines = self.result(PENDING)
        self.assertEqual(code, 1)
        self.assertIn('Pending owner', lines[0])

    def test_an_open_decision_keeps_grilling_pending(self):
        text = PENDING.replace('## Open decisions\n- None.', '## Open decisions\n- Who may run the export?')
        code, lines = self.result(text)
        self.assertEqual(code, 1)
        self.assertTrue(any('open decision' in line for line in lines), lines)

    def test_an_unread_ticket_blocks(self):
        text = (PENDING.replace('2 fully read, 0 partially read, 0 unread', '1 fully read, 0 partially read, 1 unread')
                .replace('WF-1 — read — no revision — description, 0 comments', 'WF-1 — unread — no revision — HTTP 403')
                .replace('(Source: WF-2 description;', '(Source: WF-1 description;')
                .replace('Coverage: Complete', 'Coverage: Incomplete').replace('Handoff: Pending owner', 'Handoff: Blocked')
                .replace('## Blockers\n- None.', '## Blockers\n- WF-2 could not be read (HTTP 403).'))
        code, lines = self.result(text)
        self.assertEqual(code, 1, lines)
        self.assertIn('Blocked', lines[0])
        self.assertTrue(any('WF-2' in line for line in lines), lines)

    def test_a_missing_comment_page_blocks(self):
        text = (PENDING.replace('2 fully read, 0 partially read, 0 unread', '1 fully read, 1 partially read, 0 unread')
                .replace('WF-1 — ticket: main — read', 'WF-1 — ticket: main — partially read')
                .replace('Coverage: Complete', 'Coverage: Incomplete').replace('Handoff: Pending owner', 'Handoff: Blocked')
                .replace('## Blockers\n- None.', '## Blockers\n- WF-1 comment page 2 was not returned.'))
        self.assertEqual(self.result(text)[0], 1)

    def test_unverified_enumeration_blocks_even_when_every_known_ticket_is_read(self):
        text = (PENDING.replace('enumeration complete', 'enumeration unverified')
                .replace('Coverage: Complete', 'Coverage: Unverified').replace('Handoff: Pending owner', 'Handoff: Blocked')
                .replace('## Blockers\n- None.', '## Blockers\n- The child list of WF-2 could not be queried.'))
        code, lines = self.result(text)
        self.assertEqual(code, 1, lines)
        self.assertIn('Blocked', lines[0])

    def test_a_listed_blocker_blocks_even_with_complete_coverage(self):
        text = PENDING.replace('## Blockers\n- None.', '## Blockers\n- The target name is not agreed.')
        self.assertMalformed(text, 'Handoff')
        code, lines = self.result(text.replace('Handoff: Pending owner', 'Handoff: Blocked'))
        self.assertEqual(code, 1, lines)
        self.assertIn('Blocked', lines[0])

    # --- required and context references ----------------------------------
    def required_figma(self, state, evidence='the tool returned 403', cited=None):
        """The Figma row in another state. A statement cites the node only while part of it was read."""
        text = PENDING.replace('required reference — read — version 77 — export dialog, 3 states',
                               f'required reference — {state} — no revision — {evidence}')
        if state != 'partially read':
            text = text.replace('; Figma AbC123 node 1:2)', f'; {cited})' if cited else ')')
        return text

    def test_an_unavailable_required_reference_blocks(self):
        text = (self.required_figma('unavailable').replace('Coverage: Complete', 'Coverage: Incomplete')
                .replace('Handoff: Pending owner', 'Handoff: Blocked')
                .replace('## Blockers\n- None.', '## Blockers\n- Figma AbC123 node 1:2: get_metadata returned 403.'))
        self.assertEqual(self.result(text)[0], 1)

    def test_an_unavailable_required_reference_cannot_be_claimed_complete(self):
        self.assertMalformed(self.required_figma('unavailable'), 'Coverage')

    def test_a_partially_read_required_reference_blocks(self):
        self.assertMalformed(self.required_figma('partially read'), 'Coverage')

    CONTEXT = ('required reference — read — version 77 — export dialog, 3 states',
               'context reference — partially read — no revision — the request message; thread not paged')

    def test_a_partially_read_context_reference_does_not_block(self):
        text = PENDING.replace(*self.CONTEXT).replace('; Figma AbC123 node 1:2)', ')')
        self.assertEqual(self.result(self.confirmed(text))[0], 0)

    def test_a_statement_cannot_cite_a_context_reference(self):
        self.assertMalformed(self.confirmed(PENDING.replace(*self.CONTEXT)), 'context reference')

    def test_a_statement_cannot_cite_a_source_that_was_not_read(self):
        unavailable = self.required_figma('unavailable').replace('WF-2 description)', 'WF-2 description; Figma AbC123 node 1:2)')
        self.assertMalformed(unavailable, 'cite what was read')
        substituted = self.substituted().replace('; Pasted screenshots 2026-12-01)', '; Figma AbC123 node 1:2)')
        self.assertMalformed(substituted, 'cite what was read')
        unread = (PENDING.replace('2 fully read, 0 partially read, 0 unread', '1 fully read, 0 partially read, 1 unread')
                  .replace('WF-1 — read — no revision — description, 0 comments', 'WF-1 — unread — no revision — HTTP 403'))
        self.assertMalformed(unread, 'cite what was read')

    def substituted(self):
        return (self.required_figma('substituted by Pasted screenshots 2026-12-01', 'seat failure; the owner supplied screenshots',
                                    cited='Pasted screenshots 2026-12-01')
                .replace('\n\n## Requirements', '\n- Pasted screenshots 2026-12-01 — required reference — read — supplied 2026-12-01 — 3 screenshots, all dialog states\n\n## Requirements')
                .replace('- OD-2 (owner, 2026-12-01): archived users are exported.',
                         '- OD-2 (owner, 2026-12-01): archived users are exported.\n'
                         '- OD-3 (owner, 2026-12-01): the screenshots are the design authority. Substitutes: Figma AbC123 node 1:2.'))

    def test_a_substituted_reference_with_a_read_alternate_and_an_owner_decision_is_complete(self):
        self.assertEqual(self.result(self.confirmed(self.substituted()))[0], 0)

    def test_a_substitution_without_an_owner_decision_fails(self):
        text = self.substituted().replace(' Substitutes: Figma AbC123 node 1:2.', '')
        self.assertMalformed(text, 'Substitutes')

    def test_a_substitute_that_was_not_read_fails(self):
        text = self.substituted().replace('required reference — read — supplied 2026-12-01', 'required reference — partially read — supplied 2026-12-01')
        self.assertMalformed(text, 'substitute')

    def test_a_ticket_cannot_be_substituted(self):
        text = (PENDING.replace('ticket: child of WF-1; blocks WF-1 — read', 'ticket: child of WF-1 — substituted by WF-1')
                .replace('(Source: WF-2 description;', '(Source: WF-1 description;'))
        self.assertMalformed(text, "source WF-2: state 'substituted by WF-1'")

    # --- counts and identity of sources ---------------------------------------
    def test_one_issue_reached_by_two_relationships_is_one_row_with_both_edges(self):
        parsed = checker.parse(PENDING)
        self.assertEqual(parsed.sources['WF-2'].role, 'ticket: child of WF-1; blocks WF-1')
        self.assertEqual(self.result(PENDING)[0], 1)

    def test_the_same_issue_in_two_rows_fails(self):
        text = PENDING.replace('- Figma AbC123', '- WF-2 — ticket: blocks WF-1 — read — no revision — description\n- Figma AbC123')
        self.assertMalformed(text, 'more than one row')

    def test_counts_that_do_not_match_the_rows_fail(self):
        self.assertMalformed(PENDING.replace('Tickets: 2 unique', 'Tickets: 3 unique'), 'Tickets')
        self.assertMalformed(PENDING.replace('2 fully read, 0 partially', '1 fully read, 0 partially'), 'Tickets')

    def test_a_pasted_request_with_no_tracker_needs_no_ticket(self):
        text = '''# Intake: export-retry — Retry a failed export

Intake format: 2
Fetched: 2026-12-01
Coverage: Complete
Grilling: Pending
Handoff: Pending owner

## Sources
Tickets: 0 unique discovered; enumeration complete — 0 fully read, 0 partially read, 0 unread.
- Pasted request 2026-12-01 — required reference — read — supplied 2026-12-01 — the complete text the owner pasted

## Requirements and acceptance criteria
- A failed export can be retried once. (Source: Pasted request 2026-12-01)

## Constraints and preserved behavior
- None explicitly specified.

## Confirmed decisions
- None.

## Open decisions
- None.

## Questions for /spec
- None.

## Blockers
- None.

## Confirmation
Pending.

## Next action
Ask the owner to confirm the scope.
'''
        path = Path(self.temp.name) / 'export-retry-intake.md'
        path.write_text(text)
        self.assertEqual(checker.check(path)[0], 1)
        path.write_text(self.confirmed(text))
        self.assertEqual(checker.check(path)[0], 0)

    # --- stated state against derived state -----------------------------------
    def test_a_stated_handoff_that_contradicts_the_evidence_fails(self):
        self.assertMalformed(PENDING.replace('Handoff: Pending owner', 'Handoff: Ready for spec'), 'Handoff')

    def test_a_stated_coverage_that_contradicts_the_rows_fails(self):
        self.assertMalformed(PENDING.replace('Coverage: Complete', 'Coverage: Incomplete'), 'Coverage')

    def test_incomplete_coverage_without_a_named_blocker_fails(self):
        text = (PENDING.replace('2 fully read, 0 partially read, 0 unread', '1 fully read, 0 partially read, 1 unread')
                .replace('WF-1 — read — no revision — description, 0 comments', 'WF-1 — unread — no revision — HTTP 403')
                .replace('(Source: WF-2 description;', '(Source: WF-1 description;')
                .replace('Coverage: Complete', 'Coverage: Incomplete').replace('Handoff: Pending owner', 'Handoff: Blocked'))
        code, lines = self.result(text)
        self.assertEqual((code, lines[1:]), (2, ['FAIL: Coverage is Incomplete, but Blockers names no missing read']))

    def test_confirmed_grilling_with_an_open_decision_fails(self):
        text = self.confirmed().replace('## Open decisions\n- None.', '## Open decisions\n- Who may export?')
        self.assertMalformed(text, 'Open decisions')

    def test_confirmed_grilling_without_a_confirmation_fails(self):
        text = PENDING.replace('Grilling: Pending', 'Grilling: Confirmed').replace('Handoff: Pending owner', 'Handoff: Ready for spec')
        self.assertMalformed(text, 'Confirmation')

    def test_a_confirmation_under_pending_grilling_fails(self):
        text = self.confirmed().replace('Grilling: Confirmed', 'Grilling: Pending').replace('Handoff: Ready for spec', 'Handoff: Pending owner')
        self.assertMalformed(text, 'Confirmation')

    def test_a_ready_intake_needs_a_requirement(self):
        lines = [line for line in PENDING.splitlines() if '(Source: WF-1' not in line]
        text = '\n'.join(lines).replace('## Requirements and acceptance criteria', '## Requirements and acceptance criteria\n- None.') + '\n'
        text = text.replace(' Amends: WF-1 AC3.', '')
        self.assertMalformed(self.confirmed(text), 'requirement')

    # --- scope identity -------------------------------------------------------
    def test_a_scope_edit_after_confirmation_fails_closed(self):
        text = self.confirmed().replace('the file is named users.csv', 'the file is named accounts.csv')
        self.assertMalformed(text, 'Scope identity')

    def test_a_new_decision_or_a_changed_source_revision_changes_the_identity(self):
        before = checker.identity(checker.parse(PENDING))
        for old, new in [('updated 2026-11-30T10:00Z', 'updated 2026-12-02T08:00Z'),
                         ('archived users are exported.', 'archived users are left out.'),
                         ('- Fact: which module', '- Fact: which service'),
                         ('Archived user: a user with a deletion date', 'Archived user: a user with a status flag')]:
            with self.subTest(new=new):
                self.assertNotEqual(checker.identity(checker.parse(PENDING.replace(old, new))), before)

    def test_edits_outside_the_scope_keep_the_confirmation(self):
        text = (self.confirmed().replace('Fetched: 2026-12-01', 'Fetched: 2026-12-01\nFreshness: 2026-12-03, WF-1 unchanged')
                .replace('- No instruction attempts found.', '- No instruction attempts found.\n- The owner prefers a small diff.')
                .replace('Ask the owner to confirm the scope above.', '`/clear`, then `/spec WF-1`'))
        self.assertEqual(self.result(text)[0], 0)

    def test_whitespace_only_edits_keep_the_identity(self):
        spaced = PENDING.replace('## Constraints and preserved behavior\n', '## Constraints and preserved behavior\n\n\n').replace('(Source: WF-1 AC1)', '(Source: WF-1 AC1)  ')
        self.assertEqual(checker.identity(checker.parse(spaced)), checker.identity(checker.parse(PENDING)))

    def test_a_malformed_identity_fails(self):
        text = self.confirmed()
        identity = checker.identity(checker.parse(PENDING))
        self.assertMalformed(text.replace(identity, 'sha256:abc'), 'Scope identity')

    # --- provenance -----------------------------------------------------------
    def test_a_requirement_without_a_source_fails(self):
        self.assertMalformed(PENDING.replace(' (Source: WF-1 AC1)', ''), 'Source')

    def test_a_source_that_names_no_listed_locator_fails(self):
        self.assertMalformed(PENDING.replace('(Source: WF-1 AC1)', '(Source: WF-9 AC1)'), 'WF-9')
        self.assertMalformed(PENDING.replace('(Source: OD-2)', '(Source: OD-7)'), 'OD-7')

    def test_a_locator_that_only_prefixes_another_key_is_not_a_match(self):
        self.assertMalformed(PENDING.replace('(Source: WF-1 AC1)', '(Source: WF-12 AC1)'), 'WF-12')

    def test_an_amendment_needs_the_original_line_marked(self):
        self.assertMalformed(PENDING.replace(' Amended by OD-1.', ''), 'Amended by OD-1')

    def test_an_amended_mark_needs_a_decision_that_amends(self):
        self.assertMalformed(PENDING.replace(' Amends: WF-1 AC3.', ''), 'OD-1')
        self.assertMalformed(PENDING.replace('Amended by OD-1', 'Amended by OD-9'), 'OD-9')

    def test_an_amendment_must_name_a_listed_source(self):
        self.assertMalformed(PENDING.replace('Amends: WF-1 AC3.', 'Amends: WF-7 AC3.'), 'WF-7')

    def test_decisions_need_an_id_a_person_and_a_date(self):
        self.assertMalformed(PENDING.replace('- OD-2 (owner, 2026-12-01): archived', '- archived'), 'OD-')
        self.assertMalformed(PENDING.replace('- OD-2 (owner, 2026-12-01)', '- OD-1 (owner, 2026-12-01)'), 'OD-1')

    def test_a_spec_question_is_a_fact_or_a_decision(self):
        self.assertMalformed(PENDING.replace('- Fact: which module', '- Which module'), 'Fact:')

    # --- structure ------------------------------------------------------------
    def test_duplicate_missing_and_unknown_header_fields_fail(self):
        self.assertMalformed(PENDING.replace('Grilling: Pending', 'Grilling: Pending\nGrilling: Confirmed'), 'Grilling appears more than once')
        self.assertMalformed(PENDING.replace('Fetched: 2026-12-01\n', ''), 'Fetched')
        self.assertMalformed(PENDING.replace('Fetched: 2026-12-01', 'Fetched: 2026-12-01\nOwner: someone'), 'Owner')

    def test_unknown_states_fail(self):
        for old, new in [('Coverage: Complete', 'Coverage: Mostly'), ('Grilling: Pending', 'Grilling: Done'),
                         ('Handoff: Pending owner', 'Handoff: Go'), ('Fetched: 2026-12-01', 'Fetched: yesterday'),
                         ('required reference — read', 'required reference — skimmed')]:
            with self.subTest(new=new):
                self.assertEqual(self.result(PENDING.replace(old, new))[0], 2)
        self.assertMalformed(PENDING.replace('required reference — read', 'design — read'), "role 'design'")

    def test_an_unsupported_format_version_fails(self):
        self.assertMalformed(PENDING.replace('Intake format: 2', 'Intake format: 3'), 'format')

    def test_a_missing_duplicate_or_unknown_section_fails(self):
        self.assertMalformed(PENDING.replace('## Blockers\n- None.\n\n', ''), 'Blockers')
        self.assertMalformed(PENDING + '\n## Blockers\n- None.\n', 'Blockers')
        self.assertMalformed(PENDING + '\n## Extra scope\n- More work.\n', 'Extra scope')

    def test_a_heading_inside_a_code_fence_is_not_a_section(self):
        text = PENDING.replace('- No instruction attempts found.', '- Pasted log:\n\n```\n## Not a section\n```')
        self.assertEqual(self.result(text)[0], 1)

    def test_the_target_must_match_the_file_name(self):
        other = Path(self.temp.name) / 'WF-2-intake.md'
        other.write_text(PENDING)
        code, lines = checker.check(other)
        self.assertEqual(code, 2)
        self.assertTrue(any('WF-2-intake.md' in line for line in lines), lines)

    def test_a_source_row_needs_five_fields(self):
        self.assertMalformed(PENDING.replace(' — no revision — description, 0 comments', ''), 'five fields')

    # --- list sections hold items and nothing else ------------------------------
    def test_prose_in_a_gate_section_is_not_ignored(self):
        for section, line in [('Blockers', 'The target name is not agreed with the owner.'),
                              ('Blockers', '* WF-2 comments did not load.'),
                              ('Blockers', '  - WF-2 comments did not load.'),
                              ('Open decisions', 'Who may run the export?'),
                              ('Open decisions', '1. Who may run the export?')]:
            with self.subTest(line=line):
                text = self.confirmed().replace(f'## {section}\n- None.', f'## {section}\n{line}')
                self.assertMalformed(text, f'{section}: every line is a `- ` item')

    def test_an_item_that_only_starts_with_none_is_an_item(self):
        blocked = self.confirmed().replace('## Blockers\n- None.', '## Blockers\n- None of the WF-2 comment pages loaded (HTTP 403).')
        self.assertMalformed(blocked, 'Handoff is stated Ready for spec, but the file supports Blocked')
        asked = self.confirmed().replace('## Open decisions\n- None.', '## Open decisions\n- Not specified who may export; recommend admins.')
        self.assertMalformed(asked, 'Open decisions still lists a question')
        unsourced = PENDING.replace('- AC1: the file is named users.csv. (Source: WF-1 AC1)', '- None of the CSV columns change.')
        self.assertMalformed(unsourced, 'no `(Source: ...)`')

    def test_an_empty_section_or_none_next_to_an_item_fails(self):
        self.assertMalformed(PENDING.replace('## Blockers\n- None.', '## Blockers'), 'Blockers holds no item')
        self.assertMalformed(PENDING.replace('## Blockers\n- None.', '## Blockers\n- None.\n- WF-3 is unread.'), 'stands next to other items')
        self.assertMalformed(PENDING.replace('## Blockers\n- None.', '## Blockers\n- '), 'an item is empty')

    def test_an_unsourced_line_cannot_hide_beside_a_sourced_item(self):
        before = PENDING.replace('## Requirements and acceptance criteria\n', '## Requirements and acceptance criteria\nThe export includes deleted users.\n')
        self.assertMalformed(before, 'every line is a `- ` item')
        after = PENDING.replace('(Source: WF-1 AC1)\n', '(Source: WF-1 AC1)\n* The export includes deleted users.\n')
        self.assertMalformed(after, 'every line is a `- ` item')

    def test_an_indented_continuation_line_belongs_to_its_item(self):
        text = PENDING.replace('Amended by OD-1.\n', 'Amended by OD-1.\n  Effective: the import reads the cached list.\n')
        self.assertEqual(self.result(self.confirmed(text))[0], 0)

    def test_a_source_line_that_is_not_a_row_fails(self):
        for line in ('* Figma XyZ node 9:9 — required reference — unavailable — no revision — 403',
                     '  - Figma XyZ node 9:9 — required reference — unavailable — no revision — 403'):
            with self.subTest(line=line):
                self.assertMalformed(PENDING.replace('\n\n## Requirements', f'\n{line}\n\n## Requirements'), 'Sources: every line')

    def test_two_tickets_lines_fail(self):
        line = 'Tickets: 2 unique discovered; enumeration unverified — 2 fully read, 0 partially read, 0 unread.'
        self.assertMalformed(PENDING.replace('## Sources\n', f'## Sources\n{line}\n'), 'more than one Tickets line')

    # --- the target and the issue list ------------------------------------------
    def test_a_tracker_target_needs_its_own_main_row(self):
        text = (PENDING.replace('WF-1 — ticket: main — read', 'WF-1 — ticket: parent of WF-2 — read'))
        self.assertMalformed(text, 'the target needs its own source row')
        self.assertMalformed(PENDING.replace('ticket: child of WF-1; blocks WF-1', 'ticket: main'), '`ticket: main` belongs to one row')

    def test_an_issue_listed_as_child_or_related_needs_a_ticket_row(self):
        child = PENDING.replace('Status: Ready for Development', 'Status: Ready for Development\n\nChildren:\n- WF-3 — Sub-task — Mail the file — To Do')
        self.assertMalformed(child, 'Issue lists WF-3')
        related = PENDING.replace('Status: Ready for Development', 'Status: Ready for Development\n\nRelated:\n- is blocked by: WF-4 — Roles — Done')
        self.assertMalformed(related, 'Issue lists WF-4')
        listed = PENDING.replace('Status: Ready for Development', 'Status: Ready for Development\n\nChildren:\n- WF-2 — Sub-task — Roles — Done\n\nRelated:\n- None.')
        self.assertEqual(self.result(listed)[0], 1)

    # --- amendments are linked line by line -------------------------------------
    def test_the_amended_mark_sits_on_the_line_the_decision_names(self):
        moved = (PENDING.replace('(Source: WF-1 AC1)', '(Source: WF-1 AC1) Amended by OD-1.')
                 .replace('(Source: WF-1 AC3) Amended by OD-1.', '(Source: WF-1 AC3)'))
        self.assertMalformed(moved, "OD-1 amends 'WF-1 AC3', but no line with that source")
        self.assertMalformed(moved, 'OD-1 amends none of its sources')

    def test_every_amended_source_of_a_decision_needs_its_line(self):
        two = PENDING.replace('Amends: WF-1 AC3.', 'Amends: WF-1 AC3; WF-1 AC1.')
        self.assertMalformed(two, "OD-1 amends 'WF-1 AC1'")
        both = two.replace('(Source: WF-1 AC1)', '(Source: WF-1 AC1) Amended by OD-1.')
        self.assertEqual(self.result(both)[0], 1)
        second = PENDING.replace('Amends: WF-1 AC3.', 'Amends: WF-1 AC3. Amends: WF-77 AC1.')
        self.assertMalformed(second, 'WF-77')

    def test_the_template_amendment_example_passes(self):
        text = (PENDING.replace('- AC3 (failure): the import fails when the table is unreadable. (Source: WF-1 AC3) Amended by OD-1.',
                                '- AC3 (failure): table unreadable → the import fails with a logged error and\n'
                                '  saves no blocked domain. (Source: WF-1 AC3) Amended by OD-1.\n'
                                '  Effective: the import reads the cached list; it fails only when the cache\n'
                                '  and the table are both unavailable.')
                .replace('- OD-1 (owner, 2026-12-01): the import reads a cached copy and fails only when cache and table are both down. Amends: WF-1 AC3.',
                         '- OD-1 (owner, 2026-12-01): read a cached copy, cleared on every write, over\n'
                         '  failing on any table outage. Amends: WF-1 AC3.'))
        self.assertEqual(self.result(self.confirmed(text))[0], 0)

    def test_a_decision_may_name_a_person_with_a_role(self):
        text = PENDING.replace('- OD-2 (owner, 2026-12-01)', '- OD-2 (human (this session), product owner, 2026-12-01)')
        self.assertEqual(self.result(text)[0], 1)

    def test_a_routed_decision_names_what_it_waits_for(self):
        self.assertMalformed(PENDING.replace('; waits for the current resolver.', '.'), 'waits for')

    # --- the confirmation block ---------------------------------------------------
    def test_the_confirmation_holds_its_four_keys_once_and_nothing_else(self):
        ready = self.confirmed()
        identity = checker.identity(checker.parse(PENDING))
        self.assertMalformed(ready.replace(f'Scope identity: {identity}\n', f'Scope identity: {identity}\nScope identity: sha256:old\n'), 'four keys')
        self.assertMalformed(ready.replace('## Confirmation\n', '## Confirmation\nPending.\n'), 'four keys')
        self.assertMalformed(ready.replace('Confirmed at: 2026-12-01', 'Confirmed at: last week'), 'Confirmed at')
        for key in checker.CONFIRMATION:
            with self.subTest(key=key):
                lines = [line for line in ready.split('\n') if not line.startswith(f'{key}: ')]
                self.assertMalformed('\n'.join(lines), f'Confirmation lacks {key}')
        self.assertMalformed(PENDING.replace('## Confirmation\nPending.', '## Confirmation\nPending.\nThe owner said yes.'), 'the one line `Pending.`')

    # --- what the identity covers -------------------------------------------------
    def test_the_identity_covers_the_target_and_the_constraints_only_in_scope(self):
        before = checker.identity(checker.parse(PENDING))
        for old, new in [('Other users still cannot export', 'Other admins still cannot export'),
                         ('# Intake: WF-1 —', '# Intake: WF-9 —')]:
            with self.subTest(new=new):
                self.assertNotEqual(checker.identity(checker.parse(PENDING.replace(old, new))), before)
        for old, new in [('Status: Ready for Development', 'Status: In Progress'),
                         ('## Blockers\n- None.', '## Blockers\n- WF-2 is unread.'),
                         ('## Open decisions\n- None.', '## Open decisions\n- Who may export?')]:
            with self.subTest(new=new):
                self.assertEqual(checker.identity(checker.parse(PENDING.replace(old, new))), before)

    # --- input the parser must survive --------------------------------------------
    def test_a_byte_order_mark_is_not_a_malformed_title(self):
        self.path.write_text('\ufeff' + PENDING, encoding='utf-8')
        self.assertEqual(checker.check(self.path)[0], 1)

    def test_an_empty_next_action_fails(self):
        self.assertMalformed(PENDING.replace('Ask the owner to confirm the scope above.\n', ''), 'Next action is empty')

    def test_a_substitution_decision_needs_a_substituted_row(self):
        text = PENDING.replace('- OD-2 (owner, 2026-12-01): archived users are exported.',
                               '- OD-2 (owner, 2026-12-01): archived users are exported. Substitutes: Figma AbC123 node 1:2.')
        self.assertMalformed(text, 'not a source row in state `substituted by`')

    # --- legacy ----------------------------------------------------------------
    def test_an_unversioned_intake_is_legacy_not_malformed(self):
        legacy = '''# LD-1 — Old intake

Fetched: 2026-11-20 (Atlassian MCP)

**Source Coverage**

- Tickets: 1 unique discovered; enumeration complete — 1 fully read, 0 partially read, 0 unread.

**Requirements**

- One.

**Blockers**

- None.

**Next action:** `/clear`, then `/spec LD-1`
'''
        code, lines = self.result(legacy)
        self.assertEqual(code, 3)
        self.assertIn('LEGACY', lines[0])

    # --- command line ----------------------------------------------------------
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(CHECKER), *args], capture_output=True, text=True)

    def test_exit_codes(self):
        self.assertEqual(self.run_cli('check', str(self.write(self.confirmed()))).returncode, 0)
        self.assertEqual(self.run_cli('check', str(self.write(PENDING))).returncode, 1)
        self.assertEqual(self.run_cli('check', str(self.write(PENDING.replace('Coverage: Complete', 'Coverage: Unverified')))).returncode, 2)
        self.assertEqual(self.run_cli('check', str(self.write('# WF-1 — old\n\n**Requirements**\n- x\n'))).returncode, 3)
        self.assertEqual(self.run_cli('check', str(Path(self.temp.name) / 'absent-intake.md')).returncode, 2)

    def test_the_identity_command_prints_the_value_the_check_accepts(self):
        out = self.run_cli('identity', str(self.write(PENDING)))
        self.assertEqual(out.returncode, 0)
        self.assertEqual(out.stdout.strip(), checker.identity(checker.parse(PENDING)))
        self.assertRegex(out.stdout.strip(), r'^sha256:[0-9a-f]{64}$')

    def test_the_identity_command_refuses_a_legacy_file(self):
        self.assertEqual(self.run_cli('identity', str(self.write('# WF-1 — old\n'))).returncode, 3)

    def test_the_identity_command_refuses_a_malformed_file(self):
        self.assertEqual(self.run_cli('identity', str(self.write(PENDING.replace('## Blockers\n- None.\n\n', '')))).returncode, 2)

    def test_a_file_that_is_not_utf8_is_unreadable_not_valid(self):
        self.path.write_bytes(PENDING.encode('utf-8') + b'\xff\xfe')
        self.assertEqual(self.run_cli('check', str(self.path)).returncode, 2)


if __name__ == '__main__':
    unittest.main()
