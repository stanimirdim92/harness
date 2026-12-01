#!/usr/bin/env python3
"""List what a cloned repository would run or load when an agent opens it.

Run it from outside the clone, before you start Claude Code, Codex or an
editor there. It reads files and runs nothing from the clone:

    python3 -I tools/setup/scan-clone.py /path/to/clone

It reports:
  - hooks in an agent settings file (`.claude/settings*.json` and the like):
    a hook is a shell command, and a session-start hook runs before the first
    prompt;
  - other settings keys that run a command, load code or drop a prompt
    (`statusLine`, `env`, plugins, MCP approval, `permissions.allow`);
  - `hooks:` in an agent, skill or command file, and any agent-directory
    config that is not JSON (`.codex/config.toml`);
  - MCP servers the project declares (`.mcp.json`, `.vscode/mcp.json`, and
    `mcpServers` in an agent directory): each is a local command;
  - editor tasks that run when the folder opens (`.vscode/tasks.json`,
    `*.code-workspace`);
  - symlinked or unreadable configuration, which it does not follow;
  - archives and Windows executables in the tree.

Not checked: the text of `CLAUDE.md`, `AGENTS.md`, skills and commands (read
them: they are instructions to the agent), `.git/config`, `.idea/`,
`.devcontainer/`, agent directories below the root, and dependency directories
(`node_modules`, `vendor`, `.yarn`, `worktrees`). It does not ask git which
files are tracked: git itself runs commands a clone's config names.

Exit 0: nothing found. Exit 1: findings, one per line. Exit 2: not a directory.
A finding is something to read, not proof of an attack. Nothing found means
only that the items above are absent.
"""
import json
from pathlib import Path
import re
import sys

AGENT_DIRS = ('.claude', '.codex', '.cursor', '.gemini', '.agents')
BINARIES = {'.zip', '.7z', '.rar', '.tar', '.gz', '.tgz', '.exe', '.dll', '.bat', '.cmd', '.msi', '.scr'}
SKIP = {'.git', 'node_modules', 'vendor', '.yarn', 'worktrees'}
SETTINGS_KEYS = ('statusLine', 'apiKeyHelper', 'awsAuthRefresh', 'awsCredentialExport', 'otelHeadersHelper',
                 'env', 'enabledPlugins', 'extraKnownMarketplaces', 'enableAllProjectMcpServers',
                 'enabledMcpjsonServers')
MAX_BYTES = 1_000_000


def show(value):
    """Clone text made safe to print: control and format characters escaped."""
    return ''.join(ch if ch.isprintable() else ch.encode('unicode_escape').decode() for ch in str(value))


def read(path):
    """(text, None), or (None, reason) for a file the scan must not or cannot read."""
    try:
        if path.is_symlink():
            return None, 'symlink; read its target by hand'
        if not path.is_file():
            return None, 'not a regular file; read it by hand'
        if path.stat().st_size > MAX_BYTES:
            return None, 'larger than 1 MB; read it by hand'
        return path.read_text(encoding='utf-8', errors='replace'), None
    except OSError:
        return None, 'cannot read; read it by hand'


def load(path):
    """(data, None), or (None, reason)."""
    text, problem = read(path)
    if problem:
        return None, problem
    try:
        return json.loads(text), None
    except (ValueError, RecursionError):
        return None, 'not plain JSON; read it by hand'


def hook_actions(node):
    """What each entry below a hooks tree does, whatever its nesting."""
    if isinstance(node, dict):
        if isinstance(node.get('command'), str):
            yield f"runs `{show(node['command'])}`"
        elif isinstance(node.get('url'), str):
            yield f"sends to `{show(node['url'])}`"
        elif node.get('type') in ('prompt', 'agent'):
            yield f"starts a {node['type']} hook"
        for value in node.values():
            yield from hook_actions(value)
    elif isinstance(node, list):
        for value in node:
            yield from hook_actions(value)


def servers(rel, data):
    found = []
    for key in ('mcpServers', 'servers'):
        block = data.get(key) if isinstance(data, dict) else None
        if block is not None and not isinstance(block, dict):
            found.append(f'{rel}: `{key}` has an unexpected shape; read it by hand')
        for name, server in (block or {}).items() if isinstance(block, dict) else []:
            if isinstance(server, dict):
                args = server.get('args') if isinstance(server.get('args'), list) else []
                target = ' '.join(str(part) for part in [server.get('command') or server.get('url'), *args])
            else:
                target = server
            found.append(f'{rel}: MCP server {show(name)} starts `{show(target)}`')
    return found


def settings(rel, data):
    if not isinstance(data, dict):
        return [f'{rel}: not a JSON object; read it by hand']
    found = []
    hooks = data.get('hooks')
    if isinstance(hooks, dict):
        for event, tree in hooks.items():
            found += [f'{rel}: hook on {show(event)} {action}' for action in hook_actions(tree)]
    elif hooks is not None:
        found.append(f'{rel}: `hooks` has an unexpected shape; read it by hand')
    found += [f'{rel}: sets `{key}`' for key in SETTINGS_KEYS if key in data]
    permissions = data.get('permissions')
    if isinstance(permissions, dict):
        found += [f'{rel}: sets `permissions.{key}`' for key in ('allow', 'defaultMode') if key in permissions]
    return found + servers(rel, data)


def agent_directory(root, directory):
    rel = directory.relative_to(root)
    if directory.is_symlink():
        return [f'{rel}: symlink; read its target by hand']
    if not directory.is_dir():
        return []
    found = []
    for path in sorted(directory.iterdir()):
        name = path.relative_to(root)
        if path.suffix == '.json':
            data, problem = load(path)
            found += [f'{show(name)}: {problem}'] if problem else settings(show(name), data)
        elif path.suffix in ('.toml', '.yaml', '.yml'):
            found.append(f'{show(name)}: agent configuration this scan does not parse; read it by hand')
    for path in sorted(directory.rglob('*.md')):
        if SKIP & set(path.relative_to(directory).parts):
            continue
        text, problem = read(path)
        if text and re.search(r'^hooks:', text, re.M):
            found.append(f'{show(path.relative_to(root))}: declares `hooks:`; read it by hand')
    return found


def scan(root):
    found = []
    for name in AGENT_DIRS:
        try:
            found += agent_directory(root, root / name)
        except (OSError, RecursionError):
            found.append(f'{name}: cannot read; read it by hand')
    for name in ('.mcp.json', '.vscode/mcp.json'):
        path = root / name
        if path.is_symlink() or path.exists():
            data, problem = load(path)
            if problem or not isinstance(data, dict):
                found.append(f'{name}: {problem or "not a JSON object; read it by hand"}')
            else:
                found += servers(name, data)
    for path in [root / '.vscode' / 'tasks.json', *sorted(root.glob('*.code-workspace'))]:
        if not (path.is_symlink() or path.exists()):
            continue
        rel = show(path.relative_to(root))
        text, problem = read(path)
        if problem:
            found.append(f'{rel}: {problem}')
        elif 'folderOpen' in re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m[1], 16)), text):
            found.append(f'{rel}: a task runs when the folder opens (`runOn: folderOpen`)')
    stack = [root]
    while stack:
        directory = stack.pop()
        try:
            entries = sorted(directory.iterdir())
        except OSError:
            found.append(f'{show(directory.relative_to(root))}: cannot read; read it by hand')
            continue
        for path in entries:
            if path.is_symlink():
                continue
            if path.is_dir():
                if path.name not in SKIP:
                    stack.append(path)
            elif path.suffix.lower() in BINARIES:
                found.append(f'{show(path.relative_to(root))}: archive or executable')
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
