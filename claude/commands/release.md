---
description: Final release gate — synthesize review evidence into a GO/NO-GO decision with rollback
argument-hint: "[release/change under consideration, or commit range]"
---

`/release` is the final **SHIP** gate. It synthesizes; it does not dispatch agents
or implement fixes.

Before returning any terminal result, save the complete report as `release` per `../references/target-selection.md` §Gate handoffs. This applies to every exit, including blocked and repair paths.

## 1. Require the REVIEW handoff

Resolve the target per `../references/target-selection.md`, and announce it ("Using: <target>") before anything else.

Require `/review`'s complete result from one of the valid sources in
`../references/target-selection.md` §Gate handoffs for the exact current
candidate.

Confirm the current branch, commits, diff, and tree still match the reviewed
candidate. Re-read the handoff artifacts and any spec/plan documents from disk
even if they appeared earlier in the conversation — the user may have edited
them since. Missing/stale review evidence or undeclared candidate changes are
**SHIP BLOCKED**.

Use `/review`'s independent-verification status:

- `NOT REQUIRED` is valid when REVIEW recorded that decision for this candidate;
- `PASS` is required when REVIEW required `/test`;
- `PASS (fix diff)` or `NOT RUN (fix round)` is valid when that fix round
  left no open BLOCKER or REQUIRED finding. No full-depth `/test` or closing
  round is needed (ADR 0153, 0154).

Use `/review`'s weakened-test result: **Weakened tests: none found**, or every
listed entry resolved as a finding or a stated reason. A missing result or
**Weakened tests: Not verified** is **SHIP BLOCKED** (ADR 0078).

Run the ledger check with `--ship` on the current tree
(`../references/ticket-ledger.md`):

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-ledger.py <TICKET> --ship
```

For external task packets, read the designated tracker and record the source
and status of each active task. Append `--tracker-done T001` once per verified
Done task, using its actual ID. Missing evidence blocks release.

Any failure or exit 2 is **SHIP BLOCKED**. Require committed ticket records,
approved spec and plan, an exact spec pin, completion of every active task,
no Open items and no untracked deferred work. Report warnings.

`/release` never decides an open item itself. It may set an `OPEN-###`
disposition only when a recorded owner decision backs it. That is a `DEC-###`
in the approved spec, or the owner's answer to the question below. Quote the
`DEC-###` id, or the owner's words with the date, in the disposition. Put every
other `Open` item to the owner before the verdict: one
question per item, labelled with its `OPEN-###` id, with what it means for the
release and your recommendation. Until the owner answers,
the item stays `Open` and the result stays **SHIP BLOCKED**. A `Pending` task
handed on to a person goes the same way: ask the owner for its result in the
same message, then set the task's `Status` to `Done` and quote the owner's words
with the date in its packet. A commit that
changes only `docs/tickets/<TICKET>/<TICKET>-open.md`, `docs/tickets/<TICKET>/<TICKET>.sarif`
or such a task's packet after review leaves the reviewed code unchanged. Report it as "Ledger-only commit after review: <sha>". Any
other change is still **SHIP BLOCKED**.

Do not independently re-run the trigger matrix or substitute new inline testing
for a missing gate.

### Human time

Count what the ticket needed from a person (ADR 0112) and what it cost
(ADR 0113), and print the row for the harness's `observation-log.md`
"Per ticket" table under "Human time". The row adds time, tokens and
list-price dollars from the ticket's transcripts:

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/ticket-stats.py <TICKET>
```

Run it after §2 has written the resolutions, so the row counts them.

Print the header and the row exactly as `ticket-stats.py` outputs them, in
one table. Below it, add one plain sentence that says what the numbers mean
for this ticket, such as where the owner's time went. The owner adds the row
to the harness repository; `/release` does not write it. It never affects GO.

### Shipped-bug record

When the spec has an `## Escaped From` section (ADR 0110), the bug reached
the base branch once already. After GO, print under "Shipped-bug record" the
row for the harness's `observation-log.md` "Shipped bugs" table (found, the
ticket that shipped it, the bug, this fix's commit, the layer, why it
missed). Also print the eval command for the fix:
`python3 tools/evals/eval.py bugs add --repo <project> --from-log <fix sha> --defect <term>`.
The owner adds both to the harness repository; `/release` does not write them.

### Risk

Carry `/review`'s **Risk · Depth** line forward (ADR 0106) and put it at the
top of the report. Say what the owner should read before merging, from the
depth's row in `../references/risk-tiers.md`: the summary, the diff, or every
changed file and a second person. A missing Risk line is **SHIP BLOCKED**.
At Deep, read `/review`'s **Deep evidence** line. Missing risk-based mutation evidence (probes or an evidenced no-target result) is **SHIP BLOCKED** too,
and so is a missing full-suite run when its `suite-scope.py` output said the
suite was due (ADR 0154). After a converged fix round, the line still holds the
last full VERIFY PASS before the fix rounds. A review report saved before the
line existed has none: read the same evidence from the `/test` handoff when it
holds the full VERIFY PASS, or run `/review` again. A `PASS (fix diff)` carries scoped mutation evidence and any suite-wide test-infrastructure verification due on that fix; a `NOT RUN (fix round)` needs no mutation probes (ADR 0153, 0154). For a suite-wide test-infrastructure fix, check the matching full-suite evidence from BUILD or VERIFY before GO.

### Paths that always need a person

Carry `/review`'s "Always a person" result forward (ADR 0096). When it lists
files, put them first in the report, under "Read these yourself", with the
reason each matched. GO stays the user's decision; the warning makes sure the
user reads those files before merging. A missing or Not verified result is
**SHIP BLOCKED**.

### Current base

Check that the candidate still passes on the current base, as a merge queue
would (ADR 0095). The candidate itself is not touched: the script merges the
base into a scratch worktree, runs the plan's integrated verification commands
there, and removes it.

```bash
~/.claude/skills/code-review-and-quality/scripts/base-check.sh \
    --base <base ref> [--setup "<worktree setup command>"] -- "<integrated command>" ...
```

`<base ref>` is the upstream of the base branch
(`git rev-parse --abbrev-ref <base branch>@{upstream}`), or
`origin/<base branch>` when it has none.

Take the commands from the plan's Verification Strategy (Integrated), and the
setup command from the project's `CLAUDE.md` when a fresh worktree needs one
(dependencies, environment). Pass each command as written. Leave out a command
that changes files, such as a formatter (`pint --dirty`): in a clean merge it
checks nothing. Record "formatter: covered by the pre-commit hook" for it. A
check variant you build yourself (`pint --test`) ignores the project's own
excludes and rules (LD-706).

- Exit 0: record the result line ("Base: current" or every check passing).
- Exit 1: a merge conflict or a failing check is **NO-GO**. The next command
  is `/build <TICKET> base merge`. A failure listed in the project's
  known-failures file is pre-existing; say so.
- Exit 2: **SHIP BLOCKED** with the error; the check did not run.

## 2. Resolve findings

Carry REVIEW findings forward unchanged. Their dispositions are defined once,
in `../references/findings.md` §Dispositions.

- every **BLOCKER** must be resolved before GO: fixed, or — for a finding the
  reviewer marked low-confidence (suspected) — refuted with recorded evidence
  that addresses its specific failure scenario. Low confidence alone never
  waives a BLOCKER, and refutation evidence comes from the resolution loop
  (`/build` or the user) or from `/review`'s independent verification
  (a REFUTED verdict with `file:line` evidence), not from `/release` itself;
- every **REQUIRED** finding must be fixed, refuted with recorded evidence that
  addresses its specific claim, explicitly accepted as risk, or deferred with a
  concrete reason. Refutation is the resolution for a false positive; do not
  record one as an accepted risk, which attributes to the release a risk it
  does not carry. Unlike a BLOCKER, a REQUIRED finding may be refuted at any
  confidence, but the evidence — not the reviewer's own uncertainty — is what
  resolves it, and it comes from the resolution loop, not from `/release` itself;
- a finding `/review` closed as **answered** keeps that resolution: the
  approved spec already answers it, or it restates the owner's own request.
  It needs the `REQ-###` or `DEC-###` line that answers it, and code that
  matches that line. It is not a refutation: the finding's claim may be true.
  A BLOCKER is never resolved as answered;
- a finding that asks for a check in a browser is resolved by `/test`'s
  executed evidence for it (`/review` §4). Only when the verifier could not
  run the check does it go to the owner;
- **ADVISORY** findings do not block shipping.
- A finding marked **pre-existing** does not block at any disposition. List it
  under follow-ups with where it is tracked: a ticket, or an observation-log
  row. A pre-existing BLOCKER with no tracked follow-up is NO-GO.

An unresolved BLOCKER is **NO-GO**: only a fix or recorded refuting evidence
resolves it. An unresolved REQUIRED finding is **SHIP BLOCKED**: put it to the
owner in the same question as the `Open` items (§1), with the choices fix,
accept the risk, or defer with a reason. Record the owner's words and the date
with the resolution.

Write each finding's resolution into the review SARIF file
(`properties.resolution`) with `review-sarif.py resolve <TICKET>
<ID>=<resolution> ...` (`/review` §1). It writes the newest round that holds
the id; pass `--approach <a> --round <n>` for an earlier one. The resolutions are `fixed`,
`refuted`, `answered`, `accepted`, `deferred`, `follow-up` for a tracked
pre-existing finding, or `open`.
ADVISORY findings the author declined are `declined`. A one-line `A-#`
ADVISORY finding of a `Scope: diff` review has no SARIF result and no
resolution to write. Never write `refuted`
for an `answered` finding: `refuted` means the claim is false, and
`answered` means the spec or the owner already settled it. `answered` comes
from `/review` only; `/release` never gives it to a finding itself. `review-noise.py`
counts these to show which reviewers raise findings that end as fixes and
which raise noise (ADR 0093). It counts `answered` apart, as neither. Commit
the file, with any ledger change, as a ledger-only commit (ADR 0120).

Then check whether this ticket's findings repeat a class from earlier tickets
(ADR 0105):

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/review-noise.py --repeats
```

For each listed class that this ticket also raised, propose one change under
"Fix at the source", with the exact text. Choose the first that fits:

1. a rule in the project's own linter or static analyser, when it can catch
   the class (name the rule and the config file);
2. a shared test the project's suite runs, when a test can catch the class:
   a dataset every new endpoint's test uses (bad ids, overflow, wrong types),
   or an architecture test (name the file and the first use). `/build` runs
   it, so the class is caught before review (ADR 0135);
3. a REVIEW.md "Always check" line, when it is a project convention a
   reviewer must check;
4. a CLAUDE.md line, when it is how code gets written in this project;
5. a REVIEW.md "Do not report" line, when the class is mostly refuted.

The owner accepts or declines it. Never edit REVIEW.md, CLAUDE.md or the lint
config from `/release`; an accepted change is its own ticket or commit. A
proposal never blocks GO.

A production fix returns to `/build`. Select verification and reviewers using `../references/fix-routing.md`. Accept a reconciled observation or citation attached to the existing review.

## 3. Requirement evidence

For each active `REQ-###`, carry forward the implementing change and verification
from the reviewed candidate. Check each MUST/MUST NOT and each SHOULD/SHOULD NOT
or its stated exception. For explicitly preserved behavior, cite its passing
tests. MAY clauses and withdrawn requirements need no separate proof.

Missing implementation or proof means **NO-GO**. Route the specific gap to
`/build` or `/test`, unless the requirement is
withdrawn from the spec through `/spec` with re-approval.
Risk acceptance cannot substitute for missing requirement evidence.

## 4. Release-readiness attestations

Record `PASS`, `FAIL`, or `BLOCKED` with evidence for:

- **Infrastructure** — required env/config present; migrations/deploy ordering
  safe; flags have defaults/owners; monitoring exists for meaningful new risk.
- **Documentation** — README/changelog/ADR/runbook updated when the change
  actually requires them. If the project has a C4/Structurizr workspace
  (`*.dsl`), it is updated when the change adds, removes or renames a
  module, container, external system, or cross-boundary relationship
  (queue, webhook, provider API). The updated DSL must pass Structurizr
  `validate`. A stale workspace is `FAIL`; update it with `c4-architecture`.
- **Feature flag** — for new user-facing or risky behavior, the flag that
  hides it and how to turn it off; or why it ships without one (ADR 0101).
  A change that touches an "Always a person" path or migrates data and ships
  without a flag needs that reason stated, not assumed. `PASS — not
  applicable` covers changes with no new behavior: a refactor, docs, tests.

Use `PASS — not applicable: <reason>` when an axis genuinely does not apply.

## 5. Rollback

A concrete rollback plan is mandatory before GO. "Revert the commit" is enough
only when that is genuinely sufficient and safe.

## 6. Decision

GO requires:

- every outstanding static-analysis release check from the reviewed handoff
  has a passing result for the release candidate. A remaining failure is
  NO-GO even when the base is unchanged; missing proof is SHIP BLOCKED;
- unchanged reviewed candidate (a ledger-only commit is reported, §1);
- the current-base check passing, or the base unchanged;
- independent verification satisfied exactly as REVIEW required;
- no unresolved BLOCKER, except a pre-existing one tracked as a follow-up;
- `check-ledger.py --ship` passing;
- every spec requirement carrying both implementation and verification evidence;
- every REQUIRED finding resolved (fixed, refuted or answered), explicitly
  risk-accepted, or deferred with a concrete reason; a pre-existing one is a
  follow-up;
- release-readiness attestations passed;
- concrete rollback plan;
- explained working-tree state.

Return:

```markdown
## Ship Decision: GO | NO-GO | SHIP BLOCKED

**Risk: [Low | Medium | High] — [reason] · Depth: [Quick | Standard | Deep]** — before merging, read [the summary | the diff | every changed file, with a second person].

### Read these yourself
- [file] — matches `[glob]` in REVIEW.md "Always a person" (or: none)

### Blockers
- ...

### Required findings / refutations / accepted risks
- ...
- Answered: [ids] — the spec or the owner's request already settles them (or: none)

### Pre-existing findings (follow-ups)
- [id] [disposition] — tracked in [ticket or observation-log row]

### Fix at the source
- [class] — [N] tickets; [lint rule | shared test | REVIEW.md line | CLAUDE.md line | Do not report]: "[proposed text]" (or: none)

### Human time
[ticket-stats.py header and row, exactly as printed]

[One sentence: what these numbers mean for this ticket.]

### Shipped-bug record
- [observation-log row] · eval: `python3 tools/evals/eval.py bugs add --repo [project] --from-log [fix sha] --defect [term]` (or: not an escaped bug)

### Requirement evidence
- REQ-001: [implementing change] / [verification evidence]

### Release-readiness
- Infrastructure: ...
- Documentation: ...
- Feature flag: [flag name and how to turn it off | none, because ... | not applicable]

### Rollback plan
- Trigger conditions: ...
- Procedure: ...
- Recovery target: ...

### Candidate
- Base check: [Base: current | merged clean, checks pass]
- Branch:
- Commits:
- Diff/status:
```

GO is a readiness verdict only. It does not authorize push, tag, deploy,
release, protected-branch mutation, or history rewriting.

## 7. Next steps

After the verdict, ask the owner one multi-select question:

1. send the selected ADVISORY findings to `/build` as a fix round, listed by
   id (a SARIF id, or an `A-#` line quoted verbatim) with the recommended
   action. Route its actual diff using `../references/fix-routing.md`.
   Mark each pre-existing finding as pre-existing, and recommend a follow-up
   ticket for it instead (`build.md` §Review fixes);
2. group remaining advisories in a follow-up Jira ticket. Offer a draft from the saved review with each round, finding ID, location and recommendation. On selection use Jira intake, then record the created key against the included findings. Keep unfiled items visible in the handoff; a draft alone is not a filed ticket;
3. post the ship summary as a comment on the Jira ticket.

After GO, recommend option 2, unless an advisory changes behavior a user
sees. A fix round repeats review, and its fixes raise new advisories: LD-706's
three rounds after GO took it from $93 to $164.

Do nothing until the owner selects. With no selection, stop. A fix round
makes a new candidate, so this verdict no longer applies to it.
