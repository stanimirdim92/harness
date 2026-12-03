# `/chain`: every stage in a row

**Status:** in use on `main`. Not yet run on a live ticket.
**Scope:** from a ready intake to the `/release` verdict, or to the first
result that needs the owner.
**Previous stage:** [intake.md](intake.md). **Next step:** the owner's push or
merge after GO.

This page is a map for maintainers. The linked files hold the rules.

## Flow

```mermaid
flowchart TD
  U[Owner: /chain TICKET] --> SP["/spec TICKET"]
  SP -->|no open questions, review PASS: auto-approved| P["/plan TICKET"]
  SP -->|questions| S[CHAIN STOPPED]
  P -->|no open questions, review PASS: auto-approved| B["/build TICKET"]
  P -->|questions or SPEC CONFLICT| S
  B --> T["/test TICKET"]
  T -->|PASS| R["/review TICKET"]
  T -->|FAIL, at most twice| VF["/build TICKET verify fixes"]
  VF --> T
  R -->|findings, rounds 1-4| RF["/build TICKET review fixes"]
  RF --> R
  R -->|base conflict| BM["/build TICKET base merge"]
  L -->|base conflict or failing check| BM
  BM --> T
  R -->|converged| L["/release TICKET"]
  L --> V[GO / NO-GO / SHIP BLOCKED, owner question]
  B & T & R & L -->|owner, /spec, /plan, environment, repeat, limit| S
```

## Who owns which rule

| Rule | Owner |
| --- | --- |
| Which next commands the chain runs and where it stops | [commands/chain.md](../../claude/commands/chain.md) |
| Each stage's gates | [build.md](build.md), [test.md](test.md), [review.md](review.md), [release.md](release.md) |
| Auto-approval of a spec or plan | [spec-quality-gates.md](../../claude/references/spec-quality-gates.md) §2, [plan-quality-gates.md](../../claude/references/plan-quality-gates.md) §1, ADR 0171 |
| The base merge repair | [commands/build.md](../../claude/commands/build.md) §Base merge |
| The route after a repair | [fix-routing.md](../../claude/references/fix-routing.md) |
| The review round limit | [commands/review.md](../../claude/commands/review.md) §1, ADR 0169 |
| Why it exists | ADR 0170 |
| Codex entry point | [codex/skills/chain/SKILL.md](../../codex/skills/chain/SKILL.md) |

## Verification

Deterministic, free: `python3 tools/tests/test-codex-harness.py`,
`python3 tools/tests/test-contracts-doc.py`,
`python3 tools/checks/harness-map.py --check`. No live gate case covers
`/chain` yet.
