#!/usr/bin/env python3
"""Which `path:line` pointers in a ticket's spec, plan and todo does this change move? (ADR 0173)

A spec, plan or todo cites code as `TickerPostRow.tsx:217-236` or a full repository path
with a line or a line range, in backticks. The build moves those lines and
nobody updates the document; review caught it only by reading. This finds the
mechanical cases, project-agnostic:

Git diff hunks locate shifted range endpoints. A replacement with no
unique location needs inspection. Deleted files also need correction.
Track each occurrence separately through the document history so adding
a second citation does not reset the first citation's revision.

A bare line pointer (`:699`) takes the file of the last pointer or bare file
span (`src/Foo.php`) before it on the same document line; with none, it is skipped.
A bare file name or a partial path resolves to the one tracked path (at the
base or at HEAD) that ends with it; an ambiguous or unknown name is skipped.
A document line that names a commit (a 7-40 character hex sha in backticks) dates
its pointers to that commit, so it is skipped.

Usage:
    stale-pointers.py --base origin/main LD-123
    stale-pointers.py --base origin/main LD-123 --json
Run from the project root. It reads at HEAD the spec, from
docs/tickets/LD-123/LD-123-SPEC.md or the legacy docs/specs/LD-123-SPEC.md,
and the plan and todo (-plan.md, -todo.md; legacy docs/tasks/) when they exist.

Exit: 0 nothing stale · 1 at least one stale pointer · 2 usage or git error,
or no spec.
"""
import argparse
from collections import defaultdict, deque
from functools import lru_cache
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'references'))
from ticket_paths import ticket_file

CODE_SPAN = re.compile(r'`([^`\n]+)`')
FILE = r'[\w./-]*[\w-]\.[A-Za-z0-9]+'
POINTER = re.compile(rf'({FILE}):(\d+)(?:-(\d+))?')
FILE_SPAN = re.compile(FILE)
BARE = re.compile(r':(\d+)(?:-(\d+))?')
SHA = re.compile(r'`(?=[0-9]*[a-f])[0-9a-f]{7,40}`')


class GitError(Exception):
    pass


def git(*args, ok=False):
    out = subprocess.run(['git', *args], capture_output=True, text=True)
    if out.returncode and not ok:
        raise GitError(' '.join(args))
    return out.returncode, out.stdout


def show(rev, path):
    """The file's lines at rev, or None when rev does not have it."""
    rc, text = git('show', f'{rev}:{path}', ok=True)
    return None if rc else text.splitlines()


def pointers(doc):
    """[(document line, pointer text, path, first line, last line)] outside dated lines."""
    found = []
    for n, line in enumerate(doc.splitlines(), 1):
        if SHA.search(line):
            continue
        path = None
        for span in CODE_SPAN.findall(line):
            m = POINTER.fullmatch(span.strip())
            if m:
                path, first, last = m.group(1), m.group(2), m.group(3)
            elif path and (m := BARE.fullmatch(span.strip())):
                first, last = m.group(1), m.group(2)
            else:
                if FILE_SPAN.fullmatch(span.strip()):
                    path = span.strip()
                continue
            found.append((n, m.group(0), path, int(first), int(last or first)))
    return found


def resolve(name, tracked):
    """The one tracked path that is name or ends with /name, else None."""
    if name in tracked:
        return name
    hits = [p for p in tracked if p.endswith('/' + name)]
    return hits[0] if len(hits) == 1 else None


def dated_pointers(base, doc_path):
    """Keep earlier occurrences when the same citation appears again."""
    _, log = git('log', '--reverse', '--format=%h', f'{base}..HEAD', '--', doc_path)
    previous = defaultdict(deque)
    for rev in [base, *log.splitlines(), 'HEAD']:
        lines = show(rev, doc_path)
        if lines is None and rev == 'HEAD':
            raise GitError(f'HEAD:{doc_path}')
        current = defaultdict(deque)
        for pointer in pointers('\n'.join(lines or [])):
            key = pointer[2:]
            origin = previous[key].popleft() if previous[key] else rev
            current[key].append(origin)
            if rev == 'HEAD':
                yield pointer, origin
        previous = current


HUNK = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', re.M)


def line_change(hunks, k):
    shift = 0
    for start, old, target, new in hunks:
        if k < start or (not old and k == start):
            break
        if k < start + old:
            if old == new == 1 and start == target:
                return 'changed in place'
            return 'location uncertain'
        shift += new - old
    return 'moved' if shift else None


def scan(base, doc_path):
    tracked = set(git('ls-tree', '-r', '--name-only', base)[1].splitlines()) | \
        set(git('ls-tree', '-r', '--name-only', 'HEAD')[1].splitlines())

    @lru_cache(maxsize=None)
    def changes(rev, path):
        before = show(rev, path)
        after = show('HEAD', path)
        _, diff = git('diff', '--no-ext-diff', '--no-textconv', '--no-color', '-U0',
                      rev, 'HEAD', '--', path)
        hunks = [(int(a), int(b or 1), int(c), int(d or 1))
                 for a, b, c, d in HUNK.findall(diff)]
        return before, after, hunks

    hits = []
    for (n, text, name, first, last), rev in dated_pointers(base, doc_path):
        path = resolve(name, tracked)
        if path is None:
            continue
        before, after, hunks = changes(rev, path)
        if before is None:
            continue
        if after is None:
            reason = f'file deleted since {rev}'
        else:
            states = {line_change(hunks, k) for k in {first, last} if 0 < k <= len(before)}
            if 'moved' in states:
                state = 'moved'
            elif 'location uncertain' in states:
                state = 'location uncertain'
            elif 'changed in place' in states:
                state = 'changed in place'
            else:
                continue
            reason = f'line {state} since {rev}'
        lines = str(first) if first == last else f'{first}-{last}'
        hits.append({'doc': doc_path, 'line': n, 'pointer': text, 'path': path, 'lines': lines,
                     'since': rev, 'reason': reason})
    return hits


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--base', required=True)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('ticket')
    args = parser.parse_args(argv)
    try:
        docs = [ticket_file(args.ticket, '-SPEC.md', 'specs').as_posix()]
        for suffix in ('-plan.md', '-todo.md'):
            path = ticket_file(args.ticket, suffix, 'tasks').as_posix()
            if git('cat-file', '-e', f'HEAD:{path}', ok=True)[0] == 0:
                docs.append(path)
        hits = [hit for doc_path in docs for hit in scan(args.base, doc_path)]
    except (GitError, ValueError) as e:
        print(f'stale-pointers: cannot check {args.ticket} against {args.base}: {e}', file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(hits, indent=2))
    elif not hits:
        print('Stale pointers: none found.')
    else:
        print(f'Stale pointers: {len(hits)} ticket document pointer(s) the change moved or edited:')
        for h in hits:
            print(f"  {h['doc']}:{h['line']}  {h['path']}:{h['lines']}  — {h['reason']}")
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main())
