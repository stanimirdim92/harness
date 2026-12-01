#!/usr/bin/env python3
"""Generate docs/STANDARDS.md: the external standards the harness uses, and how firmly.

A standard's adoption level comes from the files, never from a hand-typed column:

- Enforced: a check that fails on a violation carries a marker line
  `Standard: <name> (enforced[: scope])`.
- Recommended: a check that only warns carries `Standard: <name> (warns[: scope])`.
- Required: no marker, and a gate document cites it: `claude/AGENTS.md`,
  `claude/commands/`, `claude/agents/` or `claude/references/`.
- Referenced: no marker, and only a skill under `claude/skills/` cites it.

STANDARDS below is the only hand-kept part: each name, what kind of thing it is,
who publishes it, and the pattern that finds a citation. The check fails when a
listed standard is cited nowhere, when a marker names a standard that is not
listed, or when docs/STANDARDS.md differs from what this script writes.

Usage:
    python3 tools/checks/standards.py           # write docs/STANDARDS.md
    python3 tools/checks/standards.py --check   # exit 1 when it is stale or a rule fails
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/STANDARDS.md'

# (name, kind, authority, citation pattern)
STANDARDS = [
    ('ASD-STE100', 'Formal standard', 'ASD', r'ASD-STE100'),
    ('SARIF 2.1.0', 'Formal standard', 'OASIS', r'\bSARIF\b'),
    ('BCP 14 (RFC 2119, RFC 8174)', 'Formal standard', 'IETF', r'RFC ?2119|RFC ?8174|BCP ?14'),
    ('ISO/IEC 25010:2023', 'Formal standard', 'ISO/IEC', r'25010'),
    ('EARS', 'Methodology', 'Mavin et al.', r'\bEARS\b'),
    ('BDD Given/When/Then', 'Methodology', 'North', r'\bGIVEN\b|Given/When/Then'),
    ('TDD', 'Methodology', 'Beck', r'\bTDD\b|Test-Driven Development'),
    ('C4 model', 'Methodology', 'Brown', r'\bC4\b'),
    ('Structurizr DSL', 'Formal standard', 'Structurizr', r'Structurizr'),
    ('STRIDE', 'Methodology', 'Microsoft', r'\bSTRIDE\b'),
    ('OWASP Top 10', 'Risk awareness', 'OWASP', r'OWASP Top 10(?! for LLM)'),
    ('OWASP Top 10 for LLM Applications', 'Risk awareness', 'OWASP', r'OWASP Top 10 for LLM'),
    ('OWASP ASVS', 'Verification standard', 'OWASP', r'\bASVS\b'),
    ('SBOM', 'Practice', 'NTIA', r'\bSBOM\b'),
    ('Conventional Commits', 'Specification', 'conventionalcommits.org', r'Conventional Commits'),
    ('Architecture Decision Record', 'Pattern', 'Nygard', r'\bADRs?\b'),
    ('Expand/Contract', 'Pattern', 'Sato (Parallel Change)', r'[Ee]xpand/[Cc]ontract'),
    ('Arrange-Act-Assert', 'Pattern', 'Wake', r'Arrange-Act-Assert'),
    ("Hyrum's Law", 'Principle', 'Wright', r"Hyrum['’]s Law"),
    ('Beyoncé Rule', 'Principle', 'Google', r'Beyonc[ée] Rule'),
    ('Core Web Vitals', 'Metric set', 'Google', r'Core Web Vitals'),
    ('GDPR', 'Regulation', 'EU', r'\bGDPR\b'),
    ('CCPA', 'Regulation', 'California', r'\bCCPA\b'),
]
NAMES = {name for name, *_ in STANDARDS}
GATE_DOCS = ('claude/AGENTS.md', 'claude/commands/', 'claude/agents/', 'claude/references/')
CODE = ('.py', '.sh')
MARKER = re.compile(r'Standard: (.+?) \((enforced|warns)(?::\s*([^)]*))?\)')
LEVELS = {'enforced': 'Enforced', 'warns': 'Recommended'}


def tracked():
    out = subprocess.run(['git', 'ls-files', 'claude', 'tools/checks'], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return [p for p in out.splitlines() if (ROOT / p).is_file()]


def markers(files):
    """{name: [(level, path, scope)]} and the unknown names markers use."""
    found, unknown = {}, []
    for path in files:
        if not path.endswith(CODE) or path == 'tools/checks/standards.py':
            continue
        for match in MARKER.finditer((ROOT / path).read_text(errors='replace')):
            name, level, scope = match.group(1), match.group(2), (match.group(3) or '').strip()
            if name not in NAMES:
                unknown.append(f'{path}: {name}')
                continue
            found.setdefault(name, []).append((LEVELS[level], path, scope))
    return found, unknown


def citations(files, pattern):
    regex = re.compile(pattern)
    docs = [p for p in files if p.startswith('claude/') and p.endswith('.md')]
    return [p for p in docs if regex.search((ROOT / p).read_text(errors='replace'))]


def entry(cited, marks):
    gate = [p for p in cited if p.startswith(GATE_DOCS)]
    if marks:
        level = 'Enforced' if any(m[0] == 'Enforced' for m in marks) else 'Recommended'
        evidence = [f'`{p}`' + (f' ({s})' if s else '') for lvl, p, s in marks if lvl == level]
    elif gate:
        level, evidence = 'Required', [f'`{p}`' for p in gate]
    else:
        level, evidence = 'Referenced', [f'`{p}`' for p in cited]
    shown = evidence[:3] + (['…'] if len(evidence) > 3 else [])
    return level, ', '.join(shown)


def build():
    files = tracked()
    marks, unknown = markers(files)
    rows, uncited = [], []
    order = ['Enforced', 'Required', 'Recommended', 'Referenced']
    for name, kind, authority, pattern in STANDARDS:
        cited = citations(files, pattern)
        if not cited and name not in marks:
            uncited.append(name)
            continue
        level, evidence = entry(cited, marks.get(name, []))
        rows.append((order.index(level), name, kind, authority, level, evidence))
    rows.sort()
    lines = [
        '# Standards',
        '',
        'External standards, methods, patterns and regulations the harness uses.',
        'Generated by `tools/checks/standards.py`; do not edit by hand.',
        '',
        '| Level | Meaning |',
        '|---|---|',
        '| Enforced | A check fails on a violation. |',
        '| Required | A gate document tells an agent to apply it. |',
        '| Recommended | A check warns on a violation and never fails. |',
        '| Referenced | Only a skill cites it, as guidance. |',
        '',
        '| Standard | Kind | Authority | Level | Evidence |',
        '|---|---|---|---|---|',
    ]
    lines += [f'| {n} | {k} | {a} | {lvl} | {ev} |' for _, n, k, a, lvl, ev in rows]
    return '\n'.join(lines) + '\n', uncited, unknown


def main(argv):
    text, uncited, unknown = build()
    problems = [f'listed but cited nowhere: {n}' for n in uncited]
    problems += [f'marker names an unlisted standard: {u}' for u in unknown]
    if '--check' in argv:
        if not OUT.is_file() or OUT.read_text() != text:
            problems.append(f'{OUT.relative_to(ROOT)} is stale: run python3 tools/checks/standards.py')
    else:
        OUT.write_text(text)
        print(f'wrote {OUT.relative_to(ROOT)}')
    for p in problems:
        print(f'FAIL {p}', file=sys.stderr)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
