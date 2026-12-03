# The owner can skip a gate; `/chain` auto-approves a spec or plan with no open questions

**Context.** ADR 0148 (2026-11-21) said no message changes a gate, the
owner's included. It rejected "allow every override and record it". In
practice the owner skipped gates anyway, with no record the harness could
read: LD-547 merged without `/test`, `/review` or `/release`, and LD-598
deployed without `/review`. On 2026-12-04 the owner chose "The rule: let me
override". In the same session the owner asked that `/spec` and `/plan` run
one after another, and `/plan` and `/build` too, "if no open questions",
and chose auto-approval over approving each one. The owner also chose that a
worktree whose test runtime is older than main's merges main itself, instead
of failing `bin/worktree-doctor.sh` until someone merges it.

**Decision.**
- Only the owner can skip a gate. The skip is recorded as an `owner
  decision` ledger item (`Gate skipped: <gate>`, the owner's words, the
  date). A later stage accepts that item in place of the skipped evidence and
  reports **Skipped by owner**. A message that only asks for speed skips
  nothing. `claude/AGENTS.md` §Pipeline gates holds the rule.
- In a `/chain` run, `/spec` and `/plan` approve their own candidate when no
  open question remains, the checks pass, and the review receipt is a clean
  PASS with no owner acceptance (`spec-quality-gates.md` §2,
  `plan-quality-gates.md` §1). `Approved by: auto (no open questions)`
  records it. Anything else still goes to the owner.
- `/chain` starts at the first unfinished stage: `/spec`, `/plan` or
  `/build`.
- When the project's doctor reports a runtime older than the base's,
  `/build` runs `base merge` before dispatch. The writer-dispatch hook
  refuses executors in that state, so the main session merges; a conflict
  goes to the owner.

This supersedes ADR 0148.

**Rejected.**
- Keep ADR 0148: the owner skipped gates anyway, and the skips left no record.
- An executor for the runtime merge: the dispatch hook refuses it until the
  runtime is current.

**Cost.** A skipped gate is still a check that did not run; the record only
makes the gap visible. An auto-approved spec or plan may hold a default
(`DEC-###`) the owner would have changed; the owner reads it after the fact.

**Amended 2026-12-04.** The owner extended auto-approval to every `/spec` and
`/plan` run, not only a `/chain` run ("y" to "plain `/spec` and `/plan` too").
The conditions are unchanged.
