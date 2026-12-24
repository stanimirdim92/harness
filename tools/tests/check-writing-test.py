#!/usr/bin/env python3
"""Fixture tests for tools/checks/check-writing.py.

The splitter is the risk: a filler word in code, a table or a quote is not
prose, and a check that cries wolf gets switched off.
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('cw', Path(__file__).resolve().parent.parent / 'checks' / 'check-writing.py')
cw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cw)

FILLER = 'This change is just a rename of the file.'
CLEAN = 'This change renames the file.'


class Units(unittest.TestCase):
    def test_list_items_without_full_stops_stay_separate(self):
        self.assertEqual(cw.units('- first item\n- second item\n'), [(1, 'first item'), (2, 'second item')])

    def test_wrapped_lines_join_their_paragraph_and_item(self):
        text = 'One sentence that is\nwrapped over two lines.\n\n- An item that\n  wraps too.\n'
        self.assertEqual(cw.units(text), [(1, 'One sentence that is wrapped over two lines.'),
                                          (4, 'An item that wraps too.')])

    def test_code_tables_headings_front_matter_comments_skipped(self):
        text = ('---\ndescription: ' + FILLER + '\n---\n# ' + FILLER + '\n\n```\n' + FILLER + '\n```\n\n'
                '| ' + FILLER + ' |\n\n<!-- ' + FILLER + ' -->\n' + CLEAN + '\n')
        self.assertEqual([u for _, u in cw.units(text)], [CLEAN])


class Verdict(unittest.TestCase):
    def run_on(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'doc.md'
            p.write_text(text)
            return cw.main([str(p)])

    def test_filler_word_fails_and_code_quotes_names_pass(self):
        self.assertEqual(self.run_on(FILLER), 1)
        self.assertEqual(self.run_on('The flag `just` and the phrase "very old" stay. '
                                     'EARS means Easy Approach to Requirements.'), 0)
        self.assertEqual(cw.filler('First line here.\n\nIt is really fast now.\n'), [(3, 'really')])

    def test_long_sentence_passes(self):
        self.assertEqual(self.run_on(' '.join(['word'] * 60) + '.'), 0)

    def test_default_scope_starts_at_first_filler_adr(self):
        numbers = [int(p.name[:4]) for p in cw.default_files()]
        self.assertTrue(numbers)
        self.assertEqual(min(numbers), cw.FIRST_FILLER_ADR)


if __name__ == '__main__':
    unittest.main(verbosity=1)
