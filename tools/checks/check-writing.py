#!/usr/bin/env python3
"""Fail when prose uses a filler or pressure word.

claude/AGENTS.md "Writing for humans" cuts `just`, `simply`, `easy`, `very` and
`really`. This check finds them in prose and list items. Code blocks, tables,
headings, front matter, HTML comments, inline code and quoted text are skipped.
Only lowercase words match, so a name such as "Easy Approach" passes.

Default scope: ADRs numbered FIRST_FILLER_ADR and later. Older ADRs are dated
records written before the rule, and the ADR README forbids rewriting them.
Pass paths to check anything else, such as a project spec or plan.

Usage:
    python3 tools/checks/check-writing.py            # the checked ADRs
    python3 tools/checks/check-writing.py FILE...    # any markdown files
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADR_DIR = ROOT / 'docs' / 'adr'
FIRST_FILLER_ADR = 176
FILLER = re.compile(r'\b(just|simply|easy|very|really)\b')

LIST_ITEM = re.compile(r'^(?:[-*+]|\d+[.)])\s+')


def units(text):
    """[(line, text)]: each paragraph and list item, wrapped lines joined."""
    text = re.sub(r'<!--.*?-->', lambda m: '\n' * m.group().count('\n'), text, flags=re.S)
    lines = text.split('\n')
    if lines and lines[0].strip() == '---':
        end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == '---'), 0)
        lines = [''] * (end + 1) + lines[end + 1:]
    out, cur, start, fence = [], [], 0, None
    def flush():
        if cur:
            out.append((start, ' '.join(cur)))
            cur.clear()
    for n, raw in enumerate(lines, 1):
        s = raw.strip()
        if fence:
            if s.startswith(fence):
                fence = None
            continue
        m = re.match(r'(`{3,}|~{3,})', s)
        if m:
            flush()
            fence = m.group(1)
            continue
        s = re.sub(r'^(?:>\s?)+', '', s)
        if not s or s.startswith(('|', '#')) or re.fullmatch(r'[-*_=\s]{3,}', s):
            flush()
            continue
        if LIST_ITEM.match(s):
            flush()
            s = LIST_ITEM.sub('', s)
        if not cur:
            start = n
        cur.append(s)
    flush()
    return out


def filler(text):
    """[(line, word)] for each filler word in prose, inline code and quotes skipped."""
    found = []
    for line, unit in units(text):
        unit = re.sub(r'`[^`]*`|"[^"]*"', '', unit)
        found += [(line, m.group(1)) for m in FILLER.finditer(unit)]
    return found


def default_files():
    return [path for path in sorted(ADR_DIR.glob('[0-9][0-9][0-9][0-9]-*.md'))
            if int(path.name[:4]) >= FIRST_FILLER_ADR]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('files', nargs='*', type=Path)
    args = parser.parse_args(argv)

    files = args.files or default_files()
    failed = 0
    for path in files:
        words = filler(path.read_text(encoding='utf-8'))
        try:
            name = path.resolve().relative_to(ROOT.parent)
        except ValueError:
            name = path
        for line, word in words:
            print(f'FAIL {name}:{line} filler word "{word}": cut it or give the specific claim')
        failed += bool(words)
    if failed:
        print(f'check-writing: {failed} file(s) failed. Cut the filler words '
              '(claude/AGENTS.md "Writing for humans").', file=sys.stderr)
        return 1
    print(f'check-writing: no filler words in {len(files)} file(s)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
