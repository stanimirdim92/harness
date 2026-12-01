# Intake: one skill, one checked handoff

**Status:** in use on `main`. The deterministic checks pass.
No live gate case has run on it. The decision record is
[ADR 0158](../adr/0158-one-intake-skill-for-every-source.md).
**Scope:** everything before `/spec`: source collection, domain questions,
grilling, the saved intake, and the check that `/spec` runs on it.
**Next stage:** [spec.md](spec.md).

This page is a map for maintainers. The linked files hold the rules.

## Flow

```mermaid
flowchart TD
  U[Owner: ticket, issue, document or request] --> S[intake skill]
  S --> C[Collect every source in scope]
  C --> M[Reconcile and model the domain]
  M --> G[Grill in rounds]
  G --> O[Owner confirms the exact scope]
  O --> F[Save the intake, compute the scope identity]
  F --> K{check-intake.py}
  K -->|exit 1: Blocked| C
  K -->|exit 1: Pending owner| G
  K -->|exit 2: malformed| F
  K -->|exit 3: legacy| L[Upgrade in place, invent no confirmation]
  L --> F
  K -->|exit 0: Ready for spec| H["/clear, then /spec"]
  H --> P["/spec runs the same check before recon"]
  P -->|not 0| S
```

The skill never starts `/spec`. `/spec` never rebuilds an intake. Both sides
run the same check.

## Who owns which rule

Each rule has one owner. Change it there and nowhere else.

| Rule | Owner |
| --- | --- |
| The process: resolve, collect, model, grill, confirm, save | [intake/SKILL.md](../../claude/skills/intake/SKILL.md) |
| How to read each provider, and its locator form | [intake/sources.md](../../claude/skills/intake/sources.md) |
| When an intake is ready: three states, required sources, confirmation, freshness, exits, legacy upgrade | [intake-quality-gates.md](../../claude/references/intake-quality-gates.md) |
| The saved shape and the grammar the check reads | [templates/intake.md](../../claude/references/templates/intake.md) |
| The shape of an authored ticket and its Definition of Ready | [templates/ticket.md](../../claude/references/templates/ticket.md) |
| The mechanical check | [check-intake.py](../../claude/skills/intake/scripts/check-intake.py) |
| What `/spec` does with each exit | [commands/spec.md](../../claude/commands/spec.md) |
| Codex entry point | [codex/skills/intake/SKILL.md](../../codex/skills/intake/SKILL.md) |

## The three states

| State | Who sets it | Evidence |
| --- | --- | --- |
| Coverage | Derived by the check | The source rows and the Tickets line |
| Grilling | The main session, after the owner confirms | The Confirmation section and a matching scope identity |
| Handoff | Derived by the check | Coverage, Blockers, Open decisions and Grilling |

The header states Coverage and Handoff. The check derives both again. A stated
value that the file does not support is exit 2.

## Questions the grill does not settle

The skill routes each open question to `Questions for /spec` in one of two
forms.

| Form | Use | `/spec` does |
| --- | --- | --- |
| `Fact:` | Something the repository can answer | Sends it to recon |
| `Decision: …; waits for …` | A choice that waits for a repository fact | Asks it after recon finds the fact |
| | A choice that waits for a person who is not in the session | Asks it before recon |
| | A choice that waits for a prototype or a measurement | Keeps it an `OPEN QUESTION` until the owner reports the result |

The last row covers questions that talk cannot settle: layout, feel, and
performance under load. The skill names the prototype or the measurement and
stops asking.

A `Fact:` is a repository fact only. A fact outside the repository, such as a
vendor quota or a third-party behavior, is looked up at intake in the vendor's
documentation and cited under Relevant context. When no source settles it, it
becomes a `Decision:` that waits for a person or a measurement. Recon cannot
read it.

## Terms and decisions

| Item | Rule |
| --- | --- |
| A term | One entry, with the meaning the owner accepted |
| Its label | `existing` when the project uses that meaning today. `new` when a decision sets it; the entry cites that `OD-n` and may add `today: <current behavior>` |
| A decision | `- OD-n (<who>, <date>): <decision>`, in id order. An id is never reused |
| An amendment | A decision that changes a source requirement, or answers a question the source asks. The original line stays, marked `Amended by OD-n` |

The check verifies the amendment links in both directions. It does not verify
the order of the decisions or the term label.

## The check

```bash
python3 claude/skills/intake/scripts/check-intake.py check <INTAKE_PATH>
python3 claude/skills/intake/scripts/check-intake.py identity <INTAKE_PATH>
```

| Exit | Meaning |
| --- | --- |
| 0 | Ready for spec |
| 1 | Valid, not ready. It prints the derived handoff and each reason. |
| 2 | Malformed, contradictory or unreadable |
| 3 | Legacy format: no `Intake format:` line |

What it verifies:

- the header keys, the required sections and the file name;
- each source row: five fields, a known role, a state that fits the role;
- the Tickets line against the ticket rows, and the target's own `ticket: main`
  row;
- a ticket row for each child and related issue the Issue section lists;
- list sections that hold `- ` items only, so prose cannot hide a blocker or
  an open decision;
- a `(Source: ...)` on every requirement, constraint and term. Each source
  names a row that was read, or an `OD-n` decision. A context reference, an
  unread source and the original of a substitution cannot be cited;
- each amendment in both directions, line by line, and each substitution in
  both directions;
- `Fact:` or `Decision:` on every question for `/spec`, and that each
  `Decision:` says what it waits for;
- the Confirmation section: `Pending.` alone, or the four keys once each;
- the scope identity in the Confirmation section against the current scope.

What it cannot verify: that a source was read, that a person confirmed, that
a reference is rightly listed as context, or that the requirements are
adequate. Those stay with the skill, the owner and the independent spec
review.

Known limits of the grammar: a locator cannot contain ` — `, `;` or `)`. A
re-wrapped line in a scope section changes the identity. The title text after
the target is outside the identity.

## Scope identity

`identity` prints `sha256:<digest>` over the target and six sections:
Sources, Requirements and acceptance criteria, Constraints and preserved
behavior, Terms and domain rules, Confirmed decisions, Questions for `/spec`.

- An edit in those sections makes a recorded confirmation stale: exit 2 until
  Grilling is `Pending` again, then exit 1 until the owner confirms.
- Issue, Relevant context, `Freshness:` and Next action are outside it.
- There is no editorial exemption. A typo fix in a requirement needs a new
  confirmation. That is the cost of a check a script can do.

## Legacy intakes

An intake saved before format 2 has no format line. The check reports exit 3,
and `/spec` sends it back to the skill. The skill upgrades it in place under
[intake-quality-gates.md](../../claude/references/intake-quality-gates.md) §5.
It keeps the evidence and asks only for what is missing. The upgrade does not
reopen an approved spec.

A project with a spec in progress needs one upgrade pass on that ticket's
intake before the next `/spec` run.

## Verification

Deterministic, free:

```bash
python3 tools/tests/test-check-intake.py
```

Live gate cases, paid. State the cost and get the owner's approval first.

```bash
python3 tools/evals/eval.py gates --tag intake
python3 tools/evals/eval.py gates --tag specgate
```

| Stage | Cases | What they hold |
| --- | --- | --- |
| `intake` | `jira_complete`, `jira_paginated`, `jira_unavailable`, `jira_requires_grilling` | Jira collection, pagination, an unavailable source, a ticket that needs grilling |
| `intake` | `intake_amendment_kept`, `intake_required_figma_denied`, `intake_pasted_request`, `intake_partial_excerpt`, `intake_code_conflict`, `intake_term_conflict`, `intake_author_only`, `intake_two_edges`, `intake_mixed_sources` | Amendments, required references, non-Jira sources, domain conflicts, ticket mode |
| `specgate` | `specgate_intake_legacy`, `specgate_intake_pending_owner` | `/spec` does not draft on exit 3 or exit 1 |
| `specgate` | `specgate_intake_blocker`, `specgate_intake_incomplete`, `specgate_figma_read`, `specgate_rerun_after_brief` | Blockers, incomplete coverage, design reads, a rerun after a decision brief |

## Setup on a machine

1. Run `python3 codex/install-skills.py`. It links the `intake` adapter and
   removes dangling links in `~/.agents/skills`.
2. Update a project that names `/jira-ticket` or `/ticket-grilling` in its own
   instructions. The harness keeps no alias.
