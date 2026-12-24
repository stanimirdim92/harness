---
description: Dispatch implementation for one or more planned tasks by workstream
argument-hint: "[ticket, planned task(s), ticket verify fixes, or ticket base merge]"
---

Dispatch `executor` agents for implementation.

`/build` owns orchestration and integration. The executor owns implementation
discipline, tests, verification, and scoped local commits.

Before returning any terminal result, save the complete report as `build` per `../references/target-selection.md` §Gate handoffs. This applies to every exit, including blocked and repair paths.

## 1. Resolve scope before dispatch

Resolve the target per `../references/target-selection.md`, and announce it ("Using: <target>") before anything else.

For a bare ticket key, read the latest REVIEW handoff for this worktree under `../references/target-selection.md` §Gate handoffs before selecting planned tasks.

- With no review history, continue the approved plan. An explicit task selection or explicit repair mode still selects that path.
- With no review history and a `/test` handoff that is a **VERIFY FAIL** routed to `/build` for this candidate, report `/build <TICKET> verify fixes` as the pending command and stop.
- When a completed ticket review matches the candidate, reconcile its next step with all open ticket findings. If the next step is BUILD, enter §Review fixes for the eligible BLOCKER and REQUIRED repairs. Announce the IDs. A bare ticket selects no advisory. The round limit and owner decisions still apply.
- When the latest REVIEW or RELEASE handoff for this candidate reports a conflict with, or a failing check on, the current base, enter §Base merge.
- When that review requires only an observation or is ready for release, report the pending command and stop. Preserve the existing BUILD handoff on this no-op. If an already-completed repair BUILD matches HEAD, repeat its recorded next step instead of fixing the same IDs again.
- With a blocked or stale review, missing handoff for recorded findings, or conflicting candidate or route, report what needs reconciliation before dispatch. For a partial repair use the resume checks in §Review fixes. An explicitly approved new plan superseding an old review follows the planned-task path.

Read the selected plan's header, task index, dependencies/checkpoints, and
Verification Strategy. Resolve full task packets from its designated local
todo or external tracker, honoring project artifact locations; default to
`docs/tickets/[TICKET]/[TICKET]-todo.md` only when no alternative is designated. If the
authoritative packets cannot be read, report the missing source and stop;
do not reconstruct them from summaries or a stale local copy.

### Require a current plan

Require Approved status on both the plan and spec. Compare the pinned spec
commit and historical path with the current spec using
`../references/spec-pin.md`. Report the result and apply its editorial,
behavioral, status-change or missing-commit branch before dispatch.

### Resume from committed progress

Read local task status with `git show HEAD:<todo path>`, or use the designated
tracker’s status. Skip Done tasks and report them; dispatch Pending tasks.
Return a completed task to its executor if integrated verification disproves
its acceptance criteria.

### Tasks that are not `/build`'s

A task the plan gives to a later stage or to a person — a browser check that
`/test` runs, a measurement on production-size data, a sign-off — is not
`/build`'s to implement, whatever workstream it sits in. Do not dispatch an
executor for it, leave its `Status` as the plan set it, and do not count it as
unimplemented: when every task `/build` owns is implemented and the
checkpoints pass, report **BUILD COMPLETE** and list those tasks under
**Handed on**, each with its stage (`/test`) or person. A checkpoint that
depends on such a task runs without it and says so.

For each selected task resolve:

- outcome and acceptance criteria;
- dependencies;
- planned workstream;
- expected file/area scope;
- verification;
- required skills.

Honor `/plan`'s workstream assignment. For a task in an older approved plan that
records no workstream, infer one using the same rules. Work with no approved
plan is not `/build`'s input: it goes to `/plan` first. Stop before dispatch when the recorded workstream
conflicts with dependencies, or when the task is ambiguous — meaning you cannot
state the expected observable behavior from the packet and plan without
inventing a decision. Report what is missing instead of guessing.

## 2. Dispatch by workstream

Use **one executor per workstream, not one per task**.

- first selected task in a workstream -> fresh named `executor`;
- later tasks in that workstream -> resume the same executor only when both
  hold: it was idle under about 15 minutes, and its context is under about
  350k tokens (ADR 0116);
- otherwise -> a fresh executor. Its packet carries the task packet, the
  previous handoff report, and the workstream's commits so far, so nothing the
  old executor knew is lost;
- tasks inside a workstream stay sequential and follow dependency order;
- among dependency-ready tasks, dispatch those with no checkpoint dependency
  before checkpoint-gated ones.

After an interruption, inspect the original worktree's status, staged and
unstaged changes, untracked files and commits before redispatch. Pass the
verified partial work and remaining checks to the executor. Preserve unrelated
edits. Resume from the last proven step when safe.

Select `figma-executor` for a task whose `Design:` pointer names a Figma
locator, including resumed tasks; use `executor` for the others.

### Checkout and infrastructure readiness

Run sequential executors in the existing ticket checkout; omit an isolation
argument. The executor definition deliberately has no unconditional isolation.
For concurrent writers, explicitly set `isolation: worktree` on each dispatch
and verify its returned checkout path before accepting implementation evidence.
If the runtime cannot provide separate checkouts, queue the workstreams.
The test-engineer keeps its own isolated checkout, and reviewers keep
independent contexts (docs/adr/0058).

Before dispatch, establish the assigned Git checkout and branch. Refuse the main
checkout's default branch, detached HEAD, or unverifiable Git state. When the
project provides executable `bin/worktree-doctor.sh`, run it with
`--infrastructure` and require exit 0. The contract is a fast, nonmutating check
that needs no installed project dependencies; nonzero output names the repair.
If the main registered checkout provides the doctor but the ticket checkout
lacks it, or the doctor reports that the ticket's runtime is older than the
base's, run §Base merge before dispatch. Do not force arbitrary
merges or refresh dependencies merely because a ticket is behind the default
branch. Claude's dispatch hook enforces this; other runtimes must perform the
same readiness check explicitly.

When the project's worktree setup script (such as `bin/worktree-setup.sh`)
fails, do not replay its steps by hand:

- report the failing step and its error output;
- use an override only when the project documents one, and name it in the
  report;
- with no documented override, the checkout is not ready: report BUILD
  BLOCKED, routed to a human decision;
- never copy an improvised workaround into executor packets.

### Test baseline

When the tree has failures before the change, record them once before
dispatch. Run the suite once with machine-readable output: JUnit XML (for
example `--log-junit <file>` or `--reporter=junit`) or the runner's
equivalent. Save it beside the gate handoffs, under
`$(git rev-parse --absolute-git-dir)/harness-handoffs/`: a scratchpad can be
cleared mid-session. Do not rerun the suite to re-parse its
text output. Each later comparison writes JUnit too and compares by test
identity:

```bash
python3 ~/.claude/skills/executor-development-discipline/scripts/junit-diff.py <baseline.xml> <after.xml>
```

It exits 1 on a new failure, a newly skipped test, or a baseline test missing
from the later run. Pass the baseline path to executors in the packet.

### Existing static-analysis failures

A completed static analyser may exit nonzero on the approved pre-build revision.
For the handoff to independent testing, accept that check only when:

- the base and candidate runs analysed the same scope with equivalent tool
  versions, rules, configuration and environment;
- each remaining diagnostic matches a base diagnostic by rule, source location
  and message, accounting for moved lines and repeated occurrences; none is new
  or worsened, and the change has not hidden diagnostics or reduced coverage;
- the result leaves the ticket's acceptance criteria verifiable and no project
  rule or checkpoint requires a clean result.

Counts alone, tool crashes and incomplete runs cannot establish a match. Record
the revisions, commands, exit codes, comparison evidence and remaining failures
in the saved BUILD handoff. Identify each as an outstanding release check.
On resuming a build blocked solely on these diagnostics, reconcile the candidate
identity and reuse valid evidence before replacing the handoff.

### Checkpoints gate dependency-readiness

Honor every checkpoint recorded in the plan. A task ordered after a checkpoint
is not dependency-ready until that checkpoint's criteria have been executed and
passed — run them at the boundary; do not take an upstream executor's task
completion as the checkpoint result. This applies with force to
contract-separated workstreams: never dispatch the downstream workstream before
its named contract checkpoint passes, even when executors are idle and the work
"could start."

### Executor packet

Send only what is needed to start correctly:

- task/outcome;
- `requirements: [REQ-###, ...]` — copied from the task packet. The executor
  needs to know which requirement its work answers, and `/review` and `/release`
  trace evidence against these ids;
- acceptance criteria;
- dependencies;
- workstream;
- assigned checkout path and execution mode (sequential inherited checkout or
  concurrent isolated checkout);
- expected scope;
- verification;
- `required_skills`;
- `is_last_selected_task_in_workstream: yes|no`;
- the todo path and task id whose `Status:` the executor sets to `Done` in its
  completing commit;
- for a fresh executor on a later task: the previous handoff report and the
  workstream's commit ids so far;
- the test-baseline JUnit path, when one was recorded;
- pre-authorization `TD-###` ids and external-tool blockers the plan records;
- workstream verification command when applicable;
- useful pointers to project/module rules, one or two precedents, and any shared
  contract/invariant;
- the task's `Design:` pointer, when it names a Figma locator;
- the task's `Change-surface search` commands, when it has them;
- the path of the project's `REVIEW.md` from the base branch, when there is one;
- "Deleting a test file needs owner approval: report it before deleting."

Leave commit attribution (`Co-Authored-By`, session links) out of the packet.
The harness gives each agent its own.

Prefer pointers over pasted documents. Do not dump the full spec, plan, project
rules, investigation transcript, or another agent's output. The previous
handoff report is the one exception.

### Skills

Every fresh executor receives:

```text
required_skills:
  - executor-development-discipline
  - test-driven-development
```

That baseline is preloaded by the executor definition. Do not paste or invoke it
again.

Add a task-specific skill only when its methodology is materially required.
Typical examples:

- shared/public API or contract -> `api-and-interface-design`;
- compatibility/deprecation/migration -> `deprecation-and-migration`;
- auth, permissions, secrets, or sensitive trust boundary ->
  `security-and-hardening`.

- a task whose `Design:` pointer names a Figma locator ->
  `figma-design-to-code` (needs the Figma MCP server and the skill fetched by
  `tools/setup/fetch-figma-skill.sh`; when either is missing, the
  executor reports the blocker instead of building from memory of the design);
- React rendering, bundle or data-fetching performance ->
  `vercel-react-best-practices`; animated transitions between UI states or
  pages -> `vercel-react-view-transitions`.

Every frontend task gets `vercel-composition-patterns`, `vite` and `vitest`,
whether or not it touches a component API or build config. A frontend task
changes React or TSX components, styles, frontend tests, or Vite or Vitest
config.

Never select `browser-testing-with-devtools` for an executor. Executors hold no
browser tools; test-engineer does (docs/adr/0070).

The executor invokes only additional skills selected by `/build`.

### Parallelism

**Sequential by default** (ADR 0136). Run workstreams one after another, in
dependency order, so each executor builds on the code already merged. Run them
in parallel only when the user asks for it in this run. Then read
`../references/parallel-workstreams.md` before any dispatch and
follow it: it decides which workstreams may run at once and what the
completion report must state.

### Model and retry policy

Executors run on their pinned model. Dispatch them without a `model`
parameter; `require-pinned-model.sh` refuses one (ADR 0174).

Never blind-retry. A retry needs new evidence, a code/config/environment change,
or a materially different hypothesis.

Do not broaden tools, permissions, scope, or external write authority for
convenience. Surface a genuine capability boundary.

### Executor blockers and conflicts

When an executor reports a blocker or a task-packet conflict (acceptance
criteria infeasible against the repository, contradicted by the code, or
requiring an absent decision):

- stop that workstream at the blocked task; do not re-dispatch the same task
  hoping for a different reading;
- continue other workstreams only if they do not depend on the blocked task or
  a checkpoint behind it;
- a behavior conflict is a `SPEC CONFLICT` — route it to the human toward
  `/spec`; a plan-level defect (wrong dependency, wrong workstream, missing
  verification command) routes toward `/plan`;
- record the blocker in the completion report.

Before you forward an executor's question to the owner, search the writers and
callers to check that the case can happen. Settle what the code answers. Ask
the rest with one concrete example: the input, today's result, the options.

When the owner removes or replaces approved work mid-build, restate the change
with one concrete record. Show its current behavior and the proposed behavior,
and confirm before any revert, commit or ledger change. In LD-707, two short
reversals each produced a revert that was then undone; one example settled it.

## 3. Completion

For sequential and parallel builds alike, run affected checks after each
integration and the plan's **Verification Strategy → Integrated** commands
on the final integrated tree. Reuse an identical successful check only when
no intervening change could affect its result. For a selected subset, report
that scope without claiming unselected behavior complete; do not silently
drop or rewrite required commands that cannot run.

When the candidate changes a deployed runtime entrypoint or critical end-to-end
path, run the repository-defined smoke check in the appropriate safe
environment.

BUILD does not prove browser-dependent acceptance criteria: actual rendering,
browser APIs, navigation, console, or network behavior. Executors have no
browser tools. List each such criterion in the completion message as
`Needs real-browser check: <REQ id> — <criterion>`. Do not count component
tests as evidence for it. `/test` runs next, and test-engineer runs the check.

Once per integrated candidate, check the full feature diff against its base,
including related tickets built together. Trace new public paths to runtime
callers and compare temporary features with their retirement conditions.
Look for test-only branches, duplicate execution paths, copied state and
needless conversions across workstreams. Route confirmed in-scope cleanup
to the owning executor before final verification. Preserve explicit owner
choices. Report out-of-scope opportunities in the existing handoff.

Rerun every selected task's `Change-surface search` on the integrated tree. A
hit no task changed and no task lists as unchanged goes back to the owning
executor: an integration can drop a location one workstream handled and
another reverted.

Check executor evidence against the selected acceptance criteria and shared
invariants under the development skill's completion rules. A green command
or executor summary alone does not establish an outcome its checks did not
exercise. Return an evidence gap to the owning workstream's executor for
focused verification, resumed or fresh under §2's rule; route missing plan decisions or behavior conflicts under §2.

Check the ticket's `path:line` pointers against the integrated tree:

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/stale-pointers.py --base <candidate base> <TICKET>
```

Check the cited claim at its symbol. Ignore line movement alone when the
symbol still proves the claim and no exact line is required. Repair misleading
or deleted targets and required line evidence together with the owning task.
Prefer stable symbols for replacements where allowed. For an editorial
spec correction, re-pin under `../references/spec-pin.md`. Recheck after the
commit. Exit 2 means **Stale pointers: Not verified**.

Confirm affected project documentation matches the integrated result under
`../references/documentation-practices.md` §Project documentation. Return stale
in-scope sections to the owning executor; report missing scope through the
existing blocker process rather than declaring the documentation complete.

`/build` ends in exactly one of two reports.

**BUILD COMPLETE** — only when all of the following hold:

- all selected tasks `/build` owns are implemented (tasks handed on to `/test`
  or a person are listed, not implemented);
- all selected workstreams are integrated;
- every plan checkpoint in the selected scope was executed and passed;
- executor and integrated checks pass or qualify under §Existing static-analysis
  failures; claimed outcomes have executed evidence;
- scoped local commits are complete, unless the user explicitly requested an
  uncommitted result (report that instruction and the remaining diff);
- the tree is in the expected state.

**BUILD BLOCKED** — in every other terminal state. Never report BUILD COMPLETE
with open blockers, skipped checkpoints, or unimplemented tasks of its own.

Both reports include:

- tasks/workstreams completed, tasks handed on (to `/test` or a person), and
  (for BUILD BLOCKED) tasks blocked or not started, each with its blocker and
  the stage it routes to (`/spec`, `/plan`, or human decision). For a
  blocker that is an unmet criterion, quote its line from the plan, todo or
  spec with `path:line`. A limit applies only to the task or change its line
  names;
- checkpoints executed and their outcomes;
- commits created;
- exact verification commands and outcomes;
- the stale-pointers result: none found, the corrected pointers, or Not
  verified;
- directly required scope expansions;
- anything noticed but intentionally untouched;
- current branch/tree state;
- the complete candidate identity required by
  `../references/target-selection.md` §Gate handoffs;
- actual run metrics when exposed: fresh executor dispatches, resumes,
  model-tier overrides, verification failures causing rework, human redirects,
  and required scope expansions.

Never estimate unavailable token/cost/time data.

Do not dispatch independent verifiers or reviewers here. The next stage is
`/test`. It verifies the candidate, or records that it is exempt.

## Review fixes

`/build <TICKET> review fixes` fixes what the last `/review` found, instead of
planned tasks (ADR 0108). This explicit spelling remains an alias for the repair path selected by a bare ticket.
The plan checks in §1 still apply; task resume does not.

1. Run `review-sarif.py latest <TICKET> --open` (`/review` §1). It prints the
   newest round's `reviewedCommit`. Before every fix dispatch, run
   `latest <TICKET> --all --open --blocking`. Show the oldest open release blocker (or none), its approach, round and consequence. Inspect every intervening commit against the review handoff. Allow the ticket's SARIF and open ledger, its recorded editorial spec correction and the matching pin-only plan update after the §1 pin check. Any
   other change means the candidate changed after the review: review it again
   first, never fix it blind. After a BUILD BLOCKED fix run, a rerun also
   accepts that run's fix commits (each `Task:` trailer names finding ids)
   and leaves out the findings they name. Run `review-sarif.py round <TICKET>`. When it
   reports a fifth or later ticket round, reconcile open findings across all rounds
   with `latest <TICKET> --all --open --blocking`. Show the oldest unresolved blocker,
   including the release consequence of declining it. Continue only on a named fix
   or changed design the owner selected with those findings visible. Give each
   offered fix or design its route line (`../references/fix-routing.md`), and
   for an advisory its cost in new code paths, tests and config. Verify that fix
   in a scoped review. An approach label alone never authorizes another cycle.
2. At the ticket-wide stop, dispatch only the owner-selected repair. Keep the other unresolved findings visible for release. Before that stop, include unresolved release findings from earlier rounds. The scope is every finding still `open` that is BLOCKER or REQUIRED and not
   pre-existing (`baselineState` is not `unchanged`), plus any ADVISORY the user
   named: a SARIF id, or an `A-#` line from the review report, which the packet
   carries verbatim. Nothing else: no refactor, no plan task, no other finding.
   When the user names a pre-existing finding, recommend a follow-up ticket
   first: its fix changes behavior outside the ticket and gives the next round
   new code to review. Include it only when the user confirms after that
   warning.
   When a prior fix causes a new finding, check whether removing its mechanism
   satisfies the approved behavior. Choose the smallest fix that covers the failure.
   An owner-selected fix stays a fix. When a constraint seems to block it,
   find the narrowest fix that keeps the constraint, then ask the owner and
   name that fix. A ledger record in its place needs the owner's yes (LD-706:
   a CSV-only fix kept REQ-005).
3. Group findings that touch the same files into one workstream. Dispatch a
   fresh executor per workstream; never resume a build executor. Its packet
   carries, for each finding: id, `file:line`, claim, failure scenario and
   recommendation. A class finding lists every instance: every input that
   reaches the same sink, not only the field the finding names. In LD-705
   XM-2, malformed UTF-8 broke the queue payload through `srch_emails`, and the
   check named `srch_search` too. The packet listed one field, and OPEN-010
   cost a third round. Pass the checkout path, candidate range and relevant handoff evidence.
   The executor can read further hunks and callers from that checkout.
   A finding about a rendered design value (color, size, radius, spacing,
   type) on a surface the spec links to Figma goes to `figma-executor`. Its
   packet carries that Figma locator as the `Design:` pointer.
4. The executor fixes test-first: reuse a failing regression or extend the closest behavior test.
   A regression test uses a shape the application has. For a shape only a
   fixture can create, report the finding for follow-up instead of building
   the fixture.
   One reproduction may cover multiple finding IDs. For documentation-only fixes,
   verify the corrected reference directly. If the code is already right, it changes nothing and
   reports the finding as disputed, with `file:line` evidence; the next
   `/review` round decides. Each commit carries a `Task:` trailer naming the
   finding ids (`Task: CODE-2, SEC-1`) and the `Refs:` trailer.
   Inspect callers and nearby copies to establish reachability. Change a second site only when needed for the named failure or its acceptance criterion. Report unrelated occurrences as optional follow-up.
   Search the plan and todo for the behavior the fix changes. When a `TD-###`
   or acceptance line forbids the fix:
   - the owner named or selected this finding: update or supersede that line
     in the same change, and record an `owner decision` item in the ledger;
   - otherwise: report the finding blocked, routed to a human decision,
     quoting that line.
5. Run the §3 stale-pointers check with the candidate's base, and handle its
   hits as §3 says before you report. A fix round moves lines too, and
   §Completion does not run here.
   Report one line per finding: fixed (commit), disputed (evidence), or
   blocked (why). With no blocked finding, report BUILD COMPLETE; the next
   stage follows `../references/fix-routing.md` for the actual fix diff. Otherwise report BUILD BLOCKED, with the stage each
   blocker routes to. The plan and todo change only for an owner-selected
   supersede (step 4).

## Verify fixes

`/build <TICKET> verify fixes` fixes the production defects the last `/test`
proved, instead of planned tasks. Use it after a **VERIFY FAIL** routed to
`/build`, with the complete VERIFY report from the gate handoff. The plan checks in §1 still apply; task resume
does not.

1. The scope is each `REQ-###` the VERIFY FAIL names, with its reproduction:
   expected versus actual, the failing test, or the patch artifact the
   verifier preserved. Nothing else: no plan task, no refactor, no review
   finding. A defect whose fix needs a behavior the spec does not settle is
   not fixed here: report **BUILD BLOCKED**, naming `/spec` and the REQ id.
2. Group the defects that touch the same files into one workstream. Dispatch
   a fresh executor per workstream; never resume a build executor. Its packet
   carries, per defect: the REQ id, the reproduction, expected versus actual
   and the verifier's patch when there is one; plus the candidate diff and
   the workstream's previous handoff report (the ticket's commit log when
   this session has none).
3. The executor fixes test-first: the verifier's reproduction, or a test that
   fails the same way, then the fix (Prove-It). Each commit carries a `Task:`
   trailer naming the REQ ids (`Task: REQ-017`) and the `Refs:` trailer. The
   plan and todo do not change.
4. Run the §3 stale-pointers check with the candidate's base, and handle its
   hits as §3 says before you report. A fix round moves lines too, and
   §Completion does not run here.
   Report one line per defect: fixed (commit) or blocked (why). With no
   blocked defect, report **BUILD COMPLETE**; the next stage is `/test`
   again, targeting the reproduced defect and affected checks on the new candidate per `../references/fix-routing.md`. Complete any outstanding initial verification before the initial review.
   Otherwise report **BUILD BLOCKED**, with the stage each blocker routes to.

## Base merge

`/build <TICKET> base merge` merges the current base into the ticket branch,
instead of planned tasks. Use it only when a `/review` or `/release` report
for this candidate shows a merge conflict with the base, or a check that fails
on the merged tree, or when the project's doctor reports that the ticket's
runtime is older than the base's (§Checkout and infrastructure readiness). A branch that is only behind its base needs no merge
(§Checkout and infrastructure readiness). The plan checks in §1 still apply;
task resume does not.

1. The base is the ref the failing check used. Fetch it.
   For a runtime older than the base's, the writer-dispatch hook refuses
   every executor until the runtime is current. Merge the base yourself:
   commit a clean merge, then rerun the doctor and continue at step 4. On a
   conflict, abort the merge and report **BUILD BLOCKED**, routed to a human
   decision.
2. Otherwise dispatch one fresh executor. Its packet carries the base ref, the
   conflicted files or failing checks from the report, the ticket's task ids,
   and the base commits that touch those files.
3. The executor merges the base into the ticket branch. It resolves each
   conflict so both sides keep their behavior, and fixes a failing check
   test-first. A conflict where the ticket and the base change the same
   behavior in different ways is a blocker routed to a human decision.
4. Run the plan's Verification Strategy → Integrated commands on the merged
   tree, and compare with the test baseline (§Test baseline).
5. Report one line per conflicted file or failing check: resolved (commit) or
   blocked (why). With no blocked item, report **BUILD COMPLETE** with the
   merge commit; the next stage follows `../references/fix-routing.md`.
   Otherwise report **BUILD BLOCKED**. The plan and todo do not change.

## 4. Work outside `/build`

A fix or change made in conversation on a ticket branch skips this command,
so none of its records update. Record it in the same session:

- For a commit that changes more than the ticket's docs, add an
  `unplanned commit` item to `docs/tickets/<TICKET>/<TICKET>-open.md` that names its
  short sha (`../references/ticket-ledger.md`).
- For a behavior change, also add a `DEC-###` to the spec. Add an `Amends:`
  line when it changes an earlier rule. An owner amendment within
  `../references/spec-quality-gates.md` §2 keeps both approvals only after
  the amendment check, re-pin and task updates there. Otherwise set the
  spec to `Needs reapproval` and the plan to `Needs replan`.
- Run `check-ledger.py <TICKET>` before you end the session.
