# Intake Quality Gates

The single source for when an intake is ready. The `intake` skill produces
that state and `/spec` consumes it, so the rule is written once, here. The
saved shape is in `templates/intake.md`. `check-intake.py` runs the
mechanical part.

## 1. Three states

| State | It answers | Values |
|---|---|---|
| Coverage | Is every required source read? | `Complete`, `Incomplete`, `Unverified` |
| Grilling | Has the owner confirmed this exact scope? | `Pending`, `Confirmed` |
| Handoff | May `/spec` start? | `Blocked`, `Pending owner`, `Ready for spec` |

Each state has its own evidence. Complete coverage does not settle a product
decision. A confirmed scope is not an approved spec. A Jira status, a filled
template, an instruction to start work and the `Next action` line are
evidence for none of them.

**Coverage** follows from the source rows:

- `Unverified`: a child or link list in scope was not enumerated to its last
  page. Known tickets that are all read do not prove the list is complete.
- `Incomplete`: a ticket in scope, or a required reference, is not fully read.
- `Complete`: every ticket in scope is fully read, and every required
  reference is read or substituted (§2).

**Grilling** is `Confirmed` when no owner-answerable decision is open, the
owner confirmed the presented scope explicitly, and the scope identity (§3)
still matches.

**Handoff** is derived, in this order:

| Condition | Handoff | Next |
|---|---|---|
| Coverage is not `Complete`, or Blockers lists an item | `Blocked` | Resume the missing reads. A read that still fails stays a blocker, with its actual failure. |
| Otherwise, Grilling is `Pending` | `Pending owner` | Save the partial intake. Grill what is open, then ask the owner to confirm the scope. |
| Otherwise | `Ready for spec` | `/spec` may start. It still runs its recon, its checks, the independent review and the owner's approval. |

The header states Coverage and Handoff, and the check derives them again. A
stated value the file does not support is a contradiction, never a state.

## 2. Required and context sources

Every ticket in scope is required. A design, attachment, document or thread
that an item in scope names is required until it is read and shown to be
context. An unread reference is never context. Classify after reading, never
from a title:

- **Required reference**: it carries a requirement, an acceptance criterion, a
  constraint or a design state of this scope. It is read in full.
- **Context reference**: background or history. A partial read does not block.
  Record what was read and why it is context. No requirement, constraint or
  term cites it; one that does makes it a required reference.

A required reference that cannot be read blocks the handoff. It is not an
assumption. The owner has two ways out, and each is a recorded decision:

- **Substitute.** The owner names another accessible source as the authority:
  screenshots, an export, a pasted section. Read the substitute in full.
  Record the original row as `substituted by <locator>` and the decision with
  `Substitutes: <original locator>`. The original is never recorded as read.
- **Reclassify.** The owner rules that the reference carries no requirement
  for this scope. Record the decision and list the row as context.

The owner's wish to proceed does not turn an excerpt into a complete source.

## 3. Confirmation, scope identity and freshness

The owner confirms a scope, not a conversation. `check-intake.py identity`
digests the sections that scope is made of: Sources, Requirements and
acceptance criteria, Constraints and preserved behavior, Terms and domain
rules, Confirmed decisions, and Questions for `/spec`.

- An edit in those sections changes the identity. Set Grilling to `Pending`,
  show the owner what changed and ask for confirmation of the current scope.
  A term whose changed meaning changes behavior is such an edit.
- Decisions the change does not touch stay settled. Do not ask them again.
- Edits to Issue, Relevant context, `Freshness:` and Next action keep the
  confirmation.
- Confirming the scope confirms the routing of each `Decision:` question. The
  decision itself is still open, and the owner answers it at `/spec`. A
  `Decision:` waits for a repository fact, for a person who is not in the
  session, or for a prototype or measurement. A choice the owner can make now is never routed.
- The identity detects edits. It does not prove who confirmed, and the main
  session alone records a confirmation.

A fetch date does not show that a source is current. Before a saved intake is
reused, compare the revision on each row with the provider where a tool can
read it:

- **Unchanged.** Write `Freshness: <date>, <what was compared>` and reuse the
  intake.
- **Changed.** Read that source again, update its row and the lines that cite
  it, and reopen only the decisions it affects.
- **Not comparable.** State the reason on the `Freshness:` line. A pasted or
  uploaded source stays valid until the owner supplies a newer one. For a
  tracker source, ask the owner whether it changed since the fetch.

## 4. The check

```bash
python3 ~/.claude/skills/intake/scripts/check-intake.py check <INTAKE_PATH>
```

Run it after every save, and before `/spec` consumes an intake.

| Exit | Meaning | In the `intake` skill | In `/spec` |
|---|---|---|---|
| 0 | Ready for spec | Report the handoff | Continue |
| 1 | Valid, not ready; it prints the derived handoff and each reason | Work on the first reason | Invoke `intake`; continue only on exit 0 |
| 2 | Malformed, contradictory or unreadable | Fix every FAIL, save, run it again | Invoke `intake` |
| 3 | Legacy format | Upgrade it (§5) | Invoke `intake` |

The check reads claims. It cannot tell whether a source was read, whether a
person confirmed, whether a reference is rightly listed as context, or
whether the requirements are adequate.

## 5. Legacy intakes

An intake without an `Intake format:` line predates this contract. Upgrade it
in place, at its existing path:

1. Read it before writing. Keep its source facts, requirements, decisions and
   any evidence of confirmation.
2. Move each part into the template. Where a revision, a coverage detail or a
   source locator is missing, write that it is missing.
3. Read again only what a freshness check shows changed, or what the legacy
   file itself records as not fully read.
4. A legacy Blocker that is an owner decision becomes an open decision.
   Recorded owner answers stay decisions, with their dates. Ask only for what
   is missing; often that is the confirmation of the whole scope.
5. Confirmation comes from evidence of the owner confirming this scope. A
   Jira status, `Blockers: None` or a `/spec` next action is not that evidence.

An approved spec stays as it is. An intake change that affects it follows the
revision rules in `spec-quality-gates.md` §2.
