#!/usr/bin/env python3
"""Generate docs/harness-map.html from the harness's own sources.

The map used to be drawn by hand and stamped with a commit. It went stale
within weeks (six personas when there were seven, Sonnet 5 after the 5.5
upgrade, nineteen skills after one was dropped) while still reading as
authoritative. Every fact on the page now comes from a file that owns it:

    personas      claude/agents/*.md frontmatter
    pipeline      claude/commands/*.md frontmatter + delegated reviewer rules
    boot          claude/AGENTS.md rules, settings.json pins
    enforcement   settings.json hooks + agent-scoped hooks, hook headers
    references    claude/references/**.md first heading
    skills        claude/skills/*/SKILL.md + Codex openai.yaml policy
    self-tests    .github/workflows/ci.yml steps and their comments
    run tools     tools/run/* header comments
    records       docs/adr/*.md

The output is deterministic: no timestamps, no commit ids, sorted inputs.
`--check` exits 1 when the committed page differs from a fresh render, which
is how CI keeps it current (docs/adr/0069).

    python3 tools/checks/harness-map.py           # rewrite docs/harness-map.html
    python3 tools/checks/harness-map.py --check   # fail if it is stale
"""
import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
CLAUDE = ROOT / 'claude'
CODEX = ROOT / 'codex'
OUT = ROOT / 'docs/harness-map.html'
SOURCE_URL = 'https://github.com/stanimirdim92/harness/blob/main/'

# The gate order is design, not data: no file states it as a list. Intake is
# a skill, so its description comes from the skill file.
PIPELINE = ['intake', 'spec', 'plan', 'build', 'test', 'review', 'release']
HUMAN_GATE_AFTER = {'spec': 'approve spec', 'plan': 'approve plan', 'release': 'act on verdict'}
# These files own dispatch decisions delegated by the commands.
PERSONA_REFERENCES = {
    'spec': 'spec-review-gate.md',
    'plan': 'plan-review-gate.md',
    'review': 'reviewer-triggers.md',
}
# Reviewers that are scripts running another vendor's model, not agent files.
# A command that names the script shows the reviewer with its personas.
EXTERNAL_REVIEWERS = {'cross-model-review.sh': ('cross-model (Codex)', 'Read-only, an OpenAI model through the Codex CLI')}
# Where a stage sends the ticket back: (from, to, label, file, text). The text
# must still appear in that file (whitespace-normalized), or the page fails to
# build, so a route that is removed cannot stay on the map.
LOOPS = [
    ('spec', 'intake', 'missing, blocked, or changed intake', 'commands/spec.md', 'a changed source goes back to `intake`'),
    ('plan', 'spec', 'SPEC CONFLICT', 'commands/plan.md', 'SPEC CONFLICT'),
    ('build', 'spec', 'SPEC CONFLICT', 'commands/build.md', 'route it to the human toward `/spec`'),
    ('build', 'plan', 'plan defect', 'commands/build.md', 'routes toward `/plan`'),
    ('test', 'build', 'VERIFY FAIL: fix the code', 'commands/test.md', 'a production fix returns to `/build`'),
    ('test', 'spec', 'the spec does not settle it', 'commands/test.md', 'spec does not settle routes to `/spec`'),
    ('test', 'plan', 'plan defect', 'commands/test.md', 'a plan defect to `/plan`'),
    ('review', 'build', 'review findings or a base conflict', 'commands/review.md', 'The next command is `/build <TICKET> base merge`'),
    ('review', 'test', 'missing or stale verification', 'commands/chain.md', 'REVIEW BLOCKED for a missing or stale VERIFY → `/test`'),
    ('release', 'build', 'NO-GO: route the repair by risk', 'commands/release.md', 'A production fix returns to `/build`'),
    ('release', 'test', 'missing requirement evidence', 'commands/chain.md', 'NO-GO for missing requirement evidence → the `/build` or `/test` it names'),
    ('release', 'spec', 'withdraw a requirement', 'commands/release.md',
     'withdrawn from the spec through `/spec` with re-approval'),
]
# What the owner does at a stage with no approval gate. HUMAN_GATE_AFTER
# holds the approvals; together they fill the Owner lane of the swimlanes.
OWNER_AT = {'intake': 'answers the grilling'}
ROUND_CAP_NOTE = 'Before a fifth review round, the owner must select a repair or change the design (ADR 0169).'
# What each stage leaves behind. Artifact paths are the ones
# validate-artifact-paths.py guards; the gate words are the commands' own.
STAGE_OUTPUT = {
    'intake': 'docs/tickets/[TICKET]/[TICKET]-intake.md',
    'spec': 'docs/tickets/[TICKET]/[TICKET]-SPEC.md',
    'plan': 'docs/tickets/[TICKET]/[TICKET]-plan.md, with tasks in -todo.md or the project tracker',
    'build': 'local commits, task Status: Done',
    'review': 'findings: BLOCKER / REQUIRED / ADVISORY',
    'test': 'VERIFY PASS, VERIFY NOT REQUIRED, VERIFY FAIL, or VERIFY BLOCKED',
    'release': 'GO, NO-GO, or SHIP BLOCKED',
}
STAGE_INPUT = {
    'intake': 'Ticket or request and its linked sources',
    'spec': 'Ready intake for Jira or any target with a saved intake',
    'plan': 'Approved, committed spec with stable requirement IDs',
    'build': 'Approved plan, task packets, and a ticket checkout',
    'test': 'BUILD handoff and matching candidate',
    'review': 'Candidate with applicable BUILD and VERIFY evidence',
    'release': 'Current candidate and matching REVIEW handoff',
}
INTAKE_SKILL = 'intake'
RUN = ROOT / 'tools/run'


def stage_name(name):
    return 'Intake' if name == 'intake' else f'/{name}'



def no_dash(text):
    """Prose from the sources without its dashes; the page sets no dash in copy. A pair
    of dashes around an aside becomes parentheses, a single dash a colon. Text inside
    backticks is a literal and stays as written."""
    def plain(part):
        part = re.sub(r' (?:—|--) ([^.;:!?()]+?) (?:—|--) ', r' (\1) ', part)
        return re.sub(r' (?:—|--) ', ': ', part)
    return ''.join(part if i % 2 else plain(part) for i, part in enumerate(text.split('`')))


def e(text):
    """Escape for HTML, then render `code` spans the way the sources mean them."""
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(no_dash(str(text))))


def literal(text):
    """A string an agent types or greps for, shown whole as code."""
    return '<code>' + html.escape(str(text).replace('`', '')) + '</code>'


def read(path):
    return path.read_text(encoding='utf-8')


def rel(path):
    return path.relative_to(ROOT).as_posix()


def frontmatter(text):
    """Top-level `key: value` pairs, folded scalars joined, plus the raw block."""
    if not text.startswith('---'):
        return {}, ''
    block = text.split('---', 2)[1]
    lines = block.splitlines()
    data = {}
    for i, line in enumerate(lines):
        m = re.match(r'^([A-Za-z_][\w-]*):\s*(.*)$', line)
        if not m:
            continue
        key, value = m.group(1), m.group(2).strip()
        if value in {'>', '>-', '|', '|-', ''}:
            cont = []
            for nxt in lines[i + 1:]:
                if nxt.startswith((' ', '\t')):
                    cont.append(nxt.strip())
                else:
                    break
            value = ' '.join(cont)
        elif value.startswith('"'):
            value = json.loads(value)
        elif value.startswith("'"):
            value = value[1:-1].replace("''", "'")
        data[key] = ' '.join(value.split())
    return data, block


def agent_hooks(block):
    """[(event, script)] declared in an agent's frontmatter `hooks:` key."""
    found, event, inside = [], None, False
    for line in block.splitlines():
        if re.match(r'^hooks:\s*$', line):
            inside = True
            continue
        if inside and re.match(r'^\S', line):
            inside = False
        if not inside:
            continue
        m = re.match(r'^  ([A-Za-z]+):\s*$', line)
        if m:
            event = m.group(1)
        m = re.search(r'hooks/([\w.-]+\.sh)', line)
        if m and event:
            found.append((event, m.group(1)))
    return found


def personas():
    rows = []
    for path in sorted((CLAUDE / 'agents').glob('*.md')):
        data, block = frontmatter(read(path))
        tools = re.findall(r'[^,\s()]+(?:\([^()]*\))?', data.get('tools', ''))
        skills = re.findall(r'^\s+-\s+([\w-]+)\s*$', re.split(r'\n\S', block.split('skills:', 1)[1], maxsplit=1)[0],
                            re.M) if re.search(r'^skills:', block, re.M) else []
        rows.append({
            'name': data.get('name', path.stem),
            'description': data.get('description', ''),
            'tools': tools,
            'writer': bool({'Edit', 'Write', 'Bash'} & set(tools)),
            'model': data.get('model', 'not set'),
            'effort': data.get('effort', ''),
            'maxTurns': data.get('maxTurns', 'not set'),
            'isolation': data.get('isolation', ''),
            'hooks': agent_hooks(block),
            'skills': skills,
        })
    return rows


def commands(persona_names):
    out = {}
    for path in sorted((CLAUDE / 'commands').glob('*.md')):
        text = read(path)
        data, _ = frontmatter(text)
        reference = PERSONA_REFERENCES.get(path.stem)
        if reference:
            text += '\n' + read(CLAUDE / 'references' / reference)
        named = sorted({n for n in persona_names if f'`{n}`' in text})
        named += [label for script, (label, _) in EXTERNAL_REVIEWERS.items() if script in text]
        out[path.stem] = {'description': no_dash(data.get('description', '')), 'model': data.get('model', ''),
                          'personas': named, 'path': rel(path)}
    path = CLAUDE / 'skills' / INTAKE_SKILL / 'SKILL.md'
    data, _ = frontmatter(read(path))
    # The card shows the first sentence that names `/spec`.
    sentences = re.split(r'(?<=[.!?])\s', data.get('description', '').strip())
    desc = next((x for x in sentences if '/spec' in x), sentences[0]).rstrip('.')
    out['intake'] = {'description': desc, 'model': data.get('model', ''),
                     'personas': [], 'path': rel(path)}
    return out


def agents_rules():
    rules = []
    text = read(CLAUDE / 'AGENTS.md')
    for m in re.finditer(r'^## (\d+)\. (.+)$', text, re.M):
        body = text[m.end():].split('\n## ', 1)[0]
        lead = re.search(r'^\*\*(.+?)\*\*\s*$', body, re.M)
        catches = re.search(r'\*Catches: (.+?)\*', body)
        rules.append((m.group(2), lead.group(1) if lead else '', catches.group(1) if catches else ''))
    sections = re.findall(r'^## ([^\d].+)$', text, re.M)
    return rules, [s for s in sections if s != 'Rules']


def hook_summary(script):
    """The first sentence of a hook's header comment that is not its 'X hook (...)' label."""
    lines = []
    for line in read(CLAUDE / 'hooks' / script).splitlines()[1:]:
        if not line.startswith('#'):
            break
        line = line[1:].strip()
        if not line:
            if lines:
                break
            continue
        lines.append(line)
    sentences = re.split(r'(?<=[.!?])\s+', ' '.join(lines))
    if sentences and re.search(r'\bhook \(|^\w+ hook\b', sentences[0]):
        sentences = sentences[1:]
    summary = sentences[0] if sentences else ''
    return summary if len(summary) <= 200 else summary[:197].rstrip() + '…'


def hook_tests(script):
    return sorted(rel(p) for p in (ROOT / 'tools/tests').glob('test-*') if p.is_file() and script in read(p))


def hooks(settings, persona_rows):
    rows = []
    for event, groups in sorted(settings.get('hooks', {}).items()):
        for group in groups:
            for hook in group.get('hooks', []):
                m = re.search(r'hooks/([\w.-]+\.sh)', hook.get('command', ''))
                if m:
                    rows.append((m.group(1), event, group.get('matcher', '—'), 'every session'))
    scoped = {}
    for p in persona_rows:
        for event, script in p['hooks']:
            scoped.setdefault((script, event), []).append(p['name'])
    for (script, event), names in sorted(scoped.items()):
        rows.append((script, 'SubagentStop' if event == 'Stop' else event, 'Bash' if event == 'PreToolUse' else '—',
                     ', '.join(names) + ' (frontmatter)'))
    return [(s, ev, mt, scope, hook_summary(s), hook_tests(s)) for s, ev, mt, scope in rows]


def references():
    rows = []
    for path in sorted((CLAUDE / 'references').rglob('*.md')):
        title = re.search(r'^# (.+)$', read(path), re.M)
        rows.append((path.relative_to(CLAUDE / 'references').as_posix(), title.group(1) if title else ''))
    return rows


def skills():
    rows = []
    # Tracked skills only: a skill fetched into a gitignored folder (Figma's)
    # exists on one machine and not in CI, and would make the page stale.
    tracked = set(subprocess.run(['git', '-C', str(ROOT), 'ls-files', 'claude/skills'],
                                 capture_output=True, text=True).stdout.split())
    for path in sorted((CLAUDE / 'skills').glob('*/SKILL.md')):
        if rel(path) not in tracked:
            continue
        name = path.parent.name
        data, _ = frontmatter(read(path))
        policy = CODEX / 'skills' / name / 'agents/openai.yaml'
        explicit = policy.is_file() and re.search(r'allow_implicit_invocation:\s*false', read(policy))
        rows.append((name, data.get('description', ''), bool(explicit)))
    return rows


def ci_steps():
    """[(name, commands, comment)] from the workflow, without a YAML dependency."""
    steps, comment, current, in_run = [], [], None, False
    for line in read(ROOT / '.github/workflows/ci.yml').splitlines():
        stripped = line.strip()
        m = re.match(r'^\s+- name:\s*(.+)$', line)
        if m:
            current = {'name': m.group(1), 'run': [], 'dir': '', 'comment': ' '.join(comment)}
            steps.append(current)
            comment, in_run = [], False
            continue
        if re.match(r'^\s+- uses:', line):
            current, comment, in_run = None, [], False
            continue
        if stripped.startswith('#'):
            if line.startswith('      #'):
                comment.append(stripped.lstrip('#').strip())
            continue
        if current is None:
            continue
        m = re.match(r'^\s+working-directory:\s*(.+)$', line)
        if m:
            current['dir'] = m.group(1)
            continue
        m = re.match(r'^\s+run:\s*(.*)$', line)
        if m:
            in_run = m.group(1) in {'|', '>'}
            if not in_run:
                current['run'].append(m.group(1))
            continue
        if in_run and line.startswith('          '):
            current['run'].append(stripped)
    return [(s['name'], [f"cd {s['dir']} && {r}" if s['dir'] else r for r in s['run']], s['comment'])
            for s in steps]


def runners():
    """[(script, what it does, exit codes, tests)] from the docstrings under tools/run and ci.yml."""
    tests = {Path(r.split()[-1]).name for _, runs, _ in ci_steps() for r in runs if '/tests/test-' in r}
    rows = []
    for path in sorted(RUN.glob('*.py')) + sorted(RUN.glob('*.sh')):
        text = read(path)
        first = re.search(r'"{3}(.+)', text) or re.search(r'^# (.+(?:\n# \S.*)*)', text, re.M)
        exits = re.search(r'^Exit:\s*(.+?\.)\s*(?:\n[A-Z]|\n\n|\n"{3}|\Z)', text, re.M | re.S)
        tested = sorted(t for t in tests if t.split('.')[0] == f'test-{path.stem}')
        rows.append((path.name, first_sentence(' '.join(first.group(1).replace('\n# ', ' ').split()).split(': ')[0]) if first else '',
                     ' '.join(exits.group(1).split()) if exits else 'none', tested))
    return rows


def helper_scripts():
    """[(name, path, what it does)] for the tracked scripts the skills ship."""
    tracked = subprocess.run(['git', '-C', str(ROOT), 'ls-files', 'claude/skills/*/scripts/*'],
                             capture_output=True, text=True).stdout.split()
    rows = []
    for path in sorted(tracked):
        if not path.endswith(('.py', '.sh')):
            continue
        text = read(ROOT / path)
        doc = re.search(r'"{3}(.+?)(?:\n\n|"{3})', text, re.S) or re.search(r'^# (.+(?:\n# \S.*)*)', text, re.M)
        what = ' '.join(doc.group(1).replace('\n# ', ' ').split()) if doc else ''
        rows.append((Path(path).name, path, first_sentence(what)))
    return rows


def users(cmds, persona_rows):
    """{label: text} of every command, persona and reference, to find what names a file or skill."""
    found = {f'/{n}': read(ROOT / c['path']) for n, c in sorted(cmds.items()) if n != 'intake'}
    found['intake'] = read(CLAUDE / 'skills' / INTAKE_SKILL / 'SKILL.md')
    found.update({p['name']: read(CLAUDE / 'agents' / f"{p['name']}.md") for p in persona_rows})
    found.update({path.relative_to(CLAUDE / 'references').as_posix(): read(path)
                  for path in sorted((CLAUDE / 'references').rglob('*.md'))})
    return found


def named_by(token, texts, own=None):
    return [label for label, text in texts.items() if token in text and label != own]


def tool_badges(tools):
    """Built-in tools by name; MCP tools as one badge per server, its tools in the tooltip."""
    plain = [f'<span class="badge">{e(t)}</span>' for t in tools if not t.startswith('mcp__')]
    servers = {}
    for t in tools:
        if t.startswith('mcp__'):
            server, _, tool = t[5:].partition('__')
            server = server.replace('claude_ai_', '').replace('plugin_figma_', '').lower()
            servers.setdefault(server, set()).add(tool)
    mcp = [f'<span class="badge write" title="{e(", ".join(sorted(t)))}">{e(s)} MCP, '
           + ('all tools' if '*' in t else f'{len(t)} tools') + '</span>' for s, t in sorted(servers.items())]
    return ' '.join(plain + mcp)


def adrs():
    rows = []
    for path in sorted((ROOT / 'docs/adr').glob('[0-9][0-9][0-9][0-9]-*.md')):
        title = re.search(r'^# (.+)$', read(path), re.M)
        rows.append((path.name[:4], title.group(1) if title else path.stem, rel(path)))
    return rows


def first_sentence(text, limit=180):
    """The first sentence of a description, for rows that cannot hold a paragraph."""
    sentence = re.split(r'(?<=[.!?])\s', text.strip(), maxsplit=1)[0]
    return sentence if len(sentence) <= limit else sentence[:limit - 1].rstrip() + '…'


def persona_label(name, writers):
    external = {label: title for label, title in EXTERNAL_REVIEWERS.values()}
    access = 'Can change files' if name in writers else external.get(name, 'Read-only')
    return f'<span class="persona{" write" if name in writers else ""}" title="{access}">{e(name)}</span>'


def source_link(path, label):
    """Link to an existing repository file from any host or standalone preview."""
    if not (ROOT / path).is_file():
        raise SystemExit(f'harness-map: linked source file not found: {path}')
    return f'<a href="{SOURCE_URL}{quote(path)}" target="_blank" rel="noopener">{e(label)}</a>'


def stage_link(name):
    return f'<a href="#stage-{name}">{e(stage_name(name))}</a>'


def pipeline(cmds, writers):
    names = [name for name in PIPELINE if name in cmds]
    stations, panels, decisions = [], [], []
    for name in names:
        command = cmds[name]
        title = stage_name(name)
        decision = HUMAN_GATE_AFTER.get(name)
        station = (f'<span class="station-label">{e(title)}</span>'
                   '<span class="station-dot" aria-hidden="true"></span>')
        if decision:
            station += f'<span class="station-gate"><i aria-hidden="true"></i>{e(decision)}</span>'
            decisions.append(f'<li><i aria-hidden="true"></i>{stage_link(name)}<span>{e(decision.capitalize())}</span></li>')
        stations.append(
            f'<li><a href="#stage-{name}" class="station" id="tab-{name}">{station}</a></li>'
        )

        who = ' '.join(persona_label(p, writers) for p in command['personas']) or '<span>The current session</span>'
        routes = [f'<li>{stage_link(target)} <span>{e(label)}</span></li>'
                  for origin, target, label, *_ in LOOPS if origin == name and target in cmds]
        panels.append(
            f'<article class="stage-panel" id="stage-{name}">'
            f'<header><h3>{e(title)}</h3>{source_link(command["path"], "Open source ↗")}</header>'
            f'<p>{e(command["description"])}</p>'
            + ('<p class="stage-exception">Exempt changes receive <code>VERIFY NOT REQUIRED</code>. '
               f'{source_link("claude/references/verification-triggers.md", "See when verification is required")}.</p>'
               if name == 'test' else '')
            + '<dl class="stage-facts">'
            f'<div><dt>Input</dt><dd>{e(STAGE_INPUT[name])}</dd></div>'
            f'<div><dt>Output</dt><dd>{literal(STAGE_OUTPUT[name])}</dd></div>'
            f'<div><dt>Personas</dt><dd class="people">{who}</dd></div>'
            + (f'<div><dt>Checks</dt><dd class="people">{" ".join(f"<span class=badge>{e(x)}</span>" for x in command.get("scripts", []))}</dd></div>'
               if command.get('scripts') else '')
            + (f'<div><dt>Skills</dt><dd class="people">{" ".join(f"<span class=badge>{e(x)}</span>" for x in command.get("skills", []))}</dd></div>'
               if command.get('skills') else '')
            + (f'<div><dt>Decision</dt><dd>{e(decision.capitalize())}</dd></div>' if decision else '')
            + '</dl>'
            + (f'<div class="stage-returns"><h4>Can return to</h4><ul>{"".join(routes)}</ul></div>' if routes else '')
            + '</article>'
        )

    routes = ''.join(
        f'<li><span class="route">{stage_link(origin)} <span aria-label="returns to">→</span> {stage_link(target)}</span>'
        f'<span>{e(label)}</span></li>'
        for origin, target, label, *_ in LOOPS if origin in cmds and target in cmds
    )
    chain = cmds.get('chain')
    chain_info = (
        '<p class="chain-info">'
        f'{source_link(chain["path"], "/chain")} starts from a ready intake or resumes from saved handoffs. '
        'It follows eligible repair routes until the release verdict or an owner decision. '
        f'{source_link("docs/workflows/chain.md", "Chain workflow ↗")}</p>'
    ) if chain else ''
    return (
        '<div class="route-board"><header><h2>Ticket pipeline</h2>'
        '<button type="button" class="all-stages" aria-pressed="false" aria-controls="stage-panels">Show all stages</button>'
        '</header>'
        f'<ol class="stations" aria-label="Pipeline stages" style="--station-count:{len(names)}">{"".join(stations)}</ol>'
        + chain_info + '</div>'
        '<div class="workflow-details">'
        f'<div class="stage-panels" id="stage-panels">{"".join(panels)}</div>'
        '<aside class="workflow-guide" aria-label="Pipeline decisions and return paths">'
        '<h3>Decision points</h3>'
        f'<ul class="decisions">{"".join(decisions)}</ul>'
        '<p>In <code>/chain</code>, spec and plan can auto-approve when their gates pass and no owner decision remains. '
        'After <code>GO</code>, the owner decides whether to push or merge.</p>'
        f'<details id="return-paths"><summary>Return paths</summary><ul class="route-list">{routes}</ul>'
        f'<p>{e(ROUND_CAP_NOTE)}</p></details></aside></div>'
    )


# The harness's shared vocabulary. Each entry names the file that defines it
# and the exact text that must still appear there; render() fails when it does
# not, so a renamed marker cannot leave this page describing the old one.
# The task, decision and checkpoint ids come from plan-quality-gates.md §3.
CONVENTIONS = [
    ('Ids', '`ws-<name>`', 'A workstream in the plan, e.g. `ws-main`', '/plan', 'references/templates/plan.md', 'ws-'),
    ('Ids', '`SEC-#`', 'A security finding', 'security-auditor', 'agents/security-auditor.md', 'SEC-'),
    ('Ids', '`DIST-#`', 'A retries, ordering or concurrency finding', 'distributed-systems-reviewer', 'agents/distributed-systems-reviewer.md', 'DIST-'),
    ('Ids', '`BLIND-#`', 'A finding from the review that never saw the goal', 'blind-reviewer', 'agents/blind-reviewer.md', 'BLIND-'),
    ('Ids', '`NNNN-title.md`', 'An architecture decision, 4-digit, never renumbered', 'you', 'skills/adr-recording/SKILL.md', 'NNNN'),
    ('Ids', '`~~T003~~ superseded by T007`', 'A dropped task keeps its id; the next one takes a new number', '/plan', 'references/plan-quality-gates.md', 'superseded by'),
    ('Ids', 'marked withdrawn', 'A withdrawn requirement keeps its id', '/spec', 'references/spec-quality-gates.md', 'marked withdrawn'),
    ('Fixed forms', '`### Requirement: REQ-001 — Title`', 'One requirement, followed by a `Source:` line', '/spec', 'references/templates/spec.md', '### Requirement: REQ-'),
    ('Fixed forms', '`#### Scenario: Name`', 'One case, written as GIVEN / WHEN / THEN', '/spec', 'references/templates/spec.md', '#### Scenario:'),
    ('Fixed forms', '`**Files/areas likely touched:**`', 'The places a task changes; plan recall reads this list', '/plan', 'references/templates/task.md', '**Files/areas likely touched:**'),
    ('Fixed forms', '`**Change-surface search:**`', 'The search that finds every consumer; /build reruns it', '/plan', 'references/templates/task.md', '**Change-surface search:**'),
    ('Fixed forms', '`path` — unchanged — reason', 'A place checked and deliberately left alone', '/plan', 'references/templates/task.md', 'unchanged — '),
    ('Fixed forms', '`MUST` / `SHOULD` / `MAY`', 'RFC 2119 obligation in a requirement; a SHOULD names its exception, a MAY needs no evidence', '/spec', 'skills/spec-driven-development/SKILL.md', 'RFC 2119'),
    ('Fixed forms', '`When <trigger>, the <system> MUST <response>.`', 'A requirement statement in an EARS pattern: ubiquitous, While, When, Where, If … then, or combined', '/spec', 'references/templates/spec.md', 'EARS pattern'),
    ('Fixed forms', '`Refs: LD-442` / `Task: T002`', 'Git trailers ending a ticket commit; `recall.py --trailer-only` reads `Refs:`', 'executor', 'skills/executor-development-discipline/SKILL.md', '### Ticket trailers'),
    ('Fixed forms', '`<type>[scope]: <description>`', 'Commit subject when the repository has no convention of its own', 'executor', 'skills/executor-development-discipline/SKILL.md', 'use Conventional Commits'),
    ('Fixed forms', '`path.md` §Section, `test-engineer` §6', 'A reference to a section; CI fails when the heading is gone', 'every file', '../tools/checks/check-references.py', 'NAMED = re.compile'),
    ('Fixed forms', 'One instruction per sentence, 20 words or fewer', 'Prose a person reads: active voice, one word for one thing, steps in a list, result first; `check-writing.py` measures ADR sentences and flags filler words', 'every stage', 'AGENTS.md', 'ASD-STE100'),
    ('Fixed forms', '`file:line`', 'How evidence and findings point at code', 'reviewers', 'agents/blind-reviewer.md', 'file:line'),
    ('Status words', 'Draft / Approved / Needs reapproval / Superseded', 'Spec header; only a human sets Approved', '/spec', 'references/spec-quality-gates.md', 'Needs reapproval'),
    ('Status words', 'New / Modify / Remove / Rename / Bugfix', 'Spec `Change kind`', '/spec', 'references/templates/spec.md', 'Change kind:'),
    ('Status words', 'Pending / Done', 'Task status in the todo; flipped to Done in the commit that finishes it', 'executor', 'references/templates/task.md', '**Status:** Pending'),
    ('Status words', 'BUILD COMPLETE / BUILD BLOCKED', 'The /build result', '/build', 'commands/build.md', 'BUILD COMPLETE'),
    ('Status words', 'VERIFY PASS / NOT REQUIRED / FAIL / BLOCKED', 'The /test result', '/test', 'commands/test.md', 'VERIFY BLOCKED'),
    ('Status words', 'BLOCKER / REQUIRED / ADVISORY', 'How serious a review finding is: the reviewer sets it, /release decides on it', 'reviewers', 'references/findings.md', '## Dispositions'),
    ('Status words', 'killed / survived', 'A mutation probe: a surviving mutant is a missing test', 'test-engineer', 'agents/test-engineer.md', 'has survived'),
    ('Status words', 'Weakened tests: none found / Not verified', 'The /review result of the weakened-test guard', '/review', 'commands/review.md', 'Weakened tests: none found'),
    ('Status words', 'GO / NO-GO / SHIP BLOCKED', 'The /release decision', '/release', 'commands/release.md', 'SHIP BLOCKED'),
    ('Status words', 'Open / Mitigated / Fixed — <check>', 'A failure row in the observation log; Fixed names the check that catches it', 'you', '../docs/observation-log.md', 'Fixed — <check>'),
    ('Flags', '`OPEN QUESTION:` block', 'A choice that is yours; the spec cannot be approved while one remains', '/spec', 'skills/spec-driven-development/SKILL.md', 'OPEN QUESTION:'),
    ('Flags', '`SPEC CONFLICT`', 'The spec promises what the code or plan cannot deliver; back to /spec', '/plan, /build', 'commands/plan.md', 'SPEC CONFLICT'),
    ('Flags', 'Not surveyed', 'Not looked at, so not known', 'repo-recon, /spec', 'references/repository-precedent.md', 'Not surveyed'),
    ('Flags', 'No precedent found for', 'Looked at; the repository gives no guidance', 'repo-recon, /spec', 'references/repository-precedent.md', 'No precedent found for'),
    ('Flags', 'Not verified', 'A check that did not run; never read as "works"', 'personas', 'agents/code-reviewer.md', 'Not verified'),
    ('Flags', '`Needs real-browser check: REQ-x — …`', 'Browser behavior the executor cannot prove; /test does it', 'executor', 'commands/build.md', 'Needs real-browser check'),
    ('Flags', '`Handoff:`', 'The last line of a stage, naming the next one', 'each stage', 'references/templates/plan.md', 'Handoff:'),
    ('Paths', '`docs/tickets/[TICKET]/[TICKET]-SPEC.md`', 'The one spec per ticket; any other spelling fails CI', '/spec', 'references/templates/plan.md', 'docs/tickets/[TICKET]/[TICKET]-SPEC.md'),
    ('Paths', '`docs/tickets/[TICKET]/[TICKET]-plan.md`, `-todo.md`', 'The plan and its task packets', '/plan', 'references/templates/plan.md', 'docs/tickets/[TICKET]/[TICKET]-'),
    ('Paths', '`docs/tickets/<TICKET>/<TICKET>.sarif`', 'The review findings as SARIF 2.1.0, one file per ticket; disposition decides the level (error / warning / note)', '/review', 'commands/review.md', 'docs/tickets/<TICKET>/<TICKET>.sarif'),
]
# Where a convention comes from, when it is an outside standard rather than
# the harness's own; keyed by the marker shown in CONVENTIONS.
ORIGIN = {
    '`NNNN-title.md`': 'Nygard ADRs, MADR-style numbering',
    '`### Requirement: REQ-001 — Title`': 'OpenSpec (ADR 0040)',
    '`#### Scenario: Name`': 'Gherkin / BDD, via OpenSpec',
    '`MUST` / `SHOULD` / `MAY`': 'RFC 2119, RFC 8174',
    '`When <trigger>, the <system> MUST <response>.`': 'EARS (Mavin et al., 2009)',
    '`Refs: LD-442` / `Task: T002`': 'git trailers',
    '`<type>[scope]: <description>`': 'Conventional Commits 1.0',
    'One instruction per sentence, 20 words or fewer': 'ASD-STE100 (its rules, not its dictionary)',
    '`file:line`': 'GNU error-message format',
    '`docs/tickets/<TICKET>/<TICKET>.sarif`': 'SARIF 2.1.0 (OASIS)',
    'killed / survived': 'Mutation testing',
}
# Seen in the target projects' history, not defined by any harness file.
OBSERVED = [
    ('`feat(area): … (LD-442 T002)`', 'Commit subject: conventional type, then ticket and task id. Older history; `recall.py --subject-only` reads it. New commits use the `Refs:` trailer.'),
    ('`(LD-442 review R-04)`', 'Review fix commits numbered by the review run; no reviewer file defines `R-##`.'),
]


def id_table():
    """Rows of plan-quality-gates.md §3, the owner table for REQ, DEC, TD, T and CP."""
    text = read(CLAUDE / 'references/plan-quality-gates.md')
    section = text.split('## 3.', 1)[1].split('\n## ', 1)[0]
    rows = []
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 4 and cells[0].startswith('`') and cells[0] != '`Id`':
            rows.append(cells)
    if not rows:
        raise SystemExit('harness-map: plan-quality-gates.md §3 id table not found')
    return rows


def model_tier(model):
    """The model family a pin names, for a lane label."""
    for family in ('opus', 'sonnet', 'haiku', 'fable'):
        if family in model.lower():
            return family.capitalize()
    return model


def swimlanes(cmds, persona_rows, hook_rows):
    """One row per actor, one column per stage: who acts where, on which model."""
    stages = [n for n in PIPELINE if n in cmds]
    by_name = {p['name']: p for p in persona_rows}
    externals = {label: title for label, title in EXTERNAL_REVIEWERS.values()}
    order = []
    for n in stages:
        order += [p for p in cmds[n]['personas'] if p not in order]
    owner = {**OWNER_AT, **HUMAN_GATE_AFTER}
    dispatch = sorted(h[0][:-3] for h in hook_rows if 'Agent' in h[2] or 'Task' in h[2])

    def act(text, css, title=''):
        return f'<span class="act {css}"' + (f' title="{e(title)}"' if title else '') + f'>{text}</span>'

    rows = [[('Owner<span class="sub">decides at the gates</span>', ''),
             *[act(e(owner[n]), 'owner') if n in owner else '' for n in stages]],
            ['Session<span class="sub">runs the command, hands over</span>',
             *[act(e(STAGE_OUTPUT[n].replace('docs/tickets/[TICKET]/[TICKET]', 'TICKET')), 'session') for n in stages]]]
    for name in order:
        p = by_name.get(name)
        if p:
            model, writer, desc = model_tier(p['model']), p['writer'], first_sentence(p['description'], 140)
            link = source_link(f'claude/agents/{name}.md', name)
        else:
            model, writer, desc, link = 'Codex', False, externals.get(name, ''), e(name)
        sub = f'{model}, ' + ('can change files' if writer else 'read-only')
        rows.append([f'{link}<span class="sub">{e(sub)}</span>',
                     *[act(e(name), f'{model.lower()}{" write" if writer else ""}', desc)
                       if name in cmds[n]['personas'] else '' for n in stages]])
    rows.append(['Sends back to<span class="sub">routes to an earlier stage</span>',
                 *[''.join(act(f'<b>{e(stage_name(to))}</b> {e(label)}', 'back')
                           for origin, to, label, *_ in LOOPS if origin == n and to in cmds) for n in stages]])
    rows.append([f'Dispatch guards<span class="sub">{e(", ".join(dispatch))}</span>',
                 *[act(f'{len(dispatch)} checks on each dispatch', 'guard') if cmds[n]['personas'] else ''
                   for n in stages]])
    return (f'<section id="swimlanes"><h2>Swimlanes</h2><p class="summary">Who acts at each stage, '
            'on which model, and where each stage can send the ticket back.</p>'
            + table(['Actor', *[stage_name(n) for n in stages]], rows, 'lanes') + '</section>')


def loops():
    """LOOPS, each checked against the command that defines the route."""
    def flat(text):
        return ' '.join(text.split())

    missing = [f'{src}: {needle!r}' for _, _, _, src, needle in LOOPS
               if flat(needle) not in flat(read((CLAUDE / src).resolve()))]
    missing += [f'unknown stage in LOOPS: {a} -> {b}' for a, b, *_ in LOOPS if a not in PIPELINE or b not in PIPELINE]
    if missing:
        raise SystemExit('harness-map: routes back no longer found in their source:\n  ' + '\n  '.join(missing))


def conventions():
    """CONVENTIONS, each checked against the file that defines it."""
    missing = [f'{src}: {needle!r}' for _, _, _, _, src, needle in CONVENTIONS
               if needle not in read((CLAUDE / src).resolve())]
    missing += [f'ORIGIN key not in CONVENTIONS: {k}' for k in ORIGIN if k not in {c[1] for c in CONVENTIONS}]
    if missing:
        raise SystemExit('harness-map: conventions no longer found in their source:\n  ' + '\n  '.join(missing))
    return CONVENTIONS


LIFECYCLE = [('SessionStart', None, 'Session starts'),
             ('PreToolUse', 'Agent|Task', 'A persona is dispatched'),
             ('PreToolUse', 'Bash', 'Any shell command'),
             ('SubagentStop', None, 'A writer tries to finish')]


def table(heads, rows, cls=''):
    """A table from plain lists. A cell is its HTML, or (HTML, css class). Every cell after the
    first carries its column name, which the phone layout prints when a row stacks."""
    out = ['<div class="tablewrap"><table' + (f' class="{cls}"' if cls else '') + '><thead><tr>'
           + ''.join(f'<th scope="col">{e(h)}</th>' for h in heads) + '</tr></thead><tbody>']
    for row in rows:
        out.append('<tr>')
        for i, cell in enumerate(row):
            body, css = cell if isinstance(cell, tuple) else (cell, '')
            tag = 'td' if i else 'th'
            attrs = f'data-label="{e(heads[i])}"' if i else 'scope="row"'
            out.append(f'<{tag} {attrs}' + (f' class="{css}"' if css else '') + f'>{body}</{tag}>')
        out.append('</tr>')
    out.append('</tbody></table></div>')
    return ''.join(out)


def inventory(items):
    """Cards of (name, title, path) or (name, title, path, note)."""
    return '<ul class="inv">' + ''.join(
        f'<li><span class="id">{source_link(item[2], item[0])}</span><span>{e(item[1])}</span>'
        + (f'<span class="sub">{e(item[3])}</span>' if len(item) > 3 and item[3] else '') + '</li>'
        for item in items
    ) + '</ul>'


def filter_box(scope, label):
    """A text filter over the rows inside #scope. Scripting shows and runs it."""
    return (f'<p class="filter"><label for="filter-{scope}">{e(label)}</label>'
            f'<input type="search" id="filter-{scope}" data-scope="{scope}" autocomplete="off">'
            '<span role="status"></span></p>')


def navigation(groups):
    return (
        '<aside class="sidebar"><a class="brand" href="#main"><span class="brand-mark" aria-hidden="true">'
        '<i></i><i></i><i></i></span>Harness</a><nav class="index" aria-label="Map sections">'
        + ''.join(f'<div class="nav-group"><p>{e(label)}</p>'
                  + ''.join(f'<a href="#{key}">{e(title)}<span>{count}</span></a>' for key, title, count in group)
                  + '</div>' for label, group in groups)
        + '</nav></aside>'
    )


def page_header(lede):
    return (
        f'<header class="page-header"><div><h1>Harness map</h1><p>{e(lede)}</p></div>'
        '<div class="header-actions"><div class="display-settings">'
        '<label for="appearance">Theme</label><select id="appearance">'
        '<option value="system">System</option><option value="light">Light</option>'
        '<option value="dark">Dark</option></select></div>'
        + source_link('README.md', 'Repository guide ↗') + '</div></header>'
    )


def render():
    settings = json.loads(read(CLAUDE / 'settings.json'))
    persona_rows = personas()
    writers = {p['name'] for p in persona_rows if p['writer']}
    cmds = commands([p['name'] for p in persona_rows])
    rules, other_sections = agents_rules()
    hook_rows = hooks(settings, persona_rows)
    ref_rows = references()
    skill_rows = skills()
    steps = ci_steps()
    adr_rows = adrs()
    templates = [r for r in ref_rows if r[0].startswith('templates/')]
    refs = [r for r in ref_rows if not r[0].startswith('templates/')]
    dispatched_by = {p['name']: [f'/{n}' for n in PIPELINE if p['name'] in cmds.get(n, {}).get('personas', [])]
                     for p in persona_rows}

    texts = users(cmds, persona_rows)
    script_rows = helper_scripts()
    for name, c in cmds.items():
        text = texts.get(f'/{name}', texts['intake'] if name == 'intake' else '')
        c['scripts'] = [s for s, _, _ in script_rows if s in text]
        c['skills'] = [k for k, _, _ in skill_rows if f'`{k}`' in text]
    script_tests = {s: sorted(t.name for t in (ROOT / 'tools/tests').glob('test-*') if t.is_file() and s in read(t))
                    for s, _, _ in script_rows}

    ids = id_table()
    conv = conventions()
    loops()
    runner_rows = runners()
    groups = [
        ('Workflow', [('pipeline', 'Pipeline', sum(name in cmds for name in PIPELINE)),
                      ('swimlanes', 'Swimlanes', sum(name in cmds for name in PIPELINE)),
                      ('runners', 'Run tools', len(runner_rows))]),
        ('Runtime', [('personas', 'Personas', len(persona_rows) + len(EXTERNAL_REVIEWERS)), ('guards', 'Guards', len(hook_rows)),
                     ('scripts', 'Scripts', len(script_rows)),
                     ('session', 'Session setup', len(rules))]),
        ('Reference', [('conventions', 'Conventions', len(ids) + len(conv)), ('skills', 'Skills', len(skill_rows)),
                       ('references', 'References', len(ref_rows)), ('ci', 'Self-tests', len(steps)),
                       ('decisions', 'Decisions', len(adr_rows))]),
    ]
    lede = 'How the Claude Code harness takes a ticket from intake to release.'

    out = ['<!doctype html>', '<html lang="en">', '<head>', '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<title>Harness Map</title>',
           f'<meta name="description" content="{html.escape(lede)}">',
           '<!-- Generated by tools/checks/harness-map.py. Do not edit by hand; CI fails when this page is stale. -->',
           '<script>try { const theme = localStorage.getItem("harness-map-appearance");'
           ' if (theme === "light" || theme === "dark") document.documentElement.dataset.theme = theme;'
           ' } catch {}</script>',
           '<link rel="preconnect" href="https://fonts.googleapis.com">'
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&display=swap">',
           '<style>\n' + read(Path(__file__).with_suffix('.css')) + '</style>',
           '</head>', '<body>', '<a class="skip" href="#main">Skip to content</a>', '<div class="layout">',
           navigation(groups), '<main id="main" tabindex="-1">', page_header(lede),
           '<ul class="glance" aria-label="At a glance">' + ''.join(
               f'<li><a href="#{key}"><b>{count}</b><span>{e(title)}</span></a></li>'
               for _, group in groups for key, title, count in group if key not in ('pipeline', 'swimlanes')) + '</ul>',
           '<section id="pipeline" class="pipeline" aria-label="Ticket pipeline">', pipeline(cmds, writers)]
    for name in sorted(n for n in cmds if n not in PIPELINE and n != 'chain'):
        command = cmds[name]
        out.append(f'<p class="note">{source_link(command["path"], f"/{name}")} {e(command["description"])}.</p>')
    out.append('</section>')
    out.append(swimlanes(cmds, persona_rows, hook_rows))

    # Run tools
    out.append('<section id="runners"><h2>Run tools</h2>'
               '<p class="summary">Optional scripts you can run during ticket work.</p>')
    out.append(table(['Script', 'Exit codes', 'Tested by'],
                     [[f'<code>{source_link(f"tools/run/{name}", name)}</code><span class="sub">{e(what)}</span>', e(exits),
                       ('<br>'.join(e(t) for t in tested) or 'none', 'tested')]
                      for name, what, exits, tested in runner_rows]))
    out.append('</section>')

    # Personas
    ordered = sorted(persona_rows, key=lambda p: (not p['writer'], p['name']))
    out.append(f'<section id="personas"><h2>Personas</h2>'
               f'<p class="summary">{len(persona_rows)} agent definitions and {len(EXTERNAL_REVIEWERS)} external '
               f'reviewer. {len(writers)} of them can change files.</p>'
               + filter_box('personas', 'Filter personas'))
    out.append('<div class="pcards">')
    for p in ordered:
        name = p['name']
        access = '<span class="badge write">writes</span>' if p['writer'] else '<span class="badge">read-only</span>'
        if p['isolation']:
            access += f' <span class="badge">{e(p["isolation"])}</span>'
        facts = [('Model', f'{e(p["model"])} <span class="sub">effort {e(p["effort"] or "not set")}, '
                           f'max turns {e(p["maxTurns"])}</span>'),
                 ('Started by', e(', '.join(dispatched_by[name]) or 'direct use')),
                 ('Tools', f'<span class="people">{tool_badges(p["tools"])}</span>'),
                 ('Skills', f'<span class="people">{" ".join(f"<span class=badge>{e(k)}</span>" for k in p["skills"])}</span>'
                            if p['skills'] else 'none preloaded'),
                 ('Hooks', ', '.join(e(s[:-3]) for _, s in p['hooks']) or 'none')]
        out.append(f'<article class="pcard"><header><h3>{source_link(f"claude/agents/{name}.md", name)}</h3>'
                   f'<span class="people">{access}</span></header>'
                   f'<p>{e(first_sentence(p["description"], 180))}</p><dl class="stage-facts">'
                   + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in facts) + '</dl></article>')
    for script, (label, title) in EXTERNAL_REVIEWERS.items():
        path = f'claude/skills/code-review-and-quality/scripts/{script}'
        used = ', '.join(f'/{n}' for n in PIPELINE if label in cmds.get(n, {}).get('personas', []))
        facts = [('Model', f'{e(title.split(", ", 1)[-1])}'), ('Started by', e(used or 'direct use')),
                 ('Runs as', f'{source_link(path, script)} <span class="sub">exit 3 when codex is not installed</span>')]
        out.append(f'<article class="pcard"><header><h3>{e(label)}</h3><span class="people">'
                   '<span class="badge">read-only</span> <span class="badge">external</span></span></header>'
                   '<p>The code-reviewer method, run by another vendor\'s model on the same packet.</p><dl class="stage-facts">'
                   + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in facts) + '</dl></article>')
    out.append('</div>')
    out.append('</section>')

    # Guards
    out.append('<section id="guards"><h2>Guards</h2>'
               '<p class="summary">Rules the host enforces, in the order they fire.</p>')
    guard_heads = ['Hook', 'Applies to', 'What it does', 'Tested by']
    def tested_by(tests):
        return ('<br>'.join(source_link(t, Path(t).name) for t in tests) or 'none', 'tested')

    placed = set()
    for event, matcher, title in LIFECYCLE:
        rows = [r for r in hook_rows if r[1] == event and (matcher is None or r[2] == matcher)]
        if not rows:
            continue
        placed.update((r[0], r[1], r[2]) for r in rows)
        out.append(f'<h3>{e(title)} <code>{e(event)}</code>' + (f' <code>{e(matcher)}</code>' if matcher else '') + '</h3>'
                   + table(guard_heads, [[(source_link(f'claude/hooks/{script}', script), 'id'),
                                          e(scope), e(summary), tested_by(tests)]
                                         for script, _, _, scope, summary, tests in rows], 'cols-guard'))
    rest = [r for r in hook_rows if (r[0], r[1], r[2]) not in placed]
    if rest:
        out.append('<h3>Other</h3>'
                   + table(guard_heads, [[(source_link(f'claude/hooks/{script}', script), 'id'),
                                          f'{e(ev)}, {e(scope)}', e(summary), tested_by(tests)]
                                         for script, ev, _, scope, summary, tests in rest], 'cols-guard'))
    out.append('</section>')

    # Scripts
    out.append(f'<section id="scripts"><h2>Scripts</h2><p class="summary">Deterministic checks the skills ship. '
               'The stages run them; a model only reads the result.</p>' + filter_box('scripts', 'Filter scripts'))
    by_skill = {}
    for name, path, what in script_rows:
        by_skill.setdefault(path.split('/')[2], []).append((name, path, what))
    for skill, rows in by_skill.items():
        out.append(f'<div class="group"><h3>{e(skill)}</h3>'
                   + table(['Script', 'Used by', 'Tested by'],
                           [[f'{source_link(path, name)}<span class="sub">{e(what)}</span>',
                             (e(', '.join(named_by(name, texts))) or 'not named by a stage', 'id'),
                             ('<br>'.join(e(t) for t in script_tests[name]) or 'none', 'tested')]
                            for name, path, what in rows], 'cols-guard') + '</div>')
    out.append('</section>')

    # Session setup
    env = settings.get('env', {})
    pins = [(k, v) for k, v in sorted(env.items()) if k.startswith('CLAUDE_CODE_')]
    sandbox = settings.get('sandbox', {})
    perms = settings.get('permissions', {})
    read_denied = [r for r in perms.get('deny', []) if r.startswith('Read(')]
    defaults = [
        ('model', settings.get('model', 'not set')),
        ('effortLevel', settings.get('effortLevel', 'not set')),
        ('advisorModel', settings.get('advisorModel', 'not set')),
        ('modelSettings', ', '.join(f'{k} → {v.get("effortLevel", v)}' if isinstance(v, dict) else f'{k} → {v}'
                                    for k, v in sorted(settings.get('modelSettings', {}).items())) or 'not set'),
        ('permissions', f'{perms.get("defaultMode", "default")}, {len(perms.get("allow", []))} allow, '
                        f'{len(perms.get("deny", []))} deny'),
        ('sandbox', f'{"on" if sandbox.get("enabled") else "off"} (adr 0085), '
                    f'{len(read_denied)} credential files denied to Read'),
        ('worktree.baseRef', settings.get('worktree', {}).get('baseRef', 'not set')),
    ]
    out.append('<section id="session"><h2>Session setup</h2>'
               '<p class="summary">What every session loads: the rules in <code>AGENTS.md</code> and the pins in '
               '<code>settings.json</code>.</p><div class="two">'
               '<div><h3>AGENTS.md rules</h3><ol class="rules">')
    for title, lead, catches in rules:
        out.append(f'<li><b>{e(title)}</b>' + (f'<span class="sub">{e(lead)}</span>' if lead else '')
                   + (f'<span class="sub">Catches: {e(catches)}</span>' if catches else '') + '</li>')
    out.append('</ol></div><div><h3>settings.json env pins</h3><dl class="kv">')
    for k, v in pins:
        out.append(f'<dt>{literal(k.replace("CLAUDE_CODE_", ""))}</dt><dd><code>{e(str(v))}</code></dd>')
    out.append('</dl><h3>settings.json defaults</h3><dl class="kv">')
    for k, v in defaults:
        out.append(f'<dt>{e(k)}</dt><dd>{e(str(v))}</dd>')
    out.append(f'</dl><p class="note">AGENTS.md also covers: {", ".join(e(s) for s in other_sections)}.</p>'
               '</div></div></section>')

    # Conventions
    out.append('<section id="conventions"><h2>Conventions</h2>'
               '<p class="summary">Identifiers, fixed formats, status values, and flags used by the pipeline.</p>'
               + filter_box('conventions', 'Filter conventions'))
    conv_heads = ['Convention', 'Means', 'Owner', 'Defined in']
    groups = {'Ids': [[(e(ident), 'id nowrap'), f'{e(meaning)} <span class="sub">in the {e(lives)}</span>',
                       (e(owner), 'id'),
                       (source_link('claude/references/plan-quality-gates.md', 'references/plan-quality-gates.md'), 'id')]
                      for ident, lives, owner, meaning in ids]}
    for grp, marker, meaning, owner, src, _ in conv:
        shown = src.replace('../docs/', 'docs/').replace('../tools/', 'tools/')
        origin = f'<span class="sub">Origin: {e(ORIGIN[marker])}</span>' if marker in ORIGIN else ''
        link = source_link(rel((CLAUDE / src).resolve()), shown)
        groups.setdefault(grp, []).append([(literal(marker), 'id'), e(meaning), (e(owner), 'id'), (link + origin, 'id')])
    notes = {'Ids': 'never renumbered; one owner each'}
    for grp, rows in groups.items():
        out.append(f'<div class="group"><h3>{e(grp)}</h3>'
                   + (f'<p class="note">{e(notes[grp])}</p>' if grp in notes else '')
                   + table(conv_heads, rows, 'cols-conv') + '</div>')
    out.append('<div class="group"><h3>Seen in project history</h3><p class="note">not defined by the harness</p>'
               + table(['Convention', 'Means'], [[(literal(marker), 'id'), e(meaning)] for marker, meaning in OBSERVED],
                       'cols-conv') + '</div>')
    out.append('</section>')

    # Skills
    explicit = [s for s in skill_rows if s[2]]
    out.append(f'<section id="skills"><h2>Skills</h2>'
               f'<p class="summary">{len(skill_rows)} skills. A stage or role loads {len(explicit)} of them by name.</p>'
               + filter_box('skills', 'Filter skills'))
    for title, group in (('Explicit', explicit), ('On match', [s for s in skill_rows if not s[2]])):
        if group:
            out.append(f'<div class="group"><h3>{title}</h3>'
                       + table(['Skill', 'What it is for', 'Loaded by'],
                               [[(source_link(f'claude/skills/{name}/SKILL.md', name), 'id'),
                                 e(first_sentence(desc, 160)),
                                 (e(', '.join(sorted({*named_by(f'`{name}`', texts),
                                                      *(p['name'] for p in persona_rows if name in p['skills'])})))
                                  or 'a matching request', 'id')] for name, desc, _ in sorted(group)])
                       + '</div>')
    out.append('</section>')

    # References
    out.append(f'<section id="references"><h2>References</h2>'
               f'<p class="summary">{len(refs)} references and {len(templates)} templates.</p>'
               + filter_box('references', 'Filter references'))
    for title, items in [('Reference files', refs), ('Templates', templates)]:
        out.append(f'<div class="group"><h3>{title}</h3>'
                   + inventory((name, heading, f'claude/references/{name}',
                                ('Used by ' + ', '.join(u)) if (u := named_by(name.split('/')[-1], texts, name)) else '')
                               for name, heading in items) + '</div>')
    out.append('</section>')

    # Self-tests: one closed disclosure per step, so the list stays short and the reason is one click away.
    out.append(f'<section id="ci"><h2>Self-tests</h2>'
               f'<p class="summary">{len(steps)} CI steps on every push to main and every pull request. Runs that '
               'spend model tokens stay manual.</p>' + filter_box('ci', 'Filter steps')
               + '<div class="steps">')
    for name, runs, comment in steps:
        out.append(f'<details><summary>{e(name)}</summary>' + (f'<p>{e(comment)}</p>' if comment else '')
                   + f'<p class="id">{"<br>".join(html.escape(r) for r in runs)}</p></details>')
    out.append('</div></section>')

    # Decisions
    out.append(f'<section id="decisions"><h2>Decisions</h2>'
               f'<p class="summary">The 20 most recent of {len(adr_rows)} architecture decisions. '
               + source_link('docs/adr/README.md', 'Full decision index ↗') + '</p>'
               + filter_box('decisions', 'Filter recent decisions')
               + inventory(adr_rows[-20:][::-1]) + '</section>')

    out.append('<footer>Generated from the harness sources. '
               + source_link('tools/checks/harness-map.py', 'Map generator ↗') + '</footer></main></div>')
    out.append('<script>\n' + read(Path(__file__).with_suffix('.js')) + '</script>')
    out.append('</body>\n</html>\n')
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--check', action='store_true', help='exit 1 if docs/harness-map.html is stale')
    args = parser.parse_args(argv)
    page = render()
    if args.check:
        current = OUT.read_text(encoding='utf-8') if OUT.is_file() else ''
        if current != page:
            print(f'{rel(OUT)} is stale: run python3 tools/checks/harness-map.py and commit the result', file=sys.stderr)
            return 1
        print(f'{rel(OUT)} is current')
        return 0
    OUT.write_text(page, encoding='utf-8')
    print(f'wrote {rel(OUT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
