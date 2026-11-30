---
description: Start spec-driven development — write a structured specification before writing code
argument-hint: "[ticket or feature description]"
model: opus[1m]
---

Invoke `spec-driven-development`. Resolve the target from the request and
conversation. Reuse confirmed decisions and repository evidence.

For a Jira ticket, require the saved `jira-ticket` intake, complete source
coverage and owner-confirmed grilling for the current scope. Look for confirmation
in this conversation or `docs/tickets/<TICKET>/<TICKET>-intake.md`. For missing
or stale intake, invoke `jira-ticket` before recon or drafting, including when
the owner pasted the ticket. For legacy intake, resume at grilling and reuse
current evidence. Wait for the owner while grilling is pending. Stop on an
unread discovered ticket or missing saved summary. An issue marked Blocker
in a complete intake becomes an open question or decision brief.

Finish partial design reads with `get_metadata` and `get_screenshot` on the
pinned Figma nodes. Record inaccessible nodes as assumptions. Only attempt a
design edit on explicit request. On a seat or access failure, supply paste-ready
designer feedback; request reauthentication only for an authentication error.

## Decision brief

Some questions decide whether a requirement exists at all: a ticket/design
conflict, or a feature the design drops. When an intake Blocker or an
`OPEN QUESTION` is of that kind, present a decision brief before drafting.
The brief holds the questions only, in the skill's question shape, on about
one page. Number them Q1, Q2, … and end with the `decisions:` line from
§Approval state. Draft requirements only after the owner answers. All other
spec content, checks and gates stay as written.

## Repository evidence

Dispatch `repo-recon` as described in `../references/repository-precedent.md` §1.
Keep repository-defined commands exact and distinguish
finding a command in source from executing it successfully.

## Draft or revise

Use the skill’s scope, capability map, output path and template rules. For
revisions, follow §Keeping the Spec Alive and preserve stable IDs. Apply
`../references/spec-quality-gates.md` to status transitions and run the skill’s
Approval Check before presenting the draft as ready.

In this conversation, decide some questions by default. Use the risk and
recommendation rules in §Deciding by default.

- Low risk: decide it with the recommended option.
- Low or Medium, and the ticket text or repository precedent already settles
  it: decide it that way and cite the line.
- Record each as a `DEC-###` with the alternative that lost and
  `Decided by: default (interactive)`. Remove the block.
- Medium questions nothing settles, and every High question, stay
  `OPEN QUESTION` blocks.
- A default never takes an option that narrows or drops a behavior the
  ticket asks for. Repository precedent does not outrank the ticket text
  (`../references/spec-quality-gates.md` §1).
- List each default in the report, one line each, under
  `Defaults taken (override by id)`, before the approval request. An override
  rewrites that `DEC-###` as §Deciding by default's last paragraph describes.

With the approval request, show one step-by-step example. Take a real record from
the ticket or the repository, preferably one the riskiest rule touches. Walk
it step by step through the new behavior to the stored or shown result. A
wrong rule is easier to see in an example than in a requirement: on LD-546,
an example exposed one that 8 review rounds missed.

## Independent specification review

After saving a candidate and passing the skill's Approval Check and the shape
check in §Approval state, apply `../references/spec-review-gate.md` in full.
Dispatch a fresh `spec-reviewer`; wait for its result. A passing independent
review of this exact draft is required before requesting approval. Resolve
findings, recheck and review the revised candidate. Stop on unresolved choices
or unavailable evidence; never substitute self-review. The review does not
approve the spec. The owner still approves the reviewed draft.

## Approval state

Apply `../references/spec-quality-gates.md` §2 for approval and status transitions.

Save the spec, then check its shape:

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-spec.py docs/tickets/<TICKET>/<TICKET>-SPEC.md
```

Fix every FAIL before presenting the spec. A FAIL means a form a later stage
reads mechanically is missing: a `Source:` line, a scenario's THEN, an RFC 2119
keyword, or approval lines that disagree with Status. Read each warning and fix
the ones that are slips. Report the result.

Report the spec's path, status, independent review result and remaining
blockers. Do not request final approval without the review gate passing. When `OPEN QUESTION`
blocks remain, number them Q1, Q2, … in spec order and end the report with one
line the user can fill in and send back:
`/spec <TICKET> decisions: Q1=…, Q2=…`. A rerun with that line revises the
same spec in place with those decisions; focus recon on the affected paths. After a
decision brief no spec exists yet: the rerun does the recon and drafts the
spec with those decisions.

### Approval and handoff

On explicit approval under `../references/spec-quality-gates.md` §2:

1. Re-read the exact candidate and verify the passing review receipt under
   `../references/spec-review-gate.md`. If stale or absent, complete the gate
   and present the reviewed draft for approval again; stop before editing
   approval metadata. A preapproval is not approval of a newly reviewed draft.
2. On the main checkout's default branch, first warn that ticket work
   belongs in its worktree (`AGENTS.md` §Worktrees).
3. Record approval under the shared policy. Read the header from disk
   and rerun the shape check. Resolve failures before committing.
4. For Jira-backed work, draft an externally visible decision summary
   containing the spec path and one line per `DEC-###`.
   Post only if the project's `CLAUDE.md` contains the exact line
   `Jira decision comments: on`. Otherwise include the draft in the report.
   On reapproval, update the existing comment rather than adding another.
   Record its ID as `Jira comment: <id>` before committing.
5. Commit the spec and the ticket's other uncommitted docs together
   in this turn (`../references/ticket-ledger.md` §Commits).
6. Report the Status and Approved lines read from disk, validation
   result, independent review receipt, commit hash, and Jira comment status.

End `/spec` here. Recommend `/clear` before `/plan` (ADR 0084).
Preserve the skill's durable handoff.


## Deciding by default

- Write each choice that needs an `OPEN QUESTION` in the skill's format. Mark
  the option you recommend `(recommended)`. Add a line `Risk: High`,
  `Risk: Medium` or `Risk: Low` for the area the choice changes, from
  `../references/risk-tiers.md`. When unsure, take the higher tier.
- Recommend in this order. First, the option the repository already follows
  (`../references/repository-precedent.md`). Next, the option that keeps
  existing behavior and data and can be undone. Last, the smaller change.
  Name the reason after `(recommended)`.
- The owner already answered it for this ticket, in an earlier or archived
  spec (`Decided by: owner`, or an Approved spec): reuse that answer as a
  `DEC-###` with `Decided by: owner, <date>, <source>`. That answer is the
  explicit approval a project rule asks for. Ask again only when a fact the
  answer rests on has changed, and name that fact.
- An earlier or archived spec for the ticket also carries fixes, such as a
  scenario corrected after a `/plan` SPEC CONFLICT. Keep them; do not bring
  back the wording they replaced.
- A question only the owner can answer, such as domain history, is an
  `OPEN QUESTION` too, with its risk.

When the owner changes a default ("the owner decides instead of the default:
…"), rewrite that `DEC-###` with the owner's choice, the default as the
alternative that lost, and `Decided by: owner`.
