---
description: Independently verify built work by running it like a QA engineer, for every production change
argument-hint: "[task number(s), ticket, commit range, or feature description]"
---

`/test` is the independent **VERIFY** gate after `/build`.

For a repair or missing observation, first select its route in `../references/fix-routing.md`. An observation request runs just the named check and returns the result to the existing review. For initial verification check the candidate against `../references/verification-triggers.md`.
When it is exempt, return **VERIFY NOT REQUIRED** with the exemption and
`/build`'s evidence, and dispatch nobody. When the user asks for full
verification of an exempt change, run it.

Before returning any terminal result, save the complete report as `test` per `../references/target-selection.md` §Gate handoffs. This applies to every exit, including blocked and repair paths.

## 1. Resolve scope

Resolve the target per `../references/target-selection.md`, and announce it ("Using: <target>") before anything else.

Read the selected spec/plan and authoritative task packets from disk or the
plan's designated tracker. Require BUILD's complete message from one of the
valid sources in `../references/target-selection.md` §Gate handoffs. After `/clear`, read the saved BUILD handoff. Check every
identity claim against git and available run evidence, not just its completion
label.

For an outstanding static-analysis release check, validate BUILD's comparison
under `./build.md` §Existing static-analysis failures. An unsupported comparison
blocks pipeline verification. Carry supported outstanding checks into the saved
VERIFY report with their evidence; verify the candidate's behavior independently.

Before dispatch, record the selected scope, BUILD commit and any declared
uncommitted BUILD diff, current HEAD/tree, base revision, and any pre-existing
staged, unstaged, or untracked changes.
Reconcile differences from BUILD, accepting only declared passing test-only
changes; unexplained differences or changed production code block the pipeline
VERIFY gate. Check the plan's spec pin under `../references/spec-pin.md`
so verification uses the approved behavior for this candidate. `/test` leaves
the plan as it is: on a branch that re-pins, verify against the committed
spec and report the re-pin as outstanding for `/build`.

If BUILD evidence is missing, do not invent it or rerun implementation. An
explicitly requested standalone test investigation may still run against a
clearly identified target, but report its findings separately from pipeline
verification and return VERIFY BLOCKED for the missing BUILD evidence.

Resolve:

- the tasks the BUILD message lists under **Handed on** to `/test` (a browser
  check, a measurement): each is in scope and gets its own runtime line;
- acceptance criteria — pass the spec's enumerated `### Requirement:` /
  `#### Scenario:` list with its `REQ-###` ids, so coverage maps back
  requirement-by-requirement rather than file-by-file;
- implemented behavior;
- risk/regression surface;
- the risk tier and depth, from `../references/risk-tiers.md` applied to the
  candidate's diff. When `/review` has already set a Risk · Depth line, take
  the higher of the two;
- tests and commands `/build` already ran;
- at Deep, the full-suite decision (ADR 0154):

  ```bash
  python3 ~/.claude/skills/code-review-and-quality/scripts/suite-scope.py --base <base>
  ```

  Exit 1: the full suite runs once, for the reasons it prints. Exit 0: the
  focused tests it lists, plus the checks the requirements need; no full
  suite. Exit 2: **Full suite: Not verified**; run the full suite. On a later
  run, pass the commit of the last full run as `--base`.

Prefer the handoff and pointers over re-reading the full implementation in the
main context. Detailed inspection belongs to the verifier.

If the candidate or intended scope still cannot be determined after target
selection, return **VERIFY BLOCKED** rather than guessing.

## 2. Verify the gaps in BUILD evidence

For each criterion, match BUILD’s candidate, entry point, inputs and observed
outcome. Credit matching evidence with its source. A suite pass alone proves
only the suite result. If every criterion and mandatory check is covered,
return VERIFY PASS directly.

Dispatch one verifier for the remaining questions. Each requested run names
the missing observation or the reason independence is required. High-risk
boundaries, Deep, protected paths and owner-requested independent checks need
an independent probe. Preserve required browser, mutation and suite evidence.
Shared-runtime isolation requires the normal parallel suite on this candidate;
credit a matching recorded run.

Include the ticket key for `Refs:`, candidate and baseline tree changes,
scope, Risk · Depth, uncovered criteria, implemented behavior, regression
risks, handed-on tasks, and pointers to changed code and accepted runs.
At Deep include verbatim `suite-scope.py` output.

The verifier runs in an isolated worktree branched from HEAD, so a declared
uncommitted BUILD diff is not in its checkout. Before dispatch, have that diff
committed through `/build`, or return **VERIFY BLOCKED**; never ask the verifier
to reconstruct it.

Include `required_skills`. A change to a rendered surface or a page-facing
endpoint needs browser evidence. Credit a matching observation under §2.
Select `browser-testing-with-devtools` when that observation is missing or
requires independence. The verifier invokes each selected skill before testing.
When a required browser capability is unavailable, return `VERIFY BLOCKED` for
that check; component tests cannot replace browser evidence. A dev host that
does not serve the candidate is not a missing capability: the verifier serves
the candidate on `127.0.0.1` itself (`test-engineer` §2). Never hand a browser
check to the person.

When an outstanding check requires proving "matches the Figma design", also select
`figma-design-to-code`, and dispatch `figma-test-engineer` in place of
`test-engineer`. Only it holds the Figma tools (ADR 0118). The verifier follows its Verification section: the
Figma screenshot of each linked node is the target, the rendered screen is
captured through Chrome DevTools, and every visible asset and its geometry is
compared. A mismatch is a `VERIFY FAIL` with both screenshots named. The
skill says to fix each mismatch; say in the packet that the verifier reports
it and edits no production code. A
missing Figma connection is `VERIFY BLOCKED`, never a visual judgement from
memory.

Wait for the verifier's report before you end your turn (`AGENTS.md` §Agent
orchestration).

Include each `Open` ledger item that names `/test`, with its id and text. The
verifier reports an observation for each, and `/test` records it in the item.

Include relevant invariant and decision pointers. BUILD's results are prior
evidence, not the verifier's conclusion; the agent independently selects and
executes checks sufficient to establish the in-scope behavior.

Do not paste the full spec, plan, command methodology, or another agent's
transcript.

The verifier's method is its own (`test-engineer` §1 to §7); the packet does
not restate it.

If `/review` later sets a higher tier than the packet carried, the earlier
VERIFY result does not cover it. Re-verify at the higher depth.

### Re-verification

Apply `../references/fix-routing.md`. Attach a requested observation to the
existing review. A fix-round VERIFY PASS (fix diff) goes to `/review` of the
repair; `/review` §1 says when that round goes to `/release`.

For a repair, compare the previous verified commit with the candidate. Cite
unaffected checks from the previous report. For each affected check, credit
matching evidence from this candidate; send missing observations and required
independent probes to a fresh verifier selected under §2. Include the previous
report, repair diff, affected requirement IDs, and any review-requested page,
steps and expected outcome. When impact is uncertain, run the check.

Label the packet `Scope: fix diff` and issue **VERIFY PASS (fix diff)** only
after §4 passes. For shared suite infrastructure require a matching full run;
for worker isolation it must use normal concurrency. A higher depth adds its
outstanding checks. For an initial-scope Deep re-run, evaluate `suite-scope.py`
from the last full run. A separate browser dispatch is optional when it serves
a distinct outstanding observation.

## 3. Ownership

`/test` may create test-only changes: tests, fixtures, and test configuration.
It must not modify production code.

Passing test-only changes may be committed as a separate `test:` local commit
ending with the `Refs: <TICKET>` trailer. Pass the ticket key in the
`test-engineer` packet.

When the runtime line of a task handed on to `/test` passes, set that task's
`Status` to `Done` in the todo, in a `test:` commit. Without a passing runtime
line the task stays `Pending`.
No push, deploy, history rewrite, or unrelated change is authorized; local
tags are allowed but never pushed.

If a new test proves a production defect:

1. preserve the reproduction as a patch/report artifact;
2. restore only uncommitted test changes introduced by `/test`;
3. decide where it goes: a production fix returns to `/build`, a behavior the
   spec does not settle routes to `/spec`, and a plan defect to `/plan`.

## 4. Result

Return exactly one result. **VERIFY PASS (fix diff)** is a VERIFY PASS whose
scope is a fix diff (§Re-verification).

### VERIFY PASS

Requires all in-scope acceptance criteria to have credible evidence, required
checks to pass, no known production defect in scope, and any test-only changes
to be committed.

Before issuing PASS, reconcile the final tree with the recorded candidate:
only the declared, verified test-only changes and the `Status` lines of
handed-on tasks (§3) may have been introduced.
Confirm the cited BUILD or verifier run supplied executed evidence per requirement, not merely
recommended tests. Each changed surface needs a runtime line: what was run,
against what, and what was observed. A green suite with no runtime line is
not a PASS; it is BLOCKED with the missing run named. When required by depth, confirm the mutation probes (`test-engineer` §6): every
production file is restored, and each survivor has a regression for its observable gap or evidence that it is equivalent or outside the affected behavior. Reuse existing tests. A no-target result names the changed paths and explains why no meaningful probe applies. Missing in-scope evidence cannot be labeled an intentional
coverage exclusion; obtain it or report why verification is blocked.

Report acceptance criteria verified **per `REQ-###`** — one line per
requirement in scope, with its evidence — plus tests changed, exact
commands/outcomes, at Deep one line **Full suite: run (<reasons>) | not
needed (suite-scope.py exit 0) | run (suite-scope.py not verified)**,
test-only commits with their exact files, coverage gaps
intentionally left out, the BUILD candidate identity, and the resulting
branch/commits/diff/tree state. A requirement in scope with no evidence line is
a gap to report, not one to omit. Preserve evidence provenance in the summary:
inherited results and code reasoning must not become claims that the verifier
executed a check. Include their source/version and any remaining proof gap.

### VERIFY NOT REQUIRED

Every changed file is exempt under `../references/verification-triggers.md`.
Name the exemption for each file, and cite `/build`'s verification evidence.

### VERIFY FAIL

Report the failing behavior/criterion with its `REQ-###`, reproduction evidence,
expected vs actual, and the next command: `/build <TICKET> verify fixes` for a production fix, or
the `/spec` or `/plan` route of §3.

### VERIFY BLOCKED

Use when scope/candidate identity, missing handoff or required evidence,
environment, permissions, unavailable dependencies, or unrelated pre-existing
failures prevent trustworthy PASS/FAIL evidence. A reproduced production defect
is FAIL, not merely a coverage blocker; report any other blocked checks as well.

Report the blocker, checks completed, and the smallest action needed to unblock.

A production-code fix invalidates the previous VERIFY result and must go back
through `/build`.

After VERIFY PASS or VERIFY NOT REQUIRED, route to `/review`. For an evidence-only request return the result to the existing round.
