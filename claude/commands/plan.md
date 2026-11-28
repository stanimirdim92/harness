---
description: Break approved requirements into ordered, verifiable implementation tasks
argument-hint: "[ticket, module, spec path, or feature description]"
model: opus[1m]
---

Invoke `planning-and-task-breakdown` before drafting; its methodology is
required.

## Resolve the target

Use the explicit ticket, module, or spec path, then the conversation when no
argument identifies it. Honor project-defined artifact locations. When the spec
carries a capability map, plan the module ids the argument names, or the whole
spec when it names none (`planning-and-task-breakdown` §Capability map). If
exactly one matching spec exists, select it; otherwise ask which candidate to
use. Announce the
selected spec path before drafting; never guess among multiple specs.

## Preconditions and evidence

Read the selected spec from disk. Apply the skill's Preconditions: approved
status, stable requirement ids, and a committed spec with no uncommitted edits.
Record its commit pin under `../references/spec-pin.md`.

Start from the committed spec's repository pointers: `/plan` runs in a fresh
context and does not see `/spec`'s recon report (ADR 0084). Follow
`../references/repository-precedent.md` §1 for missing or stale evidence.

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

Follow the skill's form selection, task boundaries, coverage, and verification
rules. The plan and task templates own document structure. Inspect existing
targets before writing; revise only the same work and preserve stable ids.
Honor project-defined output locations and the skill's external-tracker rules.

Probe each external tool the plan depends on before you claim access. Make
one cheap read call, for example one Figma read. Record the tool, the probe
and its result in the plan's External Tool Access section. Read access does
not prove write access: Figma write tools (`use_figma`) need an edit seat.
Record write access as unproven until a probe or the owner confirms it.

New plans start as Draft. For existing plans, apply
`../references/plan-quality-gates.md` §1: editorial changes preserve approval;
material changes set Needs replan immediately and require renewed approval.

Run the skill's Approval Check before presenting the result. Save the plan and
task packets, including decisions and context pointers needed by a fresh
`/build` session; do not depend on chat-only conclusions. Then check that the
plan covers the spec and every packet is complete:

```bash
python3 ~/.claude/skills/planning-and-task-breakdown/scripts/check-plan.py \
    docs/tickets/<TICKET>/<TICKET>-plan.md --todo docs/tickets/<TICKET>/<TICKET>-todo.md --spec docs/tickets/<TICKET>/<TICKET>-SPEC.md
```

Leave out `--todo` when project rules keep the task packets in an external
tracker.

Fix every FAIL before presenting the plan: a requirement with no task, a task
naming a requirement the spec lacks, a dependency on an undefined id, or a
packet missing Status, Requirements, Acceptance criteria or Verification. Report their locations,
plan status, remaining blockers, and handoff state.

End the approval request with a short `Pre-authorizations` block. List each
foreseeable stop condition the plan contains, for example:

- a schema or index change;
- an external design tool that fails or lacks access;
- a stop condition in a task packet or the executor's stop list.

Give each one a recommended default, so one approval answers them all.
Record each answer as a `TD-###` in the same edit that records approval.
An answer that changes task scope, a dependency or a verification command is
a material change (`../references/plan-quality-gates.md` §1). A stop condition
the owner does not pre-authorize stays a stop.

Only explicit human approval permits Approved and Ready for /build. After
approval, commit the plan and todo in one scoped commit. Stage only those two
files, or the plan alone when the packets live in an external tracker. End the
message with the `Refs: <TICKET>` trailer
(`executor-development-discipline` §Ticket trailers). Then stop and recommend
`/clear` before `/build`, which resumes from the
plan and task packets (ADR 0084). `/plan` authorizes planning only; it does not implement or invoke
`/build`, `/test`, `/review`, or `/release`.
