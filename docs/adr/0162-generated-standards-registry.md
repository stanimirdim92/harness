# The standards registry is generated, and each level comes from the files

**Context.** The harness cites external standards across commands, references,
skills and checks. No list said which ones it uses or how firmly. A citation in
a skill and a check that fails a spec looked the same to a reader. An outside
review proposed a hand-written `STANDARDS.md` with a declared adoption level
for each standard (owner request, 2026-12-01).

**Decision.**
- `tools/checks/standards.py` writes `docs/STANDARDS.md`. CI runs it with
  `--check` and fails on a stale page.
- The script keeps one hand-kept list: each standard's name, kind, authority
  and the pattern that finds a citation. The `Standard:` markers are typed by
  hand too, at the check they describe. The level is never typed.
- The level comes from the files:
  - **Enforced:** a check that fails on a violation carries the line
    `Standard: <name> (enforced[: scope])`.
  - **Recommended:** a check that only warns carries
    `Standard: <name> (warns[: scope])`.
  - **Required:** no marker, and `AGENTS.md`, a command, an agent or a
    reference cites the standard.
  - **Referenced:** no marker, and only a skill cites it.
- A marker sits in the docstring of the check it describes. Today
  `check-spec.py` and `check-writing.py` carry markers.
- The check fails when a listed standard is cited nowhere, or a marker names
  a standard the list does not hold.
- The page lives in `docs/`, not `claude/`. It adds no load to any session.

**Rejected — a hand-written `STANDARDS.md`.** It would be a second copy of what
the files already say. The harness has met this failure before: copies of one
rule set drift apart (ADR 0005). A hand-written level also cannot tell a real
check from a mention.

**Rejected — levels declared in the script, verified against evidence.** This
still types each level by hand. The verification would only catch a deleted
file, not a check that stopped failing.

**Rejected — adopting the review's full candidate list.** It proposed more
standards, for example WCAG, OpenAPI, SemVer, SOLID, DORA, SLOs and
Twelve-Factor. Most depend on the project, and project facts belong to the
project (`ARCHITECTURE.md`). The others had no gate that would use them.
The review itself said an addition needs a problem, a scope and an
enforcement.

**Cost.** The citation patterns can match a word that is not the standard, for
example an id named `C4`. The script cannot see a standard that is missing
from its list. Nothing proves that a check marked `enforced` still fails on a
violation: the marker states it, and the check's own tests prove it.
