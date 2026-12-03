---
description: Run /spec, /plan, /build, /test, /review and /release in a row, until the release verdict or an owner decision
argument-hint: "[ticket]"
---

`/chain` starts each stage for the owner, from `/spec` to `/release`, in this
one visible session (ADR 0170, 0171). It adds no rule to a stage. Each stage
runs its own command file in full: its gates, agents, handoffs and commits.

The chain stops only where the owner is needed. A result a stage command can
fix is not a stop: the chain runs that fix.

## 1. Start

1. Resolve the target per `../references/target-selection.md`, and announce
   it ("Using: <target>").
2. Start at the first unfinished stage:
   - no spec, or a spec that is `Draft` or `Needs reapproval` → `/spec
     <TICKET>`. It needs a ready intake; without one, report **CHAIN
     STOPPED** with the next step "run the intake";
   - an Approved spec and no plan, or a plan that is `Draft` or `Needs
     replan` → `/plan <TICKET>`;
   - an Approved spec and plan → `/build <TICKET>`.
3. `/spec` and `/plan` approve their own candidate in a `/chain` run only
   under auto-approval (`../references/spec-quality-gates.md` §2,
   `../references/plan-quality-gates.md` §1). When it does not hold, the
   approval request goes to the owner and the run stops. After an Approved
   spec the next command is `/plan`; after an Approved plan it is `/build`.
4. A bare `/build <TICKET>` resumes from the saved handoffs: it skips Done
   tasks, selects review fixes or a base merge when a handoff calls for one,
   and reports a pending command instead of building when one is due.

## 2. Run each stage

Run a stage through its command entry point: the Skill tool with the command
name in Claude, the stage skill in Codex. Pass the ticket key as the
argument. Wait for its terminal result and its saved handoff.

Each stage takes its input from the saved handoffs
(`gate-handoff.py read`), as after `/clear`. Earlier stage runs in this
session are not evidence.

After the stage, read the next command its report names. Run it when it is
`/spec`, `/plan`, `/build`, `/test`, `/review` or `/release` for this ticket,
whatever the result label: PASS, FAIL, BLOCKED and NO-GO alike. Examples:

- BUILD COMPLETE → `/test`, or the repair route from
  `../references/fix-routing.md`;
- VERIFY PASS or VERIFY NOT REQUIRED → `/review`;
- VERIFY FAIL → `/build <TICKET> verify fixes`;
- REVIEW BLOCKED for a missing or stale VERIFY → `/test`;
- review findings → `/build <TICKET>` (review fixes);
- a conflict with, or a failing check on, the current base, from `/review`
  or `/release` → `/build <TICKET> base merge`;
- a converged review → `/release`;
- NO-GO for missing requirement evidence → the `/build` or `/test` it names.

Stop with **CHAIN STOPPED** when:

- the next step belongs to the owner or the environment (setup,
  permissions, a missing tool), or no next command is named;
- a `SPEC CONFLICT` or plan defect routes back to `/spec` or `/plan` after
  `/build` has started: the approved behavior changes, so the owner decides;
- a stage asks the owner a question, an approval or a selection, such as the
  fifth review round, an `Open` ledger item, or an advisory to fix;
- a stage returns the same non-pass result for the same reason a second time
  in this run;
- a limit is reached: the ticket-wide review round limit (ADR 0169), two
  `verify fixes` runs, two `base merge` runs, or two `/release` runs in one
  `/chain` run.

`/release` ends the run with its verdict, GO, NO-GO or SHIP BLOCKED, when no
fix command follows it. Its §7 question goes to the owner. GO authorizes no
push, merge or deploy; `/chain` never does them.

After each stage, give the owner one line: the stage, its result line, and
the command that runs next or the reason the run stops.

## 3. Report

The stage handoffs are the saved record; `/chain` saves no handoff of its own.
The final report starts with the `/release` verdict or **CHAIN STOPPED** and
lists:

- each stage run, with its result line and commits;
- the review rounds, verify-fix, base-merge and release runs used;
- for CHAIN STOPPED, the stage that stopped, the reason, and the owner's
  decision or the command that resumes the work. `/chain <TICKET>` resumes
  from the saved handoffs after the owner acts;
- the candidate identity from the last stage handoff.
