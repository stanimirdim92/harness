#!/usr/bin/env python3
"""Group tracked ticket documents and update live links. Preview by default.

Run from a clean project checkout. Pass --apply to make unstaged changes.
Historical commit:path references and review evidence retain their original paths.
"""
import argparse
import os
from pathlib import Path
import re
import subprocess


KEY = re.compile(r'([A-Z][A-Z0-9]*-\d+)[.-]')
LINK = re.compile(r'(?<=\]\()([^()\s#?:]+)(?=[)#])')


def git_files(*args):
    output = subprocess.run(['git', *args], stdout=subprocess.PIPE)
    if output.returncode and not (args[0] == 'grep' and output.returncode == 1):
        output.check_returncode()
    return {Path(os.fsdecode(name)) for name in output.stdout.split(b'\0') if name}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    root = subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip()
    os.chdir(root)
    tracked = git_files('ls-files', '-z')
    moves = {}
    for path in sorted(tracked):
        match = KEY.match(path.name)
        if match and path.parent.as_posix() in ('docs/tasks', 'docs/specs', 'docs/reviews'):
            target = Path('docs/tickets') / match[1] / path.name
            if target.exists() or target.is_symlink() or target in moves.values():
                raise SystemExit(f'Destination collision: {target}')
            moves[path] = target
    print(f'{len(moves)} files across {len({p.parent for p in moves.values()})} ticket folders.')
    if not moves or not args.apply:
        return
    if subprocess.check_output(['git', 'status', '--porcelain']):
        raise SystemExit('Apply in a clean checkout so the migration can be reviewed in isolation.')

    names = sorted(map(str, moves), key=len, reverse=True)
    references = re.compile(r'(?<![\w/-])(?:' + '|'.join(map(re.escape, names)) + r')(?![\w-]|\.[\w-])')
    files = git_files('grep', '-IlzE', r'docs/(tasks|specs|reviews)/|\]\(', '--')
    edits = {}
    for path in sorted(files):
        if path.is_symlink() or path.suffix == '.sarif':
            continue
        raw = path.read_bytes()
        content = raw.decode('utf-8', errors='surrogateescape')
        def current_reference(match):
            # A revision-qualified blob name must still resolve in that revision.
            if re.search(r'(?:[\w./~^{}-]+|<[^>]+>):$', content[max(0, match.start() - 160):match.start()]):
                return match[0]
            return str(moves[Path(match[0])])

        def relative_link(match):
            url = match[0]
            if url.startswith('/') or url.startswith('docs/'):
                return url
            destination = Path(os.path.normpath(path.parent / url))
            if destination not in tracked or (path not in moves and destination not in moves):
                return url
            return os.path.relpath(moves.get(destination, destination), moves.get(path, path).parent)

        updated = references.sub(current_reference, content)
        if path.suffix.lower() == '.md':
            updated = LINK.sub(relative_link, updated)
        if path == Path('.ai/repo-map.md'):
            updated = updated.replace('`docs/tasks/` — Per-ticket plans and open-work notes',
                                      '`docs/tickets/<KEY>/` — Ticket intake, spec, plan, tasks, open items and reviews')
        if updated != content:
            edits[path] = updated.encode('utf-8', errors='surrogateescape')
    for source, target in moves.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        source.rename(target)
    for path, data in edits.items():
        moves.get(path, path).write_bytes(data)


if __name__ == '__main__':
    main()
