---
description: Conduct independent review of a candidate that /test has verified
argument-hint: "[ticket, commit range, PR, diff, task, or feature]"
---

`/review` is the independent **REVIEW** gate after `/test` (ADR 0132). It
decides which review personas run.

It reports findings. `/release` owns the release verdict.

Before returning any terminal result, save the complete report as `review` per `../references/target-selection.md` §Gate handoffs. This applies to every exit, including blocked and repair paths.

## 1. Establish the candidate

Resolve the target per `../references/target-selection.md`, and announce it ("Using: <target>") before anything else.

Set the review scope (`../references/findings.md` §Scope): `Scope: wide` when
the owner explicitly requests a wide audit with `wide`, `Scope: diff` otherwise. Follow reachable callers under diff scope. Never recommend a wide pass as a routine ticket stage. Every reviewer packet in this
review carries that line, the blind one included.

For an observation or editorial attachment to a completed review, use the prior handoff and reconciliation in `../references/fix-routing.md`. For a new review require `/build`'s **BUILD COMPLETE** message from one of the valid sources in
`../references/target-selection.md` §Gate handoffs and record its candidate
identity. Inspect the current branch, commits, diff, and tree state. Re-read
spec/plan/task artifacts from disk even if they appeared earlier in the
conversation — the user may have edited them since.

The current candidate may differ from BUILD only by passing test-only commits
that `/test` declared in a **VERIFY PASS** for this exact current candidate.
Confirm those commits contain only tests, fixtures, test configuration, or
the `Status` line of a task handed on to `/test`.

Any production change after BUILD, undeclared post-BUILD commit/change, stale
VERIFY result, ambiguous scope, or undeclared working-tree change is **REVIEW
BLOCKED**.

Check the candidate against the current base before any reviewer runs
(ADR 0166). Run it in every round:

```bash
~/.claude/skills/code-review-and-quality/scripts/base-check.sh --base <base ref> --merge-only
```

`<base ref>` is the upstream of the base branch:
`git rev-parse --abbrev-ref <base branch>@{upstream}`. When it has none, use
`origin/<base branch>`. The remote is not always named `origin`.

- Exit 0: record its `Base:` line in the report. `/release` still runs the
  integrated checks on the merged base.
- Exit 1: the base conflicts with the candidate. Return **REVIEW BLOCKED**
  and list the files. The next command is `/build <TICKET> base merge`.
- Exit 2: record **Base: Not verified** with the error and continue.
  `/release` repeats the check.

Standalone review may still be performed when directly requested, but it is not
the pipeline REVIEW gate.

For reviewed candidates, classify the change with `../references/fix-routing.md` before counting or dispatching. For an evidence attachment, reconcile the prior BUILD and REVIEW handoffs with the permitted changes there and update that round directly.

Count the review round from the ticket's one SARIF file (ADR 0145):

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/review-sarif.py round <TICKET>
```

It prints `approach=<a> round=<n> counted=<c>`. When it reports old
per-round files, run its `merge <TICKET>` command, commit the result alone,
and count again.

Round 1 reviews the whole candidate. A later round reviews a fix (§3 Later
rounds). The first round of a new approach is a later round too when every
commit after the last `reviewedCommit` comes from `/build <TICKET> review
fixes` or touches only the ticket's SARIF file or open-items ledger: it
reviews that fix. A ticket-wide count of five or more triggers a decision before dispatch (ADR 0169).
Read `latest <TICKET> --all --open --blocking`. Show remaining release blockers,
which fixes introduced new failures, and the smallest viable repair. Give each
offered fix or design its route line (`../references/fix-routing.md`). Stop unless
the owner selected a specific fix or changed design against this ticket-wide state.
Carry that decision from the fix build into its review. Use `--new-approach` on
the first round of a changed design to label it. The ticket-wide count continues.

## 2. Independent-verification gate

Carry outstanding static-analysis release checks from the BUILD and VERIFY
handoffs into the saved review report, with their evidence.

For an initial or redesigned candidate, require `/test`'s result for this exact candidate. For repairs use the fix-round rule below.

- **VERIFY PASS:** record **Independent verification: PASS**. This also
  covers the test-only commits it declared.
- **VERIFY NOT REQUIRED:** check the exemption against
  `../references/verification-triggers.md`. When it holds, record
  **Independent verification: NOT REQUIRED** and use `/build`'s verification
  evidence. When it does not, return **REVIEW BLOCKED** with `/test` as the
  next step.
- **Fix round** (a later round, including the first round of a new approach
  as §1 defines it, whose new commits are named repairs from BUILD, plus the test-only commits a VERIFY PASS
  (fix diff) declared): use the repair route. With a
  **VERIFY PASS (fix diff)** for this candidate, record **Independent
  verification: PASS (fix diff)**. When `../references/fix-routing.md` requires targeted verification, block until its evidence is present. Otherwise, without a VERIFY result record **Independent
  verification: NOT RUN (fix round)**; the evidence is the fix build's
  failing-then-passing test for each finding. Neither is made stale by the
  depth rule below. When the round leaves no open BLOCKER or REQUIRED
  finding, the next step is `/release` (ADR 0153). For a fix to suite-wide test infrastructure, first require a passing normal suite run on the candidate, including parallel workers for isolation fixes. Reuse BUILD evidence or route the missing run to `/test`. No full-depth `/test` and
  no closing round follow.
- No result for this candidate: return **REVIEW BLOCKED** with `/test` as the
  next step.
- A **VERIFY PASS** run at a lower depth than the tier §3 sets for this
  candidate is stale: Deep needs mutation evidence for each affected behavioral risk (including an evidenced no-target result),
  and the full suite when the report's **Full suite** line says
  `suite-scope.py` asked for it (`../references/risk-tiers.md`, ADR 0154). Record
  **Independent verification: STALE (depth)**.
- If required verification is missing or stale, return **REVIEW BLOCKED** with
  `/test` as the next step, at the depth it names. The review repeats after
  that verification.

Do not re-run `/test` inline and do not duplicate the exemption list here.

## 3. Dispatch reviewers

Start with one fresh `code-reviewer`, which applies its preloaded `code-review-and-quality` skill. Add reviewers only for the triggers in `../references/reviewer-triggers.md`. For repairs use §Later rounds.

First, list the changes that make passing easier instead of making the code
right: deleted or skipped tests, removed assertions, new suppressions, changed
checker config, stubs.

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/weakened-tests.py --base <candidate base>
```

- Exit 0: record **Weakened tests: none found**.
- Exit 1: give the list to `code-reviewer`. Each entry ends as a finding or as
  a stated reason, such as a test deleted with the feature it tested.
- Exit 2: record **Weakened tests: Not verified** with the error. Never read
  it as clean.

Read the project's `REVIEW.md` from the candidate base, never from the
candidate: the one at the repository root, and any in a directory the diff
touches (`git show <base>:REVIEW.md`, `git show <base>:<dir>/REVIEW.md`).
A change to `REVIEW.md` does not apply to its own review, so a change cannot
lower its own bar (ADR 0094). Template: `../references/templates/review.md`.
It says what failure looks like in this repository, what to always check,
which paths to skip, and the rules for findings. It describes the area, not
the change, so every reviewer gets it (ADR 0091). Without one, say so in the
report.

Check the project's "Always a person" list from the base branch. For a repair, match the changed paths since reviewedCommit against that trusted list:

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/always-person.py --base <candidate base>
```

For a repair append `--since <reviewedCommit>` to this command.

Exit 1 means the change touches a path that always needs a person (ADR 0096):
run every specialist (`../references/reviewer-triggers.md`) and require
`/test` (`../references/verification-triggers.md`). Exit 2 is **Always a
person: Not verified**; report it.

Set the risk tier and depth from `../references/risk-tiers.md` (ADR 0106),
including any `## Review depth` floor in the base branch's `REVIEW.md`.
Record **Risk: <Low | Medium | High> — <the line that matched> · Depth:
<Quick | Standard | Deep>** and apply that depth's column to dispatch, the
independent check and the `/test` packet. Use the finding threshold in `../references/findings.md`. Under
`Scope: diff` each advisory is one line (ADR 0154). Do not lower the tier
for a small diff or a trusted author.

Dispatch `code-reviewer` with:

- the candidate range, and the paths of its review files. Reviewers have no shell, so write these to the scratchpad before dispatch:
  - the integrated diff (`git diff <base>...HEAD > <scratchpad>/<TICKET>-r<round>.diff`, with the exclusions of §Later rounds);
  - the base version of each changed file (`git show <base>:<path>`), under `<scratchpad>/<TICKET>-r<round>-base/<path>`; a file the candidate adds has none;
  - for each other repository the ticket changes, a diff of every path the ticket's commits touch there: `git diff <parent of the first ticket commit>..<last ticket commit> -- <paths>`. Other tickets' commits inside that range stay in it. Never build it only from the commits that carry the ticket key;
- the project's `REVIEW.md`, when there is one;
- for a bug fix, the plan's Root-Cause Trace section (ADR 0097), which
  `code-reviewer` walks against the code;
- a one-line goal;
- the relevant acceptance criteria with IDs, plus any explicit exclusion or approved trade-off that constrains the changed behavior;
- the build/verify evidence needed to understand what was checked;
- the weakened-test list, when there is one.

When triggered, dispatch `blind-reviewer` with **the integrated diff and nothing else**, except
the project's `REVIEW.md`, which describes the area rather than the change,
and the scope line. No
goal, no acceptance criteria, no build evidence, no ticket id in the packet
text. Assembling this packet is a deliberate act of withholding: everything you
naturally reach for is exactly what must not go in. A reviewer told what the
change is for reads the code as confirming it, which is what `code-reviewer`
is for; this one asks only what the code does.

Do not send any reviewer the full spec, the plan, or another reviewer's
output.

When the cross-model reviewer is triggered, pipe the code reviewer's packet,
with `REVIEW.md`, to

```bash
~/.claude/skills/code-review-and-quality/scripts/cross-model-review.sh --checkout <checkout>
```

in the same batch as the reviewers. Its `XM-#` findings are a reviewer's
findings. Exit 3 means `codex` is not installed: no model runs, and you
record **Cross-model: skipped (no codex)**. Exit 2 means it failed: record
**Cross-model: Not verified** with the error.

Before declaring a reviewer hung, check for suspend and resume during its
run if system logs are available. After resume, check for new output or
progress. A resume alone does not establish progress. The cross-model
run keeps its original 30-minute limit (`CROSS_MODEL_TIMEOUT_SECONDS`).
Treat a timeout as exit 2.

Give each triggered specialist the code reviewer’s packet and the project's `REVIEW.md` too. Give `distributed-systems-reviewer` the plan's
Failure Modes table as well, when the plan has one.

Dispatch every reviewer at once (ADR 0133), and wait for every report before
you continue (`AGENTS.md` §Agent orchestration). Reviewers form judgments
independently; do not pass one reviewer's findings to another — least of all
`code-reviewer`'s to `blind-reviewer`.

### Later rounds

From round 2 the candidate fixes earlier findings. Review the fix, not the
whole change again. The last reviewed commit is the `reviewedCommit` that
`review-sarif.py latest <TICKET>` prints. Leave `docs/reviews/` out of every
diff a reviewer gets (`git diff <sha>..HEAD -- . ':!docs/reviews' ':(exclude,glob)docs/tickets/*/*.sarif'`).

- Dispatch one fresh `code-reviewer` with the repair diff, named findings and previous evidence. Write the repair diff and the base files to the scratchpad, as in round 1, with `reviewedCommit` as the base. Require it to check the original failure through its caller and any regression introduced by the repair. Apply `../references/fix-routing.md` to decide which additional reviewers and checks the repair requires. Keep the initial blind packet restrictions whenever that reviewer runs.
- List every new ADVISORY finding as a one-line `A-#` entry, as in round 1
  (ADR 0154). Report no pre-existing finding unless the scope is `wide`.
- Run the weakened-test guard and the ledger check on the whole candidate, as
  in round 1. Run the guard a second time with `--base <reviewedCommit>`: a
  test that a repair deletes from a file new on the branch is invisible
  against the candidate base.

## 4. Report

Every finding carries the disposition its reviewer gave it: BLOCKER,
REQUIRED or ADVISORY, as defined in
`../references/findings.md` §Dispositions. Report it
unchanged; change one only with a stated reason.

Under diff scope, tie each required fix to a reachable change in caller behavior,
a protected invariant or an explicit repository requirement. Record general
hardening as optional. Group repeated advisories by location and recommendation
across rounds and reference the original item. Create a backlog entry only on request.

Read the ticket's open items (`../references/ticket-ledger.md`). In the
first round, settle every `Open` item, whichever stage it names or none. In a
later round, settle each one that is still `Open`:

- one that review evidence settles: record that evidence in the item;
- one that needs a browser observation: route it to `/test` as below;
- any other: ask the owner in this report, with the item id, its meaning and
  your recommendation.

An open item blocks `/release`, so the owner hears of each one here first.

For a missing browser observation, name the page, steps and expected result. Route only that check to `/test` and attach its evidence under `../references/fix-routing.md`. A blocked attempt stays open with the reason and goes to the owner.

When dispatched, `blind-reviewer` also returns two things no other reviewer produces, and both
are yours to resolve because you are the only participant holding the diff
*and* the intent:

- **"What this change appears to do"** — its reading of the diff without the
  goal. Compare it against the actual goal. A material mismatch is a finding in
  its own right at the disposition the gap warrants: either the code does not do
  what was asked, or it does but says so badly enough that a careful reader
  cannot tell.
- **Intent-dependent findings** — where correctness genuinely turns on
  information the reviewer was not given. Settle each against the acceptance
  criteria you hold: close it as `answered`, or promote it to its warranted
  disposition when the criteria confirm the defect. Never pass one through
  unresolved; an unresolved intent-dependent finding is work you skipped, not a
  finding you reported.

A finding of any reviewer resolves as `answered` when the approved spec already
answers it, or when it restates what the owner asked for. Name the `REQ-###`
or `DEC-###` line that answers it, and confirm the code matches that line.
`answered` is not `refuted`: `refuted` means the claim is false. A BLOCKER
never resolves as `answered`; it follows §Independent check and `/release`.

Every finding keeps a stable id, source, disposition, confidence,
file/location, and resolution state. Confidence travels with the
finding so `/release` can distinguish a confirmed BLOCKER (resolved only by a fix)
from a suspected one (resolvable by a fix or by recorded refuting evidence).

### REVIEW.md checklist

When the project has a `REVIEW.md` with "Always check" rules, `code-reviewer`
answers each one in its checklist (ADR 0103). Compare the checklist with the
rules. Send a missing or unanswered rule back to `code-reviewer` once, with
only that rule and the diff. If it is still missing, report "REVIEW.md not
followed: <rule>" as a REQUIRED finding with the id `RULE-#`.

### Independent check

Select findings per `../references/risk-tiers.md`. Keep each BLOCKER’s
independent check. For a Standard or Deep REQUIRED finding, cite the existing
candidate reproduction or conclusive code/rule evidence when it settles the
claim. Record “established by evidence” with that citation. A disputed claim
or an unresolved failure path still needs a fresh independent check.

Group aliases and check each failure scenario once. Give a fresh checker the
candidate range, relevant hunks, base rules and claims. Use `blind-reviewer`
for CODE and GAP findings (withhold intent), `code-reviewer` for BLIND and XM findings, and a
fresh matching specialist for SEC or DIST. Batch related scenarios and record
a verdict with evidence for each. Each verdict also answers "reachable today?"
and applies `../references/findings.md` §Reachability.

- **CONFIRMED** — the failure scenario follows from the code. Record the
  confidence as high.
- **REFUTED** — the code prevents it. Keep the finding and its disposition,
  record the confidence as low, and attach the refuting evidence.
- **UNSURE** — leave the finding as it is.

REFUTED needs proof from the code: quote the line that contradicts the claim,
show the type, constant or invariant that rules it out, or cite the guard in
this diff. A scenario that needs realistic state is not refuted for being
unlikely: a race, a rare but reachable path, a cold cache, a missing optional
field, a retry after a partial failure. Answer UNSURE for those.

In a repair round, independently check new qualifying findings only. The fresh repair reviewer checks named resolutions. Skip the separate gap sweep on that route.

### Sweep for gaps

At Deep on the initial round, name the high-risk path that still lacks review
evidence after independent checks. If one remains, give one fresh
`code-reviewer` the integrated diff, base `REVIEW.md`, that question and
the deduplicated finding list. Return up to eight new `GAP-#` findings.
Apply the same independent-check rules to them. Otherwise record why the
sweep was skipped. Repair rounds use §Later rounds.

### Stale instructions

Check that the change leaves no instruction line pointing at a file or script
it deleted or renamed (ADR 0098):

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/stale-instructions.py --base <candidate base>
```

Report each hit as a REQUIRED finding with the id `STALE-#` and its
`file:line`. Exit 2 means the check did not run: record **Stale
instructions: Not verified**.

### Stale pointers

Check that the `path:line` pointers in the ticket's spec, plan and todo still
cite the lines they named (ADR 0173):

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/stale-pointers.py --base <candidate base> <TICKET>
```

Check the claim at the cited symbol. Ignore line movement alone when the
symbol still proves the claim and no exact line is required. Report a deleted
or misleading target or wrong required line as REQUIRED with ID `PTR-#`
and the document line. Inspect uncertain hits against the code. Batch citation-only
repairs under the editorial route in `../references/fix-routing.md`, check
the corrected targets and pin, and attach evidence to the same round.
Exit 2 means **Stale pointers: Not verified**.

### Ledger

Check that the ticket's records still agree
(`../references/ticket-ledger.md`):

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-ledger.py <TICKET>
```

Report each FAIL as a REQUIRED finding with the id `LEDGER-#`. Report each
warning as an ADVISORY finding. Exit 2 means the spec was not found: record
**Ledger: Not verified**.

Report, starting with one count line before anything else (ADR 0099):

- `**Findings: N BLOCKER · N REQUIRED · N ADVISORY**`, adding `· N pre-existing`
  when there are any; or `**Nothing to fix.**` when every count is zero;
- ticket-wide open BLOCKER and REQUIRED groups, with approach, round and aliases,
  from earlier SARIF runs (when present, `review-sarif.py latest <TICKET> --all --open --blocking`) plus this round.
  Reconcile recorded fixes against the candidate and persist supported resolutions.
  Apply the release rules for pre-existing findings and tracked follow-ups. A declined new BLOCKER still prevents release. Use `resolve --approach <a> --round <n>` with ticket and IDs to distinguish repeated IDs. Surface that decision immediately.
  “Nothing to fix” requires an empty current round and no unresolved release finding;
- the scope: `Scope: diff` or `Scope: wide`;
- the review round, and for a later round the commit it was reviewed from;
- candidate branch/diff scope;
- BUILD candidate and any accepted post-BUILD test-only commits;
- **Independent verification: NOT REQUIRED | PASS | PASS (fix diff) | NOT RUN (fix round) | STALE (depth)**;
- **Risk: <tier> — <reason> · Depth: <depth>** (ADR 0106);
- at Deep, **Deep evidence: <mutation evidence> · Full suite: <the VERIFY
  report's line>**, from the full VERIFY PASS. A later round copies the line
  of the round before it unchanged;
- required-reviewer list and trigger decisions;
- whether the project has a `REVIEW.md`, and which ones were used;
- the "Always a person" result: no list, no match, or the matched files;
- the REVIEW.md checklist: every "Always check" rule answered, or the
  `RULE-#` findings;
- the stale-instructions result: **Stale instructions: none found**, the
  `STALE-#` findings, or **Not verified**;
- the stale-pointers result: **Stale pointers: none found**, the `PTR-#`
  findings, or **Not verified**;
- the weakened-test result, and how each listed change was resolved;
- the ledger result: **Ledger: clean**, the `LEDGER-#` findings, or
  **Ledger: Not verified**;
- the open items: **Open items: none**, or one line per `OPEN-###` with how it
  was settled, or the question and your recommendation;
- the independent-check verdict of every checked finding, with its evidence;
- the gap sweep: the `GAP-#` findings, **Gap sweep: none found**, or
  **Gap sweep: not run** with the reason it was skipped;
- all findings with canonical disposition, each tagged with the `REQ-###` it
  bears on when it bears on one, in the form below;
- **requirement evidence**: one line per `REQ-###` in the spec — the change that
  implements it and the verification that proves it, or an explicit statement
  that one of those is missing. `/release` returns NO-GO on a missing entry, so report the
  gap rather than leaving the requirement off the list.

Write the findings so the owner can act on them without the code open:

- Keep every finding and its id. Never drop or merge one away.
- Group duplicates across reviewers under one primary id with its aliases:
  `CODE-5 = BLIND-7`. The disposition and the resolution apply to all of them.
  The group takes the highest disposition among them; say "raised: duplicate
  of <id>" for any finding it raises. Never lower one, except under
  `../references/findings.md` §Reachability. Apply that rule before you raise
  a group: an unreachable finding raises no other.
- Each line says, in plain words: what a user or developer would notice, the
  recommended action, and the choice it asks of the owner (or "none").
- An ADVISORY finding carries a recommendation too. Under `Scope: diff`, list
  the one-line ADVISORY findings last, under **Advisory (optional, one line
  each)**, in every round,
  numbered `A-1`, `A-2` within this report so the owner can name one.
  An advisory whose fix adds a code path, test or config states that cost:
  `A-3 · add a 415 s timeout check (+1 branch, +1 test)`. Doc and test
  hygiene advisories need no cost.
  Group only genuine duplicates. Two distinct findings on the same line each get an entry. Reconcile the report with every dispatched reviewer before saving it. Show which advisories the owner selected for this repair or for a follow-up ticket. Keep undecided items visible in the handoff.
- Put the findings the spec answers, or that restate the owner's request, in
  one line: `Answered: CODE-4, BLIND-2 (REQ-003, DEC-005)`.

Example: `CODE-1 = BLIND-12 · REQUIRED · An import of 50k rows takes about
a minute with no progress shown. Fix: add a progress bar. Your choice: fix
now, or accept and measure after release.`

Also write every finding as SARIF 2.1.0 (under `Scope: diff`, the BLOCKER and
REQUIRED findings only), so code-scanning tools can read the
review (`../references/findings.md` §Review SARIF). Write this round's runs to
a scratch file, then append them to the ticket's file:

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/review-sarif.py add <TICKET> <round-file> --commit $(git rev-parse --short HEAD)
```

Never add `--closing`: closing rounds are gone (ADR 0153). The flag stays
only to read older records.

Each id stays its own SARIF result. Record a group's aliases in each member's `properties.aliases`.

Give every finding a `class` (`findings.md` §Review SARIF). List the names already in use
first, and reuse one when it fits:

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/review-noise.py --classes
```

Commit `docs/tickets/<TICKET>/<TICKET>.sarif`, with this round's ledger and spec changes,
in one docs-only commit: `review: <TICKET> round <n> findings`
(`../references/ticket-ledger.md`, **Commits**). Its `reviewedCommit` is the commit before this one (ADR 0120). Give
its path in the report. The markdown report stays the gate artifact; the SARIF file is a copy
of its findings for tools.

Record the next command in the review handoff. Send open required repairs to `/build <TICKET>`, outstanding observations to targeted VERIFY, and a converged candidate to `/release`, including when this round recorded
`PASS (fix diff)` (§2, ADR 0153).

After REVIEW, reconcile candidate changes under `../references/fix-routing.md`. A production fix returns to BUILD and follows its repair route.
