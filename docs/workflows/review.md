# `/review`: independent review of a verified candidate

**Status:** in use on `main`. The deterministic checks pass. The live gate
cases have not run on the current text.
**Scope:** from a verified candidate to a findings report and the ticket's
SARIF file. `/review` reports findings. It gives no release verdict.
**Previous stage:** [test.md](test.md). **Next stage:** [release.md](release.md).

This page is a map for maintainers. The linked files hold the rules.

## Flow

```mermaid
flowchart TD
  U[Owner: /review TICKET] --> C{Candidate matches BUILD plus declared test commits?}
  C -->|no| RB[REVIEW BLOCKED]
  C -->|yes| M{base-check.sh --merge-only}
  M -->|conflict| RB
  M -->|clean or current| K[Count the round from the SARIF file]
  K -->|fifth round or later| O[Owner selects a fix or a changed design]
  O --> V
  K --> V{VERIFY result for this candidate and depth?}
  V -->|missing or stale| RB
  V -->|valid| W[weakened-tests.py, REVIEW.md from the base, always-person.py]
  W --> T[Risk tier and depth]
  T --> D[code-reviewer, plus each triggered reviewer, all at once]
  D --> I[Independent check of each BLOCKER and qualifying REQUIRED]
  I --> G[Gap sweep at Deep on round 1]
  G --> S[stale-instructions.py, stale-pointers.py and check-ledger.py]
  S --> R[Report, SARIF append, docs-only commit]
  R -->|open BLOCKER or REQUIRED| B["/build TICKET"]
  R -->|browser observation missing| Q[Targeted /test]
  R -->|converged| N["/release"]
```

The main session runs `/review` and dispatches every reviewer in one batch.
No reviewer sees another reviewer's output.

## Who does what

| Owner | Responsibility | Limit |
| --- | --- | --- |
| Main session | Candidate identity, the verification gate, packets, the independent check, the report, the SARIF file | Never lowers a disposition. Runs no `/test` inline |
| `code-reviewer` | Reviews the diff against the goal and the acceptance criteria. Answers each REVIEW.md "Always check" rule | Read-only |
| `blind-reviewer` | Reads the diff with no goal, criteria or ticket id. Reports what the change appears to do | Read-only. Runs only when triggered |
| `security-auditor`, `distributed-systems-reviewer` | Specialist review when a trigger matches | Read-only |
| Cross-model reviewer | `cross-model-review.sh`: the code-reviewer method, run by a Codex model, on CI, infrastructure or High-risk changes | Read-only. `XM-#` findings get the independent check like any other |
| Owner | Selects the repair from the fifth round. Selects advisories to fix | Explicit choice only |

## Who owns which rule

| Rule | Owner |
| --- | --- |
| The order of the run, packets, later rounds, the independent check, the report | [commands/review.md](../../claude/commands/review.md) |
| The review method | [code-review-and-quality/SKILL.md](../../claude/skills/code-review-and-quality/SKILL.md) |
| Which reviewers a change triggers | [reviewer-triggers.md](../../claude/references/reviewer-triggers.md) |
| Risk tier, depth, and which findings get an independent check | [risk-tiers.md](../../claude/references/risk-tiers.md) |
| Dispositions, scope, the finding threshold, the SARIF shape | [findings.md](../../claude/references/findings.md) |
| Repairs, fix rounds and attached observations | [fix-routing.md](../../claude/references/fix-routing.md) |
| When verification is required or exempt | [verification-triggers.md](../../claude/references/verification-triggers.md) |
| Target selection and the saved gate handoff | [target-selection.md](../../claude/references/target-selection.md) |
| The project's review rules | [templates/review.md](../../claude/references/templates/review.md) |
| The ledger and the review commit | [ticket-ledger.md](../../claude/references/ticket-ledger.md) |
| Reviewer personas | [code-reviewer.md](../../claude/agents/code-reviewer.md), [blind-reviewer.md](../../claude/agents/blind-reviewer.md), [security-auditor.md](../../claude/agents/security-auditor.md), [distributed-systems-reviewer.md](../../claude/agents/distributed-systems-reviewer.md) |
| Codex entry point | [codex/skills/review/SKILL.md](../../codex/skills/review/SKILL.md) |

## What each reviewer gets

| Reviewer | Packet |
| --- | --- |
| `code-reviewer` | The candidate range and diff, the base `REVIEW.md`, a one-line goal, the acceptance criteria with ids, the build and verify evidence, the weakened-test list. For a bug fix, the plan's Root-Cause Trace |
| `blind-reviewer` | The diff, the base `REVIEW.md` and the scope line. Nothing else |
| Specialists | The `code-reviewer` packet. `distributed-systems-reviewer` also gets the plan's Failure Modes table |

No reviewer gets the full spec, the plan or another reviewer's output.
`REVIEW.md` comes from the candidate base, so a change cannot lower its own
bar.

## The checks

```bash
~/.claude/skills/code-review-and-quality/scripts/base-check.sh --base <base ref> --merge-only   # base ref: `git rev-parse --abbrev-ref <base branch>@{upstream}`, else origin/<base branch>
python3 ~/.claude/skills/code-review-and-quality/scripts/review-sarif.py round <TICKET>
python3 ~/.claude/skills/code-review-and-quality/scripts/weakened-tests.py --base <base>
python3 ~/.claude/skills/code-review-and-quality/scripts/always-person.py --base <base>
python3 ~/.claude/skills/code-review-and-quality/scripts/stale-instructions.py --base <base>
python3 ~/.claude/skills/code-review-and-quality/scripts/stale-pointers.py --base <base> <TICKET>
python3 ~/.claude/skills/spec-driven-development/scripts/check-ledger.py <TICKET>
python3 ~/.claude/skills/code-review-and-quality/scripts/review-sarif.py add <TICKET> <round-file> --commit <sha>
```

| Check | Result |
| --- | --- |
| Round count | `approach`, `round` and `counted`. Five or more needs the owner's decision before dispatch |
| Weakened tests | Exit 1 gives a list to `code-reviewer`. Each entry ends as a finding or a stated reason |
| Always a person | Exit 1 runs every specialist and requires `/test` |
| Stale instructions | Each hit is a REQUIRED `STALE-#` finding |
| Stale pointers | Each spec `path:line` pointer the change moved is a REQUIRED `PTR-#` finding |
| Ledger | Each FAIL is a REQUIRED `LEDGER-#` finding. Each warning is ADVISORY |

For each of these, exit 2 means the check did not run. The report records
**Not verified**. It is never read as clean.

## The independent check

- Every BLOCKER gets a fresh checker. A REQUIRED finding at Standard or Deep
  gets one unless existing evidence settles the claim.
- The checker differs from the source: `blind-reviewer` for CODE and GAP
  findings, `code-reviewer` for BLIND findings, a fresh specialist for SEC and
  DIST.
- The verdict is CONFIRMED, REFUTED or UNSURE.
- REFUTED needs proof from the code. A reachable but unlikely scenario is
  UNSURE.
- A refuted finding keeps its id and its disposition. Its confidence becomes
  low, and `/release` decides.

## Later rounds

- Round 1 reviews the whole candidate. A later round reviews the fix.
- One fresh `code-reviewer` gets the repair diff, the named findings and the
  earlier evidence. `fix-routing.md` decides the other reviewers and checks.
- A fix round with no VERIFY result records **NOT RUN (fix round)**. The
  evidence is the failing-then-passing test for each finding.
- A round that leaves no open BLOCKER or REQUIRED goes to `/release`. There is
  no closing round.

## The report

The report starts with one count line, or **Nothing to fix.** It then gives
the scope, the round, the candidate, the verification status, the Risk and
Depth line, each check result, each independent-check verdict, every finding
and one evidence line for each `REQ-###`.

- Every finding keeps its id. Duplicates group under one primary id with
  aliases, at the highest disposition among them.
- A finding that the approved spec already answers resolves as `answered`,
  with the `REQ-###` or `DEC-###` line. A BLOCKER never resolves that way.
- Under `Scope: diff`, each advisory is one `A-#` line. Only BLOCKER and
  REQUIRED findings go into SARIF.
- The SARIF file, the ledger and any spec change go in one docs-only commit:
  `review: <TICKET> round <n> findings`.

## Stops

| Situation | What `/review` does |
| --- | --- |
| A production change after BUILD, or an undeclared commit or tree change | REVIEW BLOCKED |
| The current base conflicts with the candidate | REVIEW BLOCKED, next step `/build` with the base merged |
| No VERIFY result for this candidate, or one at a lower depth than the tier needs | REVIEW BLOCKED, next step `/test` |
| An exemption that does not hold | REVIEW BLOCKED, next step `/test` |
| The fifth ticket-wide round with no owner selection | Stops and shows the open blockers |

## Limits

- Reviewers read and run nothing. A claim that only a run can settle goes to
  `/test` as a named observation.
- A standalone review on request is not the pipeline gate.
- `review-noise.py` counts how findings ended, per reviewer. It measures false
  alarms. It does not measure a defect that every reviewer missed.
- A wide audit runs only when the owner asks for `wide`.

## Verification

Deterministic, free:

```bash
python3 tools/tests/test-review-sarif.py
python3 tools/tests/test-weakened-tests.py
python3 tools/tests/test-always-person.py
python3 tools/tests/test-stale-instructions.py
python3 tools/tests/test-stale-pointers.py
python3 tools/tests/test-review-noise.py
python3 tools/tests/test-check-ledger.py
```

Live gate cases, paid. State the cost and get the owner's approval first.

```bash
python3 tools/evals/eval.py gates --tag review --tag reviewend --tag reviewroute --tag fixreview
```

`eval.py bugs` replays shipped bugs against the reviewers. It is paid, and
its cases have no defect terms yet.
