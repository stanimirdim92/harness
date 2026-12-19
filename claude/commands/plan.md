---
description: Break approved requirements into ordered, verifiable implementation tasks
argument-hint: "[ticket, module, spec path, or feature description]"
model: opus[1m]
---

Invoke `planning-and-task-breakdown` before drafting; its methodology is
required.

## Resolve the target

Select the spec from the explicit target, then the conversation and project
artifact paths. Announce the unique match; ask when unresolved. For a capability
map, plan the named modules or the whole spec when none are named.

## Preconditions and evidence

Read the selected spec from disk. Apply the skill's Preconditions: approved
status, stable requirement ids, and a committed spec with no uncommitted edits.
Record its commit pin under `../references/spec-pin.md`.

Dispatch `repo-recon` for the plan using the committed spec and existing ticket
reports. Follow `../references/repository-precedent.md` §1 for the build handoff.

Before approving module ownership, check the existing owner, callers and repository rules.
For a new resolver, cache protocol or retry mechanism, name the observable failure
the simplest existing design leaves open. Prefer removing the failure point.
Ask for a decision when the choices change a guarantee such as freshness or delivery.

Before a task reverses or removes existing code, read why it was added:
`git log --format='%h %s' -- <path>` and the commit message that added it. Record
the reason in the task. A deliberate fix needs a stated reason to undo it.

Save the bounded `SPEC CONFLICT` from the plan template and stop when one of
these holds:

- the spec contradicts itself;
- repository evidence contradicts a requirement, or makes it infeasible;
- planning needs behavior the spec does not state: new, weaker or stronger.

Do not choose an interpretation or repair the spec inside `/plan`.

## Draft or revise

Read the relevant code and existing plan before editing. Map dependencies,
slice vertically, and give each task acceptance criteria and a verification
step. Use the skill’s compact or full form and the designated tracker or local
task template. Preserve stable IDs when revising the same work.

Assign removal of temporary behavior to the task that meets its retirement
condition. If the trigger lies outside scope, carry it in the existing handoff.
Prefer paths and named symbols in durable task context. Keep exact lines for
required evidence such as the Root-Cause Trace.

When downstream work depends on a provider response, verify its contract
in the first consuming task. Test required fields and malformed responses.
For structured model output, use schema enforcement when supported. Replay a
sanitized representative response offline. Run the smallest real check as
soon as authorized. Record any unverified provider behavior for /test.

For each external tool the plan needs, record one cheap read probe and its
result in External Tool Access. Record write access as unproven until a probe
or the owner confirms it.

A probe can need a credential or a file this session is denied. Ask the owner
for it while you draft, before the first review: give the exact command to run
with `!`, and accept a written confirmation in its place. Record which one the
owner gave. An unsettled probe blocks approval, so name it and the owner's
action in the first line of every status report until it is settled.

New plans start as Draft. For existing plans, apply
`../references/plan-quality-gates.md` §1: editorial changes preserve approval;
material changes set Needs replan immediately and require renewed approval.

Run the skill's Approval Check before presenting the result. Save the plan and
task packets, including decisions and context pointers needed by a fresh
`/build` session; do not depend on chat-only conclusions. Then check that the
plan covers the spec and every packet is complete:

```bash
python3 ~/.claude/skills/planning-and-task-breakdown/scripts/check-plan.py \
    docs/tickets/<TICKET>/<TICKET>-plan.md --todo docs/tickets/<TICKET>/<TICKET>-todo.md --spec docs/tickets/<TICKET>/<TICKET>-SPEC.md --root .
```

Leave out `--todo` when project rules keep the task packets in an external
tracker.

Fix every FAIL before presenting the plan: a requirement with no task, a task
naming a requirement the spec lacks, a dependency on an undefined id, a
dependency cycle, or a
packet missing Status, Requirements, Acceptance criteria or Verification.
Resolve each file warning: correct the path, mark the file `(new)`, or add the
missing dependency. Resolve a design warning: add the `Design:` pointer to the
task that builds the surface, and write `Design: None` in the requirement's
other tasks.

## Independent plan review

A saved plan that passes the Approval Check and `check-plan.py` is a
candidate. Apply `../references/plan-review-gate.md` in full to every
candidate before you request approval. This step is done when the gate's
receipt check exits 0 on the saved candidate, or exits 3 under the gate's
§4. Until then the plan is not
approvable: report the review result and what blocks it.

## Approval request

Report the plan and task locations, plan status, independent review result,
remaining blockers, and handoff state. Request approval only for a candidate
whose receipt check exits 0, or exits 3 under the gate's §4.

End the approval request with `Pre-authorizations`: list foreseeable stops
(schema, external access, or task-specific conditions) and recommend a default
for each. Unanswered stops still apply. An answer that changes the plan
materially follows `../references/plan-review-gate.md` §3.

Only explicit human approval, or auto-approval
(`../references/plan-quality-gates.md` §1), authorizes the skill’s Output and Handoff.
Run the receipt check again first; a stale or absent receipt returns to the
review gate. After the second review, the gate's §4 step 6 makes the receipt
pass. Then
record approved status, owner, time, Ready for /build, and a `TD-###` for each
answer. Commit the plan, its review receipt, its linked plan-stage recon and any local todo together
with `Refs: <TICKET>`. Recommend `/clear` before `/build`; end the planning stage.
