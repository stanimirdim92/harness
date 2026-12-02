# /review checks for a conflict with the current base

**Context.** Only `/release` compared the candidate with the current base
(ADR 0095). A ticket that fell behind its base passed `/test` and every
review round, and learned of a merge conflict at the release gate. Two
tickets (2026-11, 2026-12) got NO-GO there for conflicts. On the second, the
base had also taken the decision record number that the ticket used. Each
conflict cost a new candidate and another full pass through the gates after
the review had finished.

**Decision.**
- `base-check.sh` has a `--merge-only` mode. It merges the base into a
  scratch worktree, reports a conflict or a clean merge, and runs no command.
- `/review` runs it in every round, before any reviewer starts.
- A conflict is REVIEW BLOCKED. The fix is a new candidate through `/build`,
  `/test` and `/review`, with the base merged into the ticket branch.
- A check that cannot run is recorded as not verified and does not block the
  review.
- `/release` keeps the full check of ADR 0095: a clean merge can still fail
  the integrated commands.

**Rejected.** The full check at `/review`: it runs the integrated suite in a
fresh worktree in every round, and the observed failures were conflicts.

**Cost.** One fetch and one scratch merge per review round when the base
moved.
