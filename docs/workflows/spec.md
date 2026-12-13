# `/spec`: draft, independent review, approval

**Status:** in use on `main`. The deterministic checks pass.
The live gate cases have not run on the current text.
**Scope:** from a ready intake to an approved, committed specification.
**Previous stage:** [intake.md](intake.md). **Next stage:** [plan.md](plan.md).

This page is a map for maintainers. The linked files hold the rules.

## Flow

```mermaid
flowchart TD
  U[Owner: /spec TICKET] --> K{check-intake.py}
  K -->|not 0| I[intake skill]
  I --> K
  K -->|exit 0| Q[Ask each Decision that waits for a person]
  Q --> R[repo-recon]
  R --> D[Draft or revise the specification]
  D --> C[check-spec.py and Approval Check]
  C --> O{Question without a recommended option?}
  O -->|yes| W[Report Q1, Q2 …; wait for the owner's decisions]
  W --> D
  O -->|no| V[Fresh spec-reviewer; open questions read as recommended]
  V -->|questions remain: one list with the review's questions| W
  V -->|first FAIL: fix, or owner decision| D
  V -->|second FAIL: fix, list a disposition per finding| H
  V -->|BLOCKED| B[Report the blocker; no approval request]
  V -->|PASS| P[Receipt bound to the spec bytes and HEAD]
  P --> H[Owner approves the draft]
  H -->|receipt stale or absent| V
  H -->|valid| A[Record approval, rerun check-spec.py, commit]
  A --> N["/clear, then /plan"]
```

The main session runs `/spec` and dispatches both agents. No agent dispatches
another. Claude and Codex follow the same sequence.

## Who does what

| Owner | Responsibility | Limit |
| --- | --- | --- |
| Main session | Intake check, questions, draft and revisions, dispatch, receipt, the approved-docs commit | Never approves its own draft |
| `repo-recon` | Reads the repository and writes a bounded evidence report | Makes no design choice |
| `spec-reviewer` | Challenges the exact candidate against sources, evidence and every quality gate | Read-only. No edit, dispatch, approval or commit |
| Owner | Answers material decisions and approves the exact reviewed draft | Explicit approval only |

## Who owns which rule

| Rule | Owner |
| --- | --- |
| The order of the run, defaults, the decision brief, approval and handoff | [commands/spec.md](../../claude/commands/spec.md) |
| The method: scope check, capability map, open questions, draft forms, Approval Check | [spec-driven-development/SKILL.md](../../claude/skills/spec-driven-development/SKILL.md) |
| What makes a requirement approvable; approval state; traceability; invariant proof; data lifecycle | [spec-quality-gates.md](../../claude/references/spec-quality-gates.md) |
| The independent review, its receipt and its two-review limit | [spec-review-gate.md](../../claude/references/spec-review-gate.md) |
| The reviewer's checks and report shape | [agents/spec-reviewer.md](../../claude/agents/spec-reviewer.md) |
| Recon scope and how reuse claims are proved | [repository-precedent.md](../../claude/references/repository-precedent.md), [agents/repo-recon.md](../../claude/agents/repo-recon.md) |
| Risk tiers for default decisions | [risk-tiers.md](../../claude/references/risk-tiers.md) |
| The spec shape | [templates/spec.md](../../claude/references/templates/spec.md), [templates/bugfix-spec.md](../../claude/references/templates/bugfix-spec.md) |
| The shape check | [check-spec.py](../../claude/skills/spec-driven-development/scripts/check-spec.py) |
| The receipt check | [check-spec-review.py](../../claude/skills/spec-driven-development/scripts/check-spec-review.py) |
| The commit of the ticket's documents | [ticket-ledger.md](../../claude/references/ticket-ledger.md) |
| The pin `/plan` takes on the approved spec | [spec-pin.md](../../claude/references/spec-pin.md) |
| Codex entry point and reviewer role | [codex/skills/spec/SKILL.md](../../codex/skills/spec/SKILL.md), [spec-reviewer.toml](../../codex/agents/spec-reviewer.toml) |

## What the spec holds

A full spec has these sections: Objective, Capability Map (only for several
capabilities), Change Impact, Requirements, Material Decisions, Commands,
Testing Strategy, Invariants and Mechanism Proof, Data Lifecycle, Boundaries,
Open Questions. A compact spec keeps the header, Objective, Requirements and
Testing Strategy.

- Each requirement is `### Requirement: REQ-### — Title` with a `Source:` line,
  one EARS sentence with an RFC 2119 keyword, and GIVEN/WHEN/THEN scenarios.
  Later stages read these forms by script.
- Project facts stay out of the spec. The stack, the directory layout and the
  code style live in the project's instruction files and the recon report.
- The spec uses the terms the intake accepted, one name for one concept.

## Decisions

| Kind of question | What `/spec` does |
| --- | --- |
| Low risk | Decides with the recommended option, records a `DEC-###` |
| Low or Medium, settled by the ticket text or a repository precedent | Decides that way and cites the line |
| Medium that nothing settles, and every High | Leaves an `OPEN QUESTION` for the owner |
| Whether a requirement exists at all | Presents a decision brief before it drafts |
| Waits for a prototype or a measurement | Leaves an `OPEN QUESTION` until the owner reports the result |

A default never narrows or drops a behavior the ticket asks for. The report
lists each default so the owner can override it by id.

## The checks

```bash
python3 claude/skills/intake/scripts/check-intake.py check <INTAKE_PATH>
python3 claude/skills/spec-driven-development/scripts/check-spec.py <SPEC_PATH>
python3 claude/skills/spec-driven-development/scripts/check-spec-review.py fingerprint <SPEC_PATH>
python3 claude/skills/spec-driven-development/scripts/check-spec-review.py check <SPEC_PATH> <RECEIPT_PATH>
```

| Check | Fails on |
| --- | --- |
| Intake | Any exit other than 0; see [intake.md](intake.md) |
| Shape | A missing `Source:` line, a scenario with no THEN, a requirement with no RFC 2119 keyword, approval lines that disagree with Status |
| Receipt | A report that is not a complete PASS, or spec bytes or HEAD that differ from the reviewed candidate. When the spec changes after the second review it exits 3 until the owner accepts the dispositions |

## The review contract

- The first review is full. A fresh second reviewer can reuse unchanged
  coverage under [review scope](../../claude/references/review-scope.md).
  The reviewer checks the whole candidate for consistency and traces affected
  claims back to source. Uncertain scope requires a full review.

- The reviewer gets the candidate, the intake, the source text, the owner's
  decisions, the recon reports and the design evidence. It does not get the
  author's reasoning or an earlier review.
- The first review does not wait for open questions that have a recommended
  option. The reviewer reads each as decided that way, and the owner gets the
  draft's questions and the review's questions in one list.
- BLOCKER and REQUIRED findings block approval.
- A spec gets at most two reviews; a first PASS with no open question goes to
  approval. The second review's PASS closes the findings of
  the first.
- No third review runs. After a second FAIL the run fixes the findings and
  shows the owner each one with its disposition. The owner's approval closes
  them, and the receipt records `Accepted by: owner`. A change after a second
  PASS goes the same way.
- The receipt header holds the review number, so a later session can read it.
- The receipt sits beside the spec as `<name>-definition-review.md`. It keeps
  the pre-approval fingerprint, so it does not pass on the approved file. That
  is expected.
- After approval, the approval lines, the Jira comment id, an editorial edit
  and an owner amendment change the spec without a new review.

## Limits

- The receipt check validates the candidate identity and the report shape. It
  cannot show that a reviewer ran, that the reviewer was independent, or that
  the other inputs are unchanged. The main session compares those inputs.
- The script reads a verdict that a model wrote. The owner's approval and the
  worked example in the approval request carry the real authority.
- No hook blocks an approval edit, and `/plan` does not require a receipt. A
  spec approved before the gate stays approved until its next behavioral
  revision.

## Verification

Deterministic, free. Run every step of `.github/workflows/ci.yml`;
`tools/README.md` shows how to list them. The two spec checks have their own
tests:

```bash
python3 tools/tests/test-check-spec.py
python3 tools/tests/test-spec-review.py
```

Live gate cases, paid. State the cost and get the owner's approval first. The
runner grants Read and Glob only, so it tests decisions, not real dispatch.

```bash
python3 tools/evals/eval.py gates --tag ownerspec --tag spec-review
python3 tools/evals/eval.py gates --tag spec --tag specgate
```

A commit that changes a watched file carries an `Eval:` line: the last line of
the gates run, or `Eval: not run - <reason>`.

## After a change

`~/.claude/{agents,commands,hooks,skills,references}` link into the harness
checkout, so a change is live as soon as it is saved. Restart open sessions.
Then regenerate the generated files from the harness root:

```bash
python3 tools/checks/harness-map.py
python3 tools/evals/eval.py gates --write-watched
```
