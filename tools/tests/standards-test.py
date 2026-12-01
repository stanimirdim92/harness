#!/usr/bin/env python3
"""Tests for tools/checks/standards.py: marker parsing and level precedence."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('standards', Path(__file__).resolve().parent.parent / 'checks' / 'standards.py')
std = importlib.util.module_from_spec(spec)
spec.loader.exec_module(std)


def parse(line):
    m = std.MARKER.search(line)
    return m and (m.group(1), m.group(2), (m.group(3) or '').strip())


class Marker(unittest.TestCase):
    def test_name_with_parentheses_and_scope(self):
        self.assertEqual(parse('Standard: BCP 14 (RFC 2119, RFC 8174) (enforced: requirement keywords)'),
                         ('BCP 14 (RFC 2119, RFC 8174)', 'enforced', 'requirement keywords'))

    def test_warns_without_scope(self):
        self.assertEqual(parse('# Standard: EARS (warns)'), ('EARS', 'warns', ''))

    def test_other_words_are_not_markers(self):
        self.assertIsNone(parse('Standard: EARS (preferred)'))


class Level(unittest.TestCase):
    def test_enforced_marker_beats_gate_citation(self):
        level, evidence = std.entry(['claude/commands/spec.md'], [('Enforced', 'tools/checks/x.py', 'scope')])
        self.assertEqual((level, evidence), ('Enforced', '`tools/checks/x.py` (scope)'))

    def test_warn_marker_beats_gate_citation(self):
        level, _ = std.entry(['claude/references/a.md'], [('Recommended', 'x.py', '')])
        self.assertEqual(level, 'Recommended')

    def test_enforced_wins_over_warns(self):
        level, evidence = std.entry([], [('Recommended', 'w.py', ''), ('Enforced', 'e.py', '')])
        self.assertEqual((level, evidence), ('Enforced', '`e.py`'))

    def test_gate_document_makes_it_required(self):
        level, evidence = std.entry(['claude/skills/s/SKILL.md', 'claude/agents/a.md'], [])
        self.assertEqual((level, evidence), ('Required', '`claude/agents/a.md`'))

    def test_skill_only_is_referenced(self):
        self.assertEqual(std.entry(['claude/skills/s/SKILL.md'], [])[0], 'Referenced')

    def test_long_evidence_is_shortened(self):
        _, evidence = std.entry([f'claude/agents/{i}.md' for i in range(5)], [])
        self.assertTrue(evidence.endswith('…') and evidence.count('`') == 6)


class Repository(unittest.TestCase):
    def test_every_listed_standard_is_cited_and_every_marker_is_listed(self):
        _, uncited, unknown = std.build()
        self.assertEqual((uncited, unknown), ([], []))


if __name__ == '__main__':
    unittest.main()
