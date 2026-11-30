
from pathlib import Path
import re

root = Path("claude")
changes = {}


def replace(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"Expected exactly one match:\n{old}")
    return text.replace(old, new, 1)


def substitute(text, pattern, replacement):
    result, count = re.subn(
        pattern, lambda _: replacement, text, flags=re.S
    )
    if count != 1:
        raise RuntimeError(f"Expected exactly one match: {pattern}")
    return result


# 1. Command — orchestration only.
path = root / "commands/spec.md"
text = path.read_text()

text = substitute(
    text,
    r"New specs start as Draft\..*?shared transition rules\.",
    "Apply `../references/spec-quality-gates.md` §2 for approval "
    "and status transitions.",
)

text = substitute(
    text,
    r"### Approval and handoff\n.*?(?=\n## Deciding by default)",
    """### Approval and handoff

On explicit approval under `../references/spec-quality-gates.md` §2:

1. On the main checkout's default branch, first warn that ticket work
   belongs in its worktree (`AGENTS.md` §Worktrees).
2. Record approval under the shared policy. Read the header from disk
   and rerun the shape check. Resolve failures before committing.
3. For Jira-backed work, draft an externally visible decision summary
   containing the spec path and one line per `DEC-###`.
   Post only if the project's `CLAUDE.md` contains the exact line
   `Jira decision comments: on`. Otherwise include the draft in the report.
   On reapproval, update the existing comment rather than adding another.
   Record its ID as `Jira comment: <id>` before committing.
4. Commit the spec and the ticket's other uncommitted docs together
   in this turn (`../references/ticket-ledger.md` §Commits).
5. Report the Status and Approved lines read from disk, validation
   result, commit hash, and Jira comment status.

End `/spec` here. Recommend `/clear` before `/plan` (ADR 0084).
Preserve the skill's durable handoff.

""",
)

changes[path] = text


# 2. Skill — specification methodology.
path = root / "skills/spec-driven-development/SKILL.md"
text = path.read_text()

text = replace(
    text,
    """Fix failures and rerun the check. Passing it does not grant approval; only the
human can do that.""",
    "Fix failures and rerun the check.",
)

text = replace(
    text,
    """Save and present the spec, then stop for human approval. Approval completes
this stage; the user invokes `/plan` separately, after `/clear` (ADR 0084).
Each stage starts in a fresh context and works from the previous stage's
committed file, not the conversation.""",
    """Save and present the spec, then stop for human approval.
Follow `../../commands/spec.md` §Approval and handoff.""",
)

text = replace(
    text,
    """Keep the spec in version control: `/plan` requires an approved, committed spec
with no uncommitted edits to pin its revision. Report when that prerequisite
is pending. Do not plan tasks, write production code, dispatch executors, or
invoke later stages from this skill.""",
    """Report pending handoff prerequisites under
`../../references/spec-pin.md`. Do not plan tasks, write production code,
dispatch executors, or invoke later stages.""",
)

text = substitute(
    text,
    r"## Verification\n.*\Z",
    """## Verification

The Approval Check and any applicable human capability-map review must
pass before requesting approval. Follow `../../commands/spec.md`
§Approval and handoff.
""",
)

changes[path] = text


# 3. Quality gates — canonical approval policy.
path = root / "references/spec-quality-gates.md"
text = path.read_text()

text = replace(
    text,
    "the only thing that moves `Draft` → `Approved`.",
    "the only thing that moves `Draft` or `Needs reapproval` → `Approved`.",
)

text = replace(
    text,
    """- Record `Approved by` as the human identified themselves and `Approved at` as
  the date approval was given.""",
    """- Set `Status: Approved`, `Approved by`, and `Approved at` in one edit.
  Record `Approved by` as the human identified themselves and `Approved at` as
  the date approval was given.""",
)

changes[path] = text


# 4. Template — document structure only.
path = root / "references/templates/spec.md"
text = path.read_text()

text = substitute(
    text,
    r"## Status header rules\n.*\Z",
    """## Status header rules

Follow `../spec-quality-gates.md` §2 for status transitions and approval
metadata, and §3 for requirement-id rules and traceability.
""",
)

changes[path] = text


# All replacements must succeed before writing.
total_before = 0
total_after = 0

for path, content in changes.items():
    before = len(path.read_text().split())
    after = len(content.split())

    total_before += before
    total_after += after

    path.write_text(content)
    print(f"{path}: {before} -> {after} words")

print(f"\nUpdated {len(changes)} files.")
print(f"Words removed: {total_before - total_after}")
