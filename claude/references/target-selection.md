# Target selection

How a gate command resolves *what it operates on* — the ticket, task set,
change, or candidate — when the invocation's argument is missing or ambiguous.
Single source for `/build`, `/test`, `/review`, and `/release`; don't restate this
in a command.

1. **Explicit argument wins.** Use it verbatim.
2. **Infer from the conversation** when the user already named the ticket,
   task, or candidate this session.
3. **Auto-select when exactly one candidate exists** — one active ticket under
   `docs/tickets/`, one BUILD COMPLETE handoff, one reviewed candidate.
4. **Otherwise ask**, listing the plausible candidates (most recently modified
   first) with enough state to choose — e.g. "3/7 tasks done" (from the todo's
   committed `Status:` lines), "VERIFY PASS",
   "REVIEW BLOCKED".

Whatever the path, **announce the resolved target** — "Using: `<target>`" —
and how to override it (re-invoke with an explicit argument), so a silent
wrong guess can't survive the first line of output. Never proceed on a guess
the user can't see.

## Gate handoffs

Each stage saves its complete final report, including FAIL, BLOCKED and exemptions, after its last stage-owned commit. Use the current ticket worktree, the same resolved ticket key (or agreed target name), and the lowercase command name:

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/gate-handoff.py save <TICKET> <stage> <<'GATE_REPORT'
<exact stage report, with candidate identity, outcomes, evidence and outstanding work>
GATE_REPORT
```

On a fresh invocation, including after `/clear`, load only the required predecessor reports:

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/gate-handoff.py read <TICKET> <stage>
```

Each save keeps the stage's earlier reports. When a report says it carried evidence forward, add `--all` to read every report of that stage, oldest first.

`/test` loads BUILD. `/review` loads BUILD and the applicable VERIFY. `/release` loads REVIEW. Repair and evidence-only routes also load the originating finding or failed check. Keep raw conversation and reviewer deliberation out of these handoffs. The stored REVIEW report includes both the reviewed revision and its subsequent stage-owned records commit.

The saved report is evidence from the previous stage. Reconcile its identity, outcome, outstanding checks and stage-owned changes with Git and cited artifacts, including dirty-tree hashes, before accepting it. A clean HEAD match alone is insufficient. A later FAIL or BLOCKED supersedes an earlier pass for that stage. For legacy or unavailable records, accept the complete report from this conversation or supplied by the owner under the same checks. If saving fails, give the owner the full report and say it must be carried across the session switch. Missing, conflicting or unexplained evidence blocks the gate.

Every completion message must identify the repository root, branch, base
revision (`git merge-base <default branch> HEAD`, not the tip of the default
branch), HEAD, commit range, and clean/dirty state, plus the pinned spec and
plan revisions when they exist. If the authorized candidate contains
uncommitted work, also list its staged, unstaged, and untracked paths and a
deterministic hash of each diff or file set. Later stages accept only the exact
candidate described by those fields, plus test-only commits declared by a
matching `VERIFY PASS`.
