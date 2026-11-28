#!/usr/bin/env python3
"""Save or read a stage report local to the current Git worktree and branch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def git(*args):
    return subprocess.check_output(['git', *args], text=True).rstrip('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['save', 'read'])
    parser.add_argument('ticket', help='ticket key or the agreed target name')
    parser.add_argument('stage', choices=['build', 'test', 'review', 'release'])
    args = parser.parse_args()
    root = git('rev-parse', '--show-toplevel')
    branch = git('branch', '--show-current')
    namespace = json.dumps([root, branch, args.ticket], ensure_ascii=True).encode()
    directory = (Path(git('rev-parse', '--absolute-git-dir')) / 'harness-handoffs'
                 / hashlib.sha256(namespace).hexdigest())
    path = directory / (args.stage + '.json')
    head = git('rev-parse', 'HEAD')
    if args.action == 'read':
        if not path.is_file():
            sys.exit(f'No {args.stage} handoff for {args.ticket} in this worktree and branch.')
        record = json.loads(path.read_text())
        if record['saved_head'] != head:
            print(f"HEAD changed since save ({record['saved_head']} -> {head}). "
                  "Reconcile the intervening changes before using this report.", file=sys.stderr)
        sys.stdout.write(record['report'])
        return

    report = sys.stdin.read()
    if not report.strip():
        sys.exit('Empty stage report.')
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=directory, delete=False) as stream:
            temp = Path(stream.name)
            json.dump({'saved_head': head, 'report': report}, stream)
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
