# Reviews catch spec pointers a change moves

**Context.** A ticket spec cites code as `path:line` or `path:start-end` in
backticks, for example `TickerPostRow.tsx:217-236`. The build moves those
lines, and nobody updates the spec. In three tickets only a reviewer who read
the spec found it (class `stale-reference`). The owner chose a deterministic
check on 2026-12-08, after the LD-668 review.

**Decision.**
- `skills/code-review-and-quality/scripts/stale-pointers.py` reads the
  ticket's spec at HEAD and lists each backticked `path:N` or `path:N-M`
  pointer into a file the change modifies, renames or deletes. A pointer is a
  hit when its line, or either end of its range, reads differently at HEAD
  than at the pointer's revision, or when its path is gone at HEAD.
- A pointer's revision is the candidate base. A pointer that the candidate
  wrote into the spec takes the commit that last wrote it (`git log -S`). So
  a pointer the build already corrected is clean until its file changes
  again.
- A spec line that names a commit (a backticked 7-40 character hex sha) dates
  its pointers and is skipped.
- A bare file name or a partial path resolves to the one tracked path that
  ends with it. An ambiguous or unknown name is skipped.
- `/review` runs it next to the stale-instructions check of ADR 0098. Each
  hit is a REQUIRED `PTR-#` finding. Exit 2 is recorded as not verified.

**Rejected.**
- Base against HEAD for every pointer, with no dating. On LD-668 it flagged
  16 pointers, 10 of them already corrected in the candidate. A fix round
  could not clear such a finding.
- `git blame` on the spec line to date its pointers. Spec lines are whole
  paragraphs, so any edit to the wording re-dates every pointer on the line.

**Cost.** One script run per review. Known misses: a pointer that repeats
only the line part (`:1030`) has no path and is not checked. A pointer
written again in a later commit, in an unrelated sentence, takes that later
commit as its revision. A spec that the candidate moves to a new path dates
every pointer to the move commit.
