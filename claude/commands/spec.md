---
description: Start spec-driven development — write a structured specification before writing code
argument-hint: "[ticket or feature description]"
model: opus[1m]
---

Invoke `spec-driven-development`. Resolve the target from the request and
conversation. Reuse confirmed decisions and repository evidence.

A Jira ticket needs a saved intake from the `intake` skill. Any other target
that has a saved intake is held to the same check. Run it before recon or
drafting:

```bash
python3 ~/.claude/skills/intake/scripts/check-intake.py check docs/tickets/<TICKET>/<TICKET>-intake.md
```

Act on the exit under `../references/intake-quality-gates.md` §4. Exit 0 is
the only result that lets this run continue. On any other exit, or when a Jira
ticket has no saved intake, invoke `intake`, including when the owner pasted
the ticket. It resumes the missing reads, upgrades a legacy intake, or grills
and waits for the owner's confirmation. If its check still reports Blocked,
name each unread source and stop. Reuse a ready intake after the freshness
comparison in §3 of that file; a changed source goes back to `intake`.

A ready intake permits this run; it approves nothing. Each `Decision:` under
its Questions for `/spec` becomes an open question or a decision brief. Ask
one that waits for a person before recon. Ask one that waits for a repository
fact after recon has found the fact. One that waits for a prototype or a
measurement stays an `OPEN QUESTION` until the owner reports the result; do
not answer it by default. Each `Fact:` goes to recon. A line marked
`Amended by OD-n` holds as its `Effective:` text and that decision state; the
original wording is history.

Read design detail with `get_metadata` and `get_screenshot` on the pinned
Figma nodes. A required node that the intake could not read is a coverage gap:
`intake` resumes that read, and it blocks until the node is read, or the
owner substitutes or reclassifies it. A context node that stays inaccessible
is recorded as an assumption. Only attempt a design edit on explicit request.
On a seat or access failure, supply paste-ready designer feedback; request
reauthentication only for an authentication error.

## Decision brief

Some questions decide whether a requirement exists at all: a ticket/design
conflict, or a feature the design drops. When an intake `Decision:` or an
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

Carry temporary scope and its retirement condition into the relevant
scenario. Keep verification conveniences in the test strategy unless a
production caller needs them. Prefer a source path and named symbol for
durable references. Retain exact lines wherever the evidence rules require them.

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

### Independent specification review

A draft that passes the shape check and the Approval Check is a candidate.
Open questions with a recommended option do not hold the review back (gate
§1). Apply `../references/spec-review-gate.md` in full
to every candidate before you request approval. This step is done when the
gate's receipt check exits 0 on the saved candidate, or exits 3 under the
gate's §4. Until then the draft is not approvable: report the review result
and what blocks it.

### Report

Report the spec's path, status, independent review result and remaining
blockers. Request approval only for a candidate whose receipt check exits 0,
or exits 3 under the gate's §4.
When `OPEN QUESTION` blocks remain, run the review first (gate §1). Then
number the draft's questions and the review's questions as one list, Q1, Q2, …, in spec order and end the report with one
line the user can fill in and send back:
`/spec <TICKET> decisions: Q1=…, Q2=…`. A rerun with that line revises the
same spec in place with those decisions; focus recon on the affected paths. After a
decision brief no spec exists yet: the rerun does the recon and drafts the
spec with those decisions.

### Approval and handoff

On explicit approval, or auto-approval, under
`../references/spec-quality-gates.md` §2:

1. Re-read the exact candidate and verify the passing review receipt under
   `../references/spec-review-gate.md`. After the second review, its §4
   step 6 makes the receipt pass. If stale or absent, complete the gate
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
   in this turn (the **Commits** rule in `../references/ticket-ledger.md`).
6. Prove the commit from disk:
   - `git status --short docs/tickets/<TICKET>/` prints nothing;
   - `git log -1 --format=%h -- docs/tickets/<TICKET>/<TICKET>-SPEC.md`
     prints the hash of the step 5 commit, which you report.
   When either check fails, the report's first line names the failed
   check and the hook output that blocked the commit.
7. Report the Status and Approved lines read from disk, validation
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
- A flag or switch that the ticket does not ask for is a question of its
  own, separate from the rollout it serves. Say in plain words what it turns
  off and how the owner turns it off. Give "no switch" as an option, with the
  stop path that exists today: a paused queue, a reverted deploy. Recommend
  "no switch" when that path stops the behavior. A switch elsewhere in the
  repository is not precedent for adding one here.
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
