# `/chain` runs build, test, review and release after plan approval

**Context.** ADR 0119 removed the headless runners on 2026-11-03, and since
then the owner starts every stage. The reason was not recorded. The owner
recalled it on 2026-12-03, not exactly: the runs gave bad results, they were
hard to follow, and `ticket.py` had too much back and forth between stages.
The owner reports that on the last three tickets with the current `/spec`
and `/plan`, `/build`, `/test` and `/review` needed no new information from
the owner. Each stage already saves its report and names its next command
(`target-selection.md` §Gate handoffs), and a bare `/build <TICKET>`
already resumes from those handoffs.

The owner also ruled that a result a command can fix is not a stop: "main
not merged in the ticket. this is not a blocker."

**Decision.**
- `/chain <TICKET>` starts `/build`, `/test`, `/review` and `/release`, and
  the repair each one names, in one interactive session. It adds no rule to a
  stage.
- It runs only on an Approved spec and plan. ADR 0171 extends it to start
  `/spec` and `/plan` too.
- It runs the next command a report names when that command is `/build`,
  `/test`, `/review` or `/release`, whatever the result label (BLOCKED and
  NO-GO included). It stops when the next step belongs to the owner, `/spec`,
  `/plan` or the environment, or when a stage asks the owner anything.
- A new repair, `/build <TICKET> base merge`, merges the base when `/review`
  or `/release` finds a conflict or a failing check on the merged tree. It
  replaces "a new candidate through `/build`, `/test` and `/review`" in both
  commands. A branch that is only behind its base still needs no merge.
- Loop guards: the review round limit (ADR 0169); at most two verify-fix,
  two base-merge and two `/release` runs per `/chain` run; and a stop when a
  stage returns the same non-pass result for the same reason twice.
- The run ends at the `/release` verdict and its owner question. GO
  authorizes no push, merge or deploy.
- The owner sees one line per stage in the session. No `HANDOFF:` line and
  no new handoff file: the stage handoffs are the record.

Against the three recalled problems: the plan reviewers run before the chain
starts (bad results); one visible session replaces `claude -p` runs (hard to
follow); and the loop guards cap every way back (back and forth).

This partly supersedes ADR 0119: `/build`, `/test`, `/review` and `/release`
no longer need a person to start each one. The rest of 0119 stands.

**Rejected.**
- Restore `pipeline.py`: separate headless sessions are what the owner could
  not follow.
- A mode of `/build`: `/build` must not dispatch verifiers or reviewers.
- Merge the base outside `/build`: `/test` and `/review` accept no
  post-BUILD commit without a matching BUILD handoff.

**Cost.** The chain can loop back: a release NO-GO goes to a base merge, then
test, review and release again. The guards bound it, but a run can spend four
review rounds, two verify-fix runs, two base merges and two releases before
the owner sees it. One session holds every stage, so its context grows; each
stage reads its input from the saved handoffs, not the conversation.
