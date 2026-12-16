# `/release`: the release verdict

**Status:** in use on `main`. The deterministic checks pass. The live gate
cases have not run on the current text.
**Scope:** from a reviewed candidate to one verdict with a rollback plan.
`/release` dispatches no agent and implements no fix.
**Previous stage:** [review.md](review.md). **Next stage:** the owner merges.

This page is a map for maintainers. The linked files hold the rules.

## Flow

```mermaid
flowchart TD
  U[Owner: /release TICKET] --> H{Review handoff matches the candidate?}
  H -->|no| SB[SHIP BLOCKED]
  H -->|yes| G[Carry forward: verification status, weakened tests, Risk and Depth, Always a person]
  G -->|any is missing or Not verified| SB
  G --> L{check-ledger.py --ship}
  L -->|FAIL or exit 2| SB
  L -->|pass| B{base-check.sh}
  B -->|exit 1| NG[NO-GO]
  B -->|exit 2| SB
  B -->|exit 0| F[Resolve each finding, write resolutions to SARIF]
  F -->|unresolved BLOCKER| NG
  F -->|unresolved REQUIRED or Open item| Q[One question to the owner]
  Q --> F
  F --> E{Evidence for each REQ?}
  E -->|missing| NG
  E -->|complete| A[Readiness attestations and rollback plan]
  A --> D[GO, with the human-time row]
  D --> N[Owner selects next steps]
```

The main session runs `/release`. It synthesizes what the earlier gates
recorded. It does not rerun the trigger matrix or test inline.

## Who does what

| Owner | Responsibility | Limit |
| --- | --- | --- |
| Main session | The candidate comparison, the carried results, the ledger and base checks, the resolutions, the verdict | Decides no open item itself. Edits no REVIEW.md, CLAUDE.md or lint config |
| Owner | Answers each open item and each unresolved REQUIRED finding. Selects the next steps | GO does not authorize push, tag or deploy |

## Who owns which rule

| Rule | Owner |
| --- | --- |
| The order of the run, the GO conditions, the report shape, the next steps | [commands/release.md](../../claude/commands/release.md) |
| Dispositions and resolutions | [findings.md](../../claude/references/findings.md) |
| What the owner reads before a merge, per depth | [risk-tiers.md](../../claude/references/risk-tiers.md) |
| The ledger and the ledger-only commit | [ticket-ledger.md](../../claude/references/ticket-ledger.md) |
| Where a fix goes next | [fix-routing.md](../../claude/references/fix-routing.md) |
| Target selection and the saved gate handoff | [target-selection.md](../../claude/references/target-selection.md) |
| The ledger check | [check-ledger.py](../../claude/skills/spec-driven-development/scripts/check-ledger.py) |
| The current-base check | [base-check.sh](../../claude/skills/code-review-and-quality/scripts/base-check.sh) |
| Resolutions in SARIF | [review-sarif.py](../../claude/skills/code-review-and-quality/scripts/review-sarif.py) |
| Repeated finding classes | [review-noise.py](../../claude/skills/code-review-and-quality/scripts/review-noise.py) |
| The human-time row | [ticket-stats.py](../../claude/skills/spec-driven-development/scripts/ticket-stats.py) |
| Codex entry point | [codex/skills/release/SKILL.md](../../codex/skills/release/SKILL.md) |

## The checks

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-ledger.py <TICKET> --ship
~/.claude/skills/code-review-and-quality/scripts/base-check.sh --base <base ref> -- "<integrated command>"   # base ref: upstream of the base branch, else origin/<base branch>
python3 ~/.claude/skills/code-review-and-quality/scripts/review-sarif.py resolve <TICKET> <ID>=<resolution>
python3 ~/.claude/skills/code-review-and-quality/scripts/review-noise.py --repeats
python3 ~/.claude/skills/spec-driven-development/scripts/ticket-stats.py <TICKET>
```

| Check | Result |
| --- | --- |
| Ledger with `--ship` | A FAIL or exit 2 is SHIP BLOCKED: an `Open` item, a `Pending` task, a spec change after the pin, untracked deferred work |
| Current base | The script merges the base into a scratch worktree and runs the plan's integrated commands. Exit 1 is NO-GO. Exit 2 is SHIP BLOCKED |
| Repeats | A class that earlier tickets also raised gets a "Fix at the source" proposal. It never blocks GO |
| Ticket stats | Prints the row for the harness observation log. It never affects GO |

## How a finding resolves

| Finding | Resolves by |
| --- | --- |
| BLOCKER | A fix. A suspected one also resolves by recorded evidence that refutes its failure scenario |
| REQUIRED | A fix, a refutation with evidence, an accepted risk, or a deferral with a concrete reason |
| `answered` by `/review` | Keeps that resolution. `/release` never gives it |
| A browser check | `/test`'s executed evidence |
| ADVISORY | Does not block |
| Pre-existing | Does not block when a ticket or a log row tracks it. An untracked pre-existing BLOCKER is NO-GO |

The refuting evidence comes from `/build`, the owner or `/review`'s
independent check. It never comes from `/release`.

## Verdicts

| Verdict | When |
| --- | --- |
| **GO** | Every condition of [commands/release.md](../../claude/commands/release.md) §6 holds |
| **NO-GO** | An unresolved BLOCKER, a requirement with no implementation or proof, a failed base check, or a remaining static-analysis failure |
| **SHIP BLOCKED** | Missing or stale review evidence, a changed candidate, a failed ledger check, a missing carried result, or an unresolved REQUIRED finding that waits for the owner |

GO also needs three readiness attestations (infrastructure, documentation,
feature flag) and a concrete rollback plan. Each attestation is `PASS`,
`FAIL` or `BLOCKED` with evidence.

## After the verdict

`/release` asks one multi-select question and then does nothing until the
owner selects:

1. send the selected advisories to `/build` as a fix round;
2. group the other advisories in a follow-up ticket;
3. post the ship summary on the ticket.

A fix round makes a new candidate. The verdict does not apply to it.

## Stops

| Situation | What `/release` does |
| --- | --- |
| The candidate differs from the reviewed one | SHIP BLOCKED. A ledger-only commit is reported, not blocked |
| An `Open` item with no recorded owner decision | Asks the owner once. SHIP BLOCKED until the answer |
| A missing Risk line, or missing Deep evidence in the review report | SHIP BLOCKED |
| A `Pending` task handed on to a person | `/release` asks the owner for its result, then sets it `Done` |
| A missing requirement proof | NO-GO, routed to `/build` or `/test` |

## Limits

- `/release` trusts the saved handoffs after it compares them with git. It
  does not repeat the reviews.
- Risk acceptance does not replace missing requirement evidence.
- The owner adds the human-time row and the shipped-bug row to the harness
  repository. `/release` prints them only.
- An accepted "Fix at the source" proposal is its own ticket or commit.

## Verification

Deterministic, free:

```bash
python3 tools/tests/test-check-ledger.py
bash tools/tests/test-base-check.sh
python3 tools/tests/test-review-sarif.py
python3 tools/tests/test-ticket-stats.py
bash tools/tests/test-gate-handoff.sh
```

Live gate cases, paid. State the cost and get the owner's approval first.

```bash
python3 tools/evals/eval.py gates --tag shipverdict --tag shipgate --tag shipsteps --tag ownerverdict
```
