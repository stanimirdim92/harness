#!/usr/bin/env python3
"""Guard the persona frontmatter and settings that carry the harness's enforcement.

Every guarantee in docs/adr/0055 lives in a YAML block or a settings key, and
nothing checked that the block still says what the ADR claims:

- Reviewers are read-only **by tool grant**, not by instruction. A persona that
  loses its `tools:` line inherits everything, including `Agent` and `Bash` --
  the exact hole 0055 closed. A reviewer that gains `Write`/`Edit`/`Bash` is
  read-only in prose only.
- The writing personas carry the three agent-scoped hooks (`block-agent-push.sh`,
  `require-commit-trailers.sh`, `require-handoff-report.sh`). Delete a `hooks:` block by accident and the
  push denial, the trailer rule and the handoff gate silently stop existing; tools/tests/test-hooks.sh
  and tools/tests/test-handoff-hook.sh still pass, because the hooks themselves are
  fine -- nobody is calling them.
- The spawn-depth, agent-teams and fork pins in settings.json are single lines
  whose absence restores a default that undoes the design (0055 follow-up).

This is a shape check on the declarations, not a behavioral test: it proves the
frontmatter still says what the ADR says, not that the runtime honours it.
Same reasoning as 0049 -- a guardrail nothing tests is a guardrail nobody has
checked.

Exit 0 when clean, 1 on any violation.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAUDE = ROOT / 'claude'
AGENTS = CLAUDE / 'agents'
SETTINGS = CLAUDE / 'settings.json'

# Personas that may write. They keep Bash; the hooks are what bound them, and
# 0058 keeps verifier isolation structural and makes concurrent executor
# isolation an explicit dispatch choice; sequential executors reuse the ticket.
WRITERS = {'executor', 'test-engineer', 'figma-executor', 'figma-test-engineer'}
WRITER_HOOKS = ('block-agent-push.sh', 'require-commit-trailers.sh', 'require-handoff-report.sh')

# Models are tiered by role (0056), and pinned rather than floating for the
# reason 0002 gives: delegation should target a version deliberately chosen, not
# whatever `opus` resolves to after the next release. The session itself runs
# the high tier, so the stages that live in it -- /build, /review, /test, /release
# -- inherit it without each declaring a model. The session may also run
# `opus` or `fable` (owner's decisions, 2026-12-01); persona version pins
# remain strict.
OPUS = 'opus[1m]'
SONNET = 'claude-sonnet-5-6'
SESSION_MODELS = (OPUS, 'opus', 'claude-opus-5-6', 'fable')

REVIEWERS = {'code-reviewer', 'blind-reviewer', 'security-auditor',
             'distributed-systems-reviewer', 'spec-reviewer', 'plan-reviewer'}
SONNET_PERSONAS = {'repo-recon', 'executor', 'test-engineer', 'figma-executor', 'figma-test-engineer'}

# A subagent has no tool search, so every MCP tool its `tools:` grants loads in
# full on every call: all 40 Figma tools are about 37k tokens. Only a figma-*
# copy grants them, and /build and /test pick it when the task links a Figma
# design. Each copy is its base persona plus FIGMA_TOOLS, nothing else
# (adr/0118). FIGMA_TOOLS is the read-only design-to-code set, not the
# wildcard: no copy writes to Figma, so the write, Code Connect, shader and
# Weave tools would only cost tokens. The same server reaches a session under
# two names: the claude.ai connector and the figma plugin. A session may have
# only one connected, so each copy grants the set under both; a subagent loads
# only the tools of servers that are connected.
FIGMA_VARIANTS = {'figma-executor': 'executor', 'figma-test-engineer': 'test-engineer'}
FIGMA_SERVERS = ('mcp__claude_ai_Figma__', 'mcp__plugin_figma_figma__')
FIGMA_TOOLS = [server + t for server in FIGMA_SERVERS for t in (
    'create_session', 'get_design_context', 'get_metadata', 'get_screenshot',
    'get_variable_defs', 'download_assets', 'get_code_connect_map',
    'search_design_system', 'get_libraries', 'whoami')]
REVIEWER_EFFORT = 'high'
CREDENTIAL_FILES = {'~/.ssh', '~/.aws', '~/.config/gh', '~/.git-credentials'}
# Project secrets (adr/0159). `.env.testing` stays readable: tests need it.
PROJECT_SECRETS = {'Read(**/.env)', 'Read(**/*.pem)', 'Read(**/*.key)'}
PUBLISH_ASK = {'Bash(git push:*)', 'Bash(gh pr create:*)', 'Bash(gh pr merge:*)', 'Bash(gh release:*)'}
SESSION_EFFORT = 'medium'

# Personas that must never mutate anything. 0055: "reviewers read-only by tool
# grant". Bash counts as a write tool here -- a reviewer with a shell can commit.
READ_ONLY = REVIEWERS | {'repo-recon'}
MUTATING_TOOLS = {'Write', 'Edit', 'NotebookEdit', 'Bash'}
RECON_WRITE_HOOK = 'limit-recon-write.sh'

# Tools that would let a persona dispatch or talk to another one. Depth is
# pinned to 1 in settings, but an explicit grant is a second way in.
DISPATCH_TOOLS = {'Agent', 'Task', 'SendMessage'}

# Claude Code silently ignores a frontmatter key it does not know, so a typo
# (`maxturns`, `isolaton`) quietly drops a gate. This is the documented field
# set (https://code.claude.com/docs/en/sub-agents, adr/0125).
KNOWN_FIELDS = {
    'name', 'description', 'tools', 'disallowedTools', 'model', 'permissionMode',
    'maxTurns', 'autoCompactWindow', 'skills', 'mcpServers', 'hooks', 'memory',
    'background', 'omitClaudeMd', 'effort', 'isolation', 'color', 'initialPrompt',
    'experimental',
}

REQUIRED_SETTINGS = {
    'CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH': '1',
    'CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS': '0',
    'CLAUDE_CODE_FORK_SUBAGENT': '0',
}


def frontmatter(text):
    """Return the text between the opening and closing --- fences, or None."""
    match = re.match(r'\A---\n(.*?)\n---\n', text, re.DOTALL)
    return match.group(1) if match else None


def scalar(block, key):
    """Value of a top-level `key: value` line, or None. Not a YAML parser: the
    checks below need flat scalars and one list, and adding PyYAML to make CI
    read five keys is not worth the dependency."""
    match = re.search(rf'^{re.escape(key)}:[ \t]*(.*)$', block, re.MULTILINE)
    if not match:
        return None
    return match.group(1).strip().strip('"\'') or None


def tool_list(block):
    """Tools declared on the `tools:` line. None when the line is absent --
    which is the finding, since an absent line inherits every tool."""
    raw = scalar(block, 'tools')
    if raw is None:
        return None
    return re.findall(r'[^,\s()]+(?:\([^()]*\))?', raw)


def check_agent(name, text):
    """Violations for one persona file. Pure function of its text, so the
    fixture tests can call it without writing files."""
    problems = []
    block = frontmatter(text)
    if block is None:
        return [f'{name}: no YAML frontmatter']

    for key in re.findall(r'^([^\s#][^:]*):', block, re.MULTILINE):
        if key not in KNOWN_FIELDS:
            problems.append(f'{name}: unknown frontmatter field {key!r} -- Claude Code ignores it silently (adr/0125)')

    for event, matcher in re.findall(r'^  (\w+):\n    - matcher: (.+)$', block, re.MULTILINE):
        problems += [f'{name}: {p}' for p in matcher_problems(event, matcher.strip().strip('"'))]

    if scalar(block, 'name') != name:
        problems.append(f'{name}: frontmatter name is {scalar(block, "name")!r}, expected {name!r}')
    if not scalar(block, 'description'):
        problems.append(f'{name}: no description (it is what routes dispatch)')
    model = scalar(block, 'model')
    if not model:
        problems.append(f'{name}: no model')
    else:
        expected = SONNET if name in SONNET_PERSONAS else OPUS
        if model != expected:
            problems.append(f'{name}: model is {model!r}, expected {expected!r} (adr/0056)')

    tools = tool_list(block)
    if tools is None:
        problems.append(f'{name}: no explicit `tools:` -- inherits every tool, including Agent and Bash (adr/0055)')
    else:
        granted_dispatch = sorted(t for t in tools if t.split('(', 1)[0] in DISPATCH_TOOLS)
        if granted_dispatch:
            problems.append(f'{name}: grants {", ".join(granted_dispatch)} -- personas never dispatch personas (adr/0055)')
        if name in READ_ONLY:
            mutating = sorted(MUTATING_TOOLS.intersection(t.split('(', 1)[0] for t in tools))
            # repo-recon writes its own report file; the hook limits Write to it.
            if name == 'repo-recon' and mutating == ['Write'] and RECON_WRITE_HOOK in block:
                mutating = []
            if mutating:
                problems.append(f'{name}: read-only persona grants {", ".join(mutating)}')

    # Opus 5.5 defaults to `medium`, which the session now runs (adr/0066).
    # Reviewers keep `high`: the review is where depth pays, and it runs once.
    if name in REVIEWERS and scalar(block, 'effort') != REVIEWER_EFFORT:
        problems.append(f'{name}: effort is {scalar(block, "effort")!r}, expected {REVIEWER_EFFORT!r} (adr/0066)')

    if name in READ_ONLY and not scalar(block, 'maxTurns'):
        problems.append(f'{name}: no maxTurns -- read-only personas are capped (adr/0055)')

    base = FIGMA_VARIANTS.get(name, name)
    if name in FIGMA_VARIANTS.values() and any(t.startswith(FIGMA_SERVERS) for t in tools or []):
        problems.append(f'{name}: grants Figma tools -- they load in full on every call; only figma-{name} grants them (adr/0118)')

    if name in WRITERS:
        for hook in WRITER_HOOKS:
            if hook not in block:
                problems.append(f'{name}: frontmatter does not reference {hook} -- the gate is not attached (adr/0055)')
        if base == 'test-engineer' and scalar(block, 'isolation') != 'worktree':
            problems.append(f'{name}: no `isolation: worktree` -- verifier checkout isolation is required (adr/0058)')
        browser = any(t.startswith('mcp__chrome-devtools') for t in tools or [])
        if base == 'test-engineer' and not browser:
            problems.append(f'{name}: no mcp__chrome-devtools__* -- real-browser checks route here (adr/0070)')
        if base == 'executor' and browser:
            problems.append(f'{name}: grants browser tools -- browser checks belong to test-engineer (adr/0070)')
        if base == 'executor' and scalar(block, 'isolation') is not None:
            problems.append(f'{name}: isolation belongs to concurrent dispatch; sequential executors inherit the ticket checkout (adr/0058)')

    return problems


def check_variant(name, text, base_text):
    """Violations for a figma-* copy against its base persona: the same body
    and the same frontmatter except name, description and the Figma tools."""
    problems = []
    block, base_block = frontmatter(text), frontmatter(base_text)
    if block is None or base_block is None:
        return [f'{name}: frontmatter missing in the variant or its base']
    tools, base_tools = tool_list(block) or [], tool_list(base_block) or []
    if tools != base_tools + FIGMA_TOOLS:
        problems.append(f'{name}: tools must be the base persona\'s tools plus {", ".join(FIGMA_TOOLS)} (adr/0118)')
    rest = lambda b: [l for l in b.splitlines() if not re.match(r'(name|description|tools):', l)]
    if rest(block) != rest(base_block):
        problems.append(f'{name}: frontmatter differs from {FIGMA_VARIANTS[name]} beyond name, description and tools (adr/0118)')
    if text.split('\n---\n', 1)[1] != base_text.split('\n---\n', 1)[1]:
        problems.append(f'{name}: body differs from {FIGMA_VARIANTS[name]}.md -- edit both, or copy the base body (adr/0118)')
    return problems


def check_settings(text):
    problems = []
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return [f'settings.json: invalid JSON -- {exc}']

    env = data.get('env', {})
    for key, expected in REQUIRED_SETTINGS.items():
        actual = env.get(key)
        if actual is None:
            problems.append(f'settings.json: {key} is unset -- the default undoes adr/0055')
        elif str(actual) != expected:
            problems.append(f'settings.json: {key} is {actual!r}, expected {expected!r}')

    # `isolation: worktree` branches from the DEFAULT BRANCH unless baseRef is
    # "head". Executors work on in-progress branches, so the default would hand
    # each one a checkout without the ticket branch or the earlier workstream
    # commits -- silently, since the worktree is created successfully (adr/0056).
    if data.get('worktree', {}).get('baseRef') != 'head':
        problems.append('settings.json: worktree.baseRef is not "head" -- writer worktrees would branch from the default branch and lose in-progress work (adr/0056)')

    # The OS sandbox is off (adr/0085), so the Read denials are what keeps the
    # credential files out of a file read. They do not stop a shell command.
    deny = set(data.get('permissions', {}).get('deny', []))
    for path in sorted(CREDENTIAL_FILES):
        if not {f'Read({path})', f'Read({path}/**)'} & deny:
            problems.append(f'settings.json: permissions.deny has no Read({path}) rule -- the credential file can be read (adr/0085)')
        if f'Bash(*{path}*)' not in deny:
            problems.append(f'settings.json: permissions.deny has no Bash(*{path}*) rule -- a shell command can print it (adr/0086)')
    for rule in sorted(PROJECT_SECRETS - deny):
        problems.append(f'settings.json: permissions.deny has no {rule} rule -- a project secret can be read (adr/0159)')
    if any('.env.testing' in rule or rule in ('Read(**/.env*)', 'Read(**/.env.*)') for rule in deny):
        problems.append('settings.json: a deny rule covers .env.testing -- tests read it (adr/0159)')
    allow = set(data.get('permissions', {}).get('allow', []))
    for rule in sorted(PUBLISH_ASK & allow):
        problems.append(f'settings.json: {rule} is in permissions.allow -- publishing must ask (adr/0086)')
    if 'Bash(echo:*)' in allow:
        problems.append('settings.json: Bash(echo:*) is allowed -- `echo $TOKEN` would run unasked (adr/0086)')
    if data.get('enableAllProjectMcpServers') is True:
        problems.append('settings.json: enableAllProjectMcpServers is true -- a cloned repo\'s .mcp.json runs unasked (adr/0086)')
    if 'enableAllProjectMcpServers' in (data.get('permissions') or {}):
        problems.append('settings.json: permissions.enableAllProjectMcpServers is ignored -- the key is read only at the top level (adr/0086)')

    if data.get('effortLevel') != SESSION_EFFORT:
        problems.append(f'settings.json: effortLevel is {data.get("effortLevel")!r}, expected {SESSION_EFFORT!r} -- Opus 5.5 at medium matches Opus 5 at high (adr/0066)')

    if data.get('model') not in SESSION_MODELS:
        problems.append(f'settings.json: model is {data.get("model")!r}, expected one of {SESSION_MODELS!r} -- the session tier the main-session stages inherit (adr/0056, 0059)')

    hooks = json.dumps(data.get('hooks', {}))
    for hook in ('block-destructive-bash.sh', 'warn-force-push.sh'):
        if hook not in hooks:
            problems.append(f'settings.json: global PreToolUse does not run {hook}')
    problems += [f'settings.json: {p}' for p in hook_problems(data.get('hooks', {}))]

    return problems


# A matcher that is a list, or names a tool that does not exist (tool names are
# case-sensitive), makes the hook match nothing -- the guard is silently off.
# A list under PreToolUse stops every hook in the file from loading.
TOOL_EVENTS = {'PreToolUse', 'PostToolUse', 'PostToolUseFailure', 'PermissionRequest', 'PermissionDenied'}
KNOWN_TOOLS = {'Bash', 'Edit', 'Write', 'MultiEdit', 'Read', 'Grep', 'Glob', 'Agent', 'Task',
               'WebFetch', 'WebSearch', 'NotebookEdit', 'LSP', 'Skill', 'Monitor', 'PowerShell'}
SESSION_SOURCES = {'startup', 'resume', 'clear', 'compact'}


def matcher_problems(event, matcher):
    if not isinstance(matcher, str):
        return [f'{event} matcher {matcher!r} is not a string -- the hook matches nothing']
    if event == 'SessionStart':
        known = SESSION_SOURCES
    elif event in TOOL_EVENTS:
        known = KNOWN_TOOLS
    else:
        return []
    return [f'{event} matcher names unknown {token!r} -- the hook never fires (names are case-sensitive)'
            for token in matcher.split('|') if token and token != '*'
            and token not in known and not token.startswith('mcp__')]


def hook_problems(hooks):
    """Matcher shape for every hook group, and onFailure: block on every
    PreToolUse guard, so a guard that cannot run blocks instead of allowing
    (adr/0087)."""
    problems = []
    for event, groups in hooks.items():
        for group in groups:
            if 'matcher' in group:
                problems += matcher_problems(event, group['matcher'])
            if event != 'PreToolUse':
                continue
            for hook in group.get('hooks', []):
                if hook.get('type') == 'command' and hook.get('onFailure') != 'block':
                    problems.append(f'PreToolUse hook {hook.get("command", "?")} lacks onFailure: block -- a crashed guard would allow (adr/0087)')
    return problems


def main():
    problems = []
    checked = 0

    if not AGENTS.is_dir():
        print(f'validate-frontmatter: no agents directory at {AGENTS}', file=sys.stderr)
        return 1

    print('Checking persona frontmatter and settings pins...\n')

    for path in sorted(AGENTS.glob('*.md')):
        found = check_agent(path.stem, path.read_text())
        if path.stem in FIGMA_VARIANTS:
            found += check_variant(path.stem, path.read_text(),
                                   (AGENTS / f'{FIGMA_VARIANTS[path.stem]}.md').read_text())
        checked += 1
        print(f'  {"FAIL" if found else "ok  "} {path.relative_to(ROOT)}')
        problems += found

    found = check_settings(SETTINGS.read_text())
    checked += 1
    print(f'  {"FAIL" if found else "ok  "} {SETTINGS.relative_to(ROOT)}')
    problems += found

    known = WRITERS | READ_ONLY
    present = {p.stem for p in AGENTS.glob('*.md')}
    for missing in sorted(known - present):
        problems.append(f'{missing}: persona named in this check no longer exists -- update the check or restore it')

    print()
    if problems:
        for problem in problems:
            print(f'  {problem}')
        print(f'\n{checked} files checked -- {len(problems)} problem(s) -- FAILED')
        return 1
    print(f'{checked} files checked -- 0 problems -- PASSED')
    return 0


if __name__ == '__main__':
    sys.exit(main())
