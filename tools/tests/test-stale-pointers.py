#!/usr/bin/env python3
"""Fixture tests for skills/code-review-and-quality/scripts/stale-pointers.py
(ADR 0173): spec, plan and todo `path:line` pointers into lines the change moves or changes
in place, unchanged lines, dated spec lines, files outside the diff, deleted files, and pointers
the candidate already corrected."""
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / 'claude' / 'skills' / 'code-review-and-quality'
          / 'scripts' / 'stale-pointers.py')
spec = importlib.util.spec_from_file_location('sp', SCRIPT)
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)

ROW = ''.join(f'row line {n}\n' for n in range(1, 11))
SPEC_PATH = 'docs/tickets/AB-1/AB-1-SPEC.md'
SPEC = """# Spec AB-1
The parser sits at `Row.tsx:3-4`.
The full path is `src/ui/Row.tsx:7`.
The helper lives at `src/lib/helper.py:2`.
The old view is `src/ui/Old.tsx:1`.
Figma node `23013:2745` and `lang/{en,de}/ticker.php:140` are not pointers.
"""


class StalePointers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.cwd = os.getcwd()
        os.chdir(self.repo)
        self.git('init', '-q', '-b', 'main')
        self.write('src/ui/Row.tsx', ROW)
        self.write('src/ui/Old.tsx', 'old\n')
        self.write('src/lib/helper.py', 'a\nb\nc\n')
        self.write(SPEC_PATH, SPEC)
        self.commit('base')
        self.git('checkout', '-q', '-b', 'ticket')

    def tearDown(self):
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def git(self, *args):
        subprocess.run(['git', '-c', 'user.email=t@t', '-c', 'user.name=t', *args], check=True, capture_output=True)

    def write(self, path, text):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit(self, msg='change'):
        self.git('add', '-A'); self.git('commit', '-qm', msg)

    def run_script(self):
        with redirect_stdout(io.StringIO()) as out:
            rc = sp.main(['--base', 'main', '--json', 'AB-1'])
        return rc, json.loads(out.getvalue())

    def found(self, hits):
        return sorted((h['line'], h['path'], h['lines']) for h in hits)

    def test_moved_line_is_a_hit(self):
        self.write('src/ui/Row.tsx', 'import x\n' + ROW); self.commit()
        rc, hits = self.run_script()
        self.assertEqual(rc, 1)
        self.assertEqual(self.found(hits), [(2, 'src/ui/Row.tsx', '3-4'), (3, 'src/ui/Row.tsx', '7')])
        self.assertEqual(hits[0]['reason'], 'line moved since main')

    def test_line_changed_in_place_is_marked_so(self):
        self.write('src/ui/Row.tsx', ROW.replace('row line 7\n', 'row line 7 = 320\n')); self.commit()
        rc, hits = self.run_script()
        self.assertEqual(rc, 1)
        self.assertEqual(self.found(hits), [(3, 'src/ui/Row.tsx', '7')])
        self.assertEqual(hits[0]['reason'], 'line changed in place since main')

    def test_duplicate_line_elsewhere_does_not_imply_movement(self):
        self.write('src/ui/Row.tsx', ROW.replace('row line 7', 'edited') + 'row line 7\n')
        self.commit()
        self.assertEqual(self.run_script()[1][0]['reason'], 'line changed in place since main')

    def test_mixed_insert_and_edit_requires_inspection(self):
        self.write('src/ui/Row.tsx', ROW.replace('row line 7', 'insert\nedited'))
        self.commit()
        self.assertEqual(self.run_script()[1][0]['reason'], 'line location uncertain since main')

    def test_repeated_citation_does_not_reset_original(self):
        self.write('src/ui/Row.tsx', 'insert\n' + ROW)
        self.commit()
        self.write(SPEC_PATH, SPEC + 'Again `src/ui/Row.tsx:7`.\n')
        self.commit()
        hits = self.run_script()[1]
        self.assertEqual([h['line'] for h in hits if h['lines'] == '7'], [3])

    def test_bare_line_pointer_takes_the_file_before_it(self):
        self.write(SPEC_PATH, SPEC + 'Precedent: `src/ui/Row.tsx:1-2` (fixtures), `:9` (the call).\n')
        self.commit('a continued pointer')
        self.write('src/ui/Row.tsx', ROW.replace('row line 8\n', 'row line 8\nnew line\n')); self.commit()
        rc, hits = self.run_script()
        self.assertEqual(rc, 1)
        self.assertEqual(self.found(hits), [(7, 'src/ui/Row.tsx', '9')])
        self.assertEqual(hits[0]['pointer'], ':9')

    def test_bare_line_pointer_takes_a_bare_file_span_before_it(self):
        # The LD-706 todo shape (cb27ecfd3): `path` (`:33-46` add ...; `:55-60` unskip ...).
        self.write(SPEC_PATH, SPEC + '- `src/ui/Row.tsx` (`:9` the call; `:2` the header)\n')
        self.commit('a file span, then bare line spans')
        self.write('src/ui/Row.tsx', ROW.replace('row line 8\n', 'row line 8\nnew line\n')); self.commit()
        rc, hits = self.run_script()
        self.assertEqual(rc, 1)
        self.assertEqual(self.found(hits), [(7, 'src/ui/Row.tsx', '9')])

    def test_bare_line_pointer_after_an_unknown_file_span_is_skipped(self):
        self.write(SPEC_PATH, SPEC + '- `src/ui/Missing.tsx` (`:9` the call)\n'); self.commit('unknown file')
        self.write('src/ui/Row.tsx', ROW.replace('row line 8\n', 'row line 8\nnew line\n')); self.commit()
        self.assertEqual(self.run_script(), (0, []))

    def test_bare_line_pointer_with_no_file_before_it_is_skipped(self):
        self.write(SPEC_PATH, SPEC + 'See `:9`.\n'); self.commit('an orphan')
        self.write('src/ui/Row.tsx', ROW.replace('row line 8\n', 'row line 8\nnew line\n')); self.commit()
        self.assertEqual(self.run_script(), (0, []))

    def test_change_below_the_pointed_lines_is_clean(self):
        self.write('src/ui/Row.tsx', ROW + 'row line 11\n'); self.commit()
        self.assertEqual(self.run_script(), (0, []))

    def test_dated_spec_line_is_skipped(self):
        self.write(SPEC_PATH, SPEC.replace('at `Row.tsx:3-4`.', 'at `Row.tsx:3-4` (read at `abc1234`).'))
        self.commit('date the pointer')
        self.write('src/ui/Row.tsx', 'import x\n' + ROW); self.commit()
        rc, hits = self.run_script()
        self.assertEqual(self.found(hits), [(3, 'src/ui/Row.tsx', '7')])

    def test_file_outside_the_diff_is_skipped(self):
        self.write('src/other.py', 'x\n'); self.commit()
        self.assertEqual(self.run_script(), (0, []))

    def test_deleted_file_is_a_hit(self):
        self.git('rm', '-q', 'src/ui/Old.tsx'); self.commit()
        rc, hits = self.run_script()
        self.assertEqual(rc, 1)
        self.assertEqual(self.found(hits), [(5, 'src/ui/Old.tsx', '1')])
        self.assertEqual(hits[0]['reason'], 'file deleted since main')

    def test_renamed_file_is_a_hit_on_its_old_path(self):
        self.git('mv', 'src/lib/helper.py', 'src/lib/helpers.py'); self.commit()
        rc, hits = self.run_script()
        self.assertEqual(self.found(hits), [(4, 'src/lib/helper.py', '2')])
        self.assertEqual(hits[0]['reason'], 'file deleted since main')

    def test_spec_written_on_the_ticket_branch_dates_its_pointers(self):
        self.git('checkout', '-q', 'main')
        self.git('rm', '-q', SPEC_PATH); self.commit('base without the spec')
        self.git('checkout', '-q', '-B', 'ticket')
        self.write(SPEC_PATH, SPEC); self.commit('spec')
        self.write('src/ui/Row.tsx', ROW + 'row line 11\n'); self.commit('append')
        self.assertEqual(self.run_script(), (0, []))
        self.write('src/ui/Row.tsx', 'import x\n' + ROW); self.commit('move the lines')
        rc, hits = self.run_script()
        self.assertEqual(self.found(hits), [(2, 'src/ui/Row.tsx', '3-4'), (3, 'src/ui/Row.tsx', '7')])

    def test_ambiguous_bare_name_is_skipped(self):
        self.write('src/legacy/Row.tsx', ROW)
        self.write('src/ui/Row.tsx', 'import x\n' + ROW); self.commit()
        rc, hits = self.run_script()
        self.assertEqual(self.found(hits), [(3, 'src/ui/Row.tsx', '7')])

    def test_pointer_the_candidate_corrected_is_clean_until_its_file_changes_again(self):
        self.write('src/ui/Row.tsx', 'import x\n' + ROW); self.commit('move the lines')
        self.write(SPEC_PATH, SPEC.replace('`Row.tsx:3-4`', '`Row.tsx:4-5`').replace('Row.tsx:7`', 'Row.tsx:8`'))
        self.commit('update the spec pointers')
        self.assertEqual(self.run_script(), (0, []))
        self.write('src/ui/Row.tsx', 'import y\nimport x\n' + ROW); self.commit('move them again')
        rc, hits = self.run_script()
        self.assertEqual(rc, 1)
        self.assertEqual(self.found(hits), [(2, 'src/ui/Row.tsx', '4-5'), (3, 'src/ui/Row.tsx', '8')])
        self.assertNotEqual(hits[0]['since'], 'main')

    def test_plan_and_todo_pointers_are_scanned(self):
        self.write('docs/tickets/AB-1/AB-1-plan.md', 'Precedent: `src/lib/helper.py:2`.\n')
        self.write('docs/tickets/AB-1/AB-1-todo.md', 'Edit\n\nat `Row.tsx:9`.\n')
        self.commit('plan and todo')
        self.write('src/lib/helper.py', 'z\na\nb\nc\n')
        self.write('src/ui/Row.tsx', 'import x\n' + ROW); self.commit()
        rc, hits = self.run_script()
        self.assertEqual(rc, 1)
        by_doc = sorted((h['doc'].rsplit('/', 1)[1], h['line'], h['lines']) for h in hits)
        self.assertIn(('AB-1-plan.md', 1, '2'), by_doc)
        self.assertIn(('AB-1-todo.md', 3, '9'), by_doc)
        self.assertIn(('AB-1-SPEC.md', 4, '2'), by_doc)

    def test_missing_plan_and_todo_are_skipped(self):
        self.write('src/ui/Row.tsx', 'import x\n' + ROW); self.commit()
        rc, hits = self.run_script()
        self.assertEqual({h['doc'] for h in hits}, {SPEC_PATH})

    def test_missing_spec_cannot_run(self):
        self.git('rm', '-q', SPEC_PATH); self.commit()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(sp.main(['--base', 'main', 'AB-1']), 2)


if __name__ == '__main__':
    unittest.main(verbosity=1)
