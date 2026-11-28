#!/usr/bin/env python3
"""Which changed files sit on a path that always needs a person? (ADR 0096)

Some files are expensive to get wrong however small the change: CI and deploy
workflows, migrations, auth and permission code, billing, installers, `.env*`.
A project lists them under an "## Always a person" heading in its REVIEW.md,
one glob per bullet in backticks. This script reads that list from the base
branch (never from the change itself, ADR 0094), including any REVIEW.md in a
directory the change touches, whose globs are relative to that directory, and
prints the changed files that match.

/test then always verifies, /review runs every specialist, and /release tells the user
plainly to read those files.

Usage:
    always-person.py --base origin/main            # changed files: base...HEAD
    always-person.py --base origin/main --json

Exit: 0 no match (or no list) · 1 at least one match · 2 usage or git error.
"""
import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import PurePosixPath

HEADING = re.compile(r'^##\s+Always a person\s*$', re.I | re.M)
GLOB = re.compile(r'^\s*[-*]\s+`([^`]+)`', re.M)


def git(*args):
    out = subprocess.run(['git', *args], capture_output=True, text=True)
    return out.returncode, out.stdout


def globs_in(text, directory='', heading=HEADING):
    """The globs under the heading ("Always a person"), rooted at directory."""
    m = heading.search(text)
    if not m:
        return []
    section = text[m.end():]
    nxt = re.search(r'^#{1,2}\s', section, re.M)
    section = section[:nxt.start()] if nxt else section
    prefix = f'{directory}/' if directory else ''
    return [prefix + g.strip().lstrip('/') for g in GLOB.findall(section)]


def review_globs(base, changed, heading=HEADING):
    """The globs under heading in every base-branch REVIEW.md the change sits under.

    The change set is base...HEAD (from the merge base); the rules come from
    the base ref itself, so a rule added to base after branching still applies.
    """
    dirs = {''} | {str(p) for f in changed for p in PurePosixPath(f).parents if str(p) != '.'}
    globs = []
    for d in sorted(dirs):
        rc, text = git('show', f'{base}:{d + "/" if d else ""}REVIEW.md')
        if rc == 0:
            globs += globs_in(text, d, heading)
    return globs


def matches(path, glob):
    """fnmatch, plus `dir/**` matching everything under dir."""
    if glob.endswith('/**') and path.startswith(glob[:-2]):
        return True
    return fnmatch.fnmatch(path, glob)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--base', required=True)
    parser.add_argument('--since', help='inspect only repairs since this reviewed ancestor; rules still come from --base')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    # --no-renames: a move lists both paths, so a protected file moved out of
    # its directory still matches there. -z keeps odd file names unquoted.
    revision = f'{args.base}...HEAD'
    if args.since:
        if git('merge-base', '--is-ancestor', args.since, 'HEAD')[0]:
            print('always-person: reviewed commit must be an ancestor of HEAD', file=sys.stderr)
            return 2
        revision = f'{args.since}..HEAD'
    rc, out = git('diff', '--name-only', '--no-renames', '-z', revision)
    if rc:
        print(f'always-person: cannot diff {args.base}...HEAD', file=sys.stderr)
        return 2
    changed = [p for p in out.split('\0') if p]

    globs = review_globs(args.base, changed)

    hits = {f: [g for g in globs if matches(f, g)] for f in changed}
    hits = {f: g for f, g in hits.items() if g}
    if args.json:
        print(json.dumps({'globs': globs, 'matches': hits}, indent=2))
    elif not globs:
        print('Always a person: no list in REVIEW.md on the base branch.')
    elif not hits:
        print(f'Always a person: none of {len(changed)} changed file(s) match.')
    else:
        print(f'Always a person: {len(hits)} file(s) need a person to read them:')
        for f, g in sorted(hits.items()):
            print(f'  {f}   (matches {", ".join(g)})')
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main())
