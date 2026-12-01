#!/usr/bin/env python3
"""List what a cloned repository would run or load when an agent opens it.

Run it from outside the clone, before you start Claude Code, Codex or an
editor there. It reads files and runs nothing from the clone:

    python3 -I tools/setup/scan-clone.py /path/to/clone

It reports:
  - hooks in an agent settings file (`.claude/settings*.json` and the like):
    a hook is a shell command, and a session-start hook runs before the first
    prompt;
  - MCP servers the project declares (`.mcp.json`): each is a local command;
  - editor tasks that run when the folder opens (`.vscode/tasks.json`);
  - archives and Windows executables in the tree. It does not ask git which
    files are tracked: git itself runs commands a clone's config names.

Exit 0: nothing found. Exit 1: findings, one per line. Exit 2: not a directory.
A finding is something to read, not proof of an attack.
"""
import json
from pathlib import Path
import sys

AGENT_DIRS = ('.claude', '.codex', '.cursor', '.gemini', '.agents')
BINARIES = {'.zip', '.7z', '.rar', '.tar', '.gz', '.tgz', '.exe', '.dll', '.bat', '.cmd', '.msi', '.scr'}
SKIP = {'.git', 'node_modules', 'vendor', '.yarn', 'worktrees'}


def load(path):
    try:
        return json.loads(path.read_text(encoding='utf-8', errors='replace'))
    except ValueError:
        return None


def commands(node):
    """Every `command` string below a hooks tree, whatever its nesting."""
    if isinstance(node, dict):
        if isinstance(node.get('command'), str):
            yield node['command']
        for value in node.values():
            yield from commands(value)
    elif isinstance(node, list):
        for value in node:
            yield from commands(value)


def scan(root):
    found = []
    for name in AGENT_DIRS:
        for path in sorted((root / name).glob('*.json')) if (root / name).is_dir() else []:
            data = load(path)
            rel = path.relative_to(root)
            if data is None:
                found.append(f'{rel}: not plain JSON; read it by hand')
            elif isinstance(data, dict):
                for event, tree in (data.get('hooks') or {}).items() if isinstance(data.get('hooks'), dict) else []:
                    found += [f'{rel}: hook on {event} runs `{c}`' for c in commands(tree)]
    mcp = root / '.mcp.json'
    data = load(mcp) if mcp.is_file() else {}
    if data is None:
        found.append('.mcp.json: not plain JSON; read it by hand')
    for name, server in ((data or {}).get('mcpServers') or {}).items():
        target = server.get('command') or server.get('url') if isinstance(server, dict) else server
        found.append(f'.mcp.json: MCP server {name} starts `{target}`')
    tasks = root / '.vscode' / 'tasks.json'
    if tasks.is_file() and 'folderOpen' in tasks.read_text(encoding='utf-8', errors='replace'):
        found.append('.vscode/tasks.json: a task runs when the folder opens (`runOn: folderOpen`)')
    stack = [root]
    while stack:
        for path in sorted(stack.pop().iterdir()):
            if path.is_symlink():
                continue
            if path.is_dir():
                if path.name not in SKIP:
                    stack.append(path)
            elif path.suffix.lower() in BINARIES:
                found.append(f'{path.relative_to(root)}: archive or executable')
    return found


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or not Path(args[0]).is_dir():
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        print('usage: scan-clone.py /path/to/clone', file=sys.stderr)
        return 2
    found = scan(Path(args[0]).resolve())
    for line in found:
        print(line)
    print(f'scan-clone: {len(found)} finding(s)' if found else 'scan-clone: nothing found')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
