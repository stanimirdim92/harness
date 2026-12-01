# `/plan`: tasks from an approved spec

**Status:** in use on `experiment/spec-agents`. The deterministic checks pass.
The live gate cases have not run on the current text.
**Scope:** from an approved, committed specification to an approved plan and
its task packets.
**Previous stage:** [spec.md](spec.md). **Next stage:** `/build`.

This page is a map for maintainers. The linked files hold the rules.

## Flow

```mermaid
flowchart TD
  U[Owner: /plan TICKET] --> S{Spec Approved and committed?}
  S -->|no| X[Return to /spec]
  S -->|yes| P[Pin the spec commit]
  P --> R[repo-recon for the plan]
  R --> F{Spec conflict?}
  F -->|yes| Y[Save SPEC CONFLICT and stop]
  F -->|no| D[Draft the plan and the task packets]
  D --> C[Approval Check]
  C --> K{check-plan.py}
  K -->|FAIL or file warning| D
  K -->|clean| A[Approval request with Pre-authorizations]
  A --> H[Owner approves the plan]
  H --> M[Record approval and each answer as TD, commit]
  M --> N["/clear, then /build"]
```

The main session runs `/plan` and dispatches `repo-recon`. Planning reads the
repository and writes only plan and task files.

## Who owns which rule

| Rule | Owner |
| --- | --- |
| The order of the run, spec conflicts, the check command, Pre-authorizations, approval and commit | [commands/plan.md](../../claude/commands/plan.md) |
| The method: task slicing, dependencies, workstreams, checkpoints, spikes, Approval Check | [planning-and-task-breakdown/SKILL.md](../../claude/skills/planning-and-task-breakdown/SKILL.md) |
| Plan approval state, id rules, the approval checks, bounded spikes | [plan-quality-gates.md](../../claude/references/plan-quality-gates.md) |
| The pin on the spec commit | [spec-pin.md](../../claude/references/spec-pin.md) |
| Recon scope and how reuse claims are proved | [repository-precedent.md](../../claude/references/repository-precedent.md) |
| The plan shape | [templates/plan.md](../../claude/references/templates/plan.md) |
| The task packet shape | [templates/task.md](../../claude/references/templates/task.md) |
| The mechanical check | [check-plan.py](../../claude/skills/planning-and-task-breakdown/scripts/check-plan.py) |
| Open items and the commit of the ticket's documents | [ticket-ledger.md](../../claude/references/ticket-ledger.md) |
| Codex entry point | [codex/skills/plan/SKILL.md](../../codex/skills/plan/SKILL.md) |

## What the plan holds

| File | Content |
| --- | --- |
| `<TICKET>-plan.md` | Technical approach, decisions (`TD-###`), contracts, external tool probes, the Task Index, checkpoints (`CP-###`), requirement coverage, verification strategy, rollout, risks |
| `<TICKET>-todo.md` | One packet for each task: status, requirements, acceptance criteria, verification, dependencies, workstream, context pointers, files |

Each fact has one home. The spec owns behavior. The plan owns the approach and
the order. The todo owns the task detail.

A task is one of two shapes:

- a delivery task, which names at least one `REQ-###`;
- a spike, which names the `TD-###` it resolves and the `REQ-###` ids it
  unblocks. A spike produces evidence and changes no production behavior.

## Files in a task packet

`Files/areas likely touched` lists one full repository path for each bullet.

| Mark | Meaning |
| --- | --- |
| none | The file exists now, or a task this one depends on creates it |
| `(new)` | This task creates the file |
| `(delete)` | This task removes the file |
| `unchanged — <reason>` | The search found the location and the task leaves it alone |

A task that changes a shared surface also records its `Change-surface search`,
so `/build` can run the search again.

## The check

```bash
python3 claude/skills/planning-and-task-breakdown/scripts/check-plan.py \
    <PLAN_PATH> --todo <TODO_PATH> --spec <SPEC_PATH> --root .
```

Exit 0 means no failure. Exit 1 means at least one. Exit 2 means a file could
not be read.

Failures:

- the header lacks `Status:`, `Spec:` or `Spec revision:`;
- a Task Index line has the wrong form, repeats an id, or names no `REQ` or
  `TD` id;
- a task depends on an id the plan does not define;
- the dependencies form a cycle;
- a requirement of the spec has no task, or a task names a requirement the
  spec does not have;
- a bugfix plan has no complete Root-Cause Trace;
- a task has no packet, a packet has no index line, or a packet lacks Status,
  Requirements, Acceptance criteria or Verification.

Warnings, each to resolve before the approval request:

- a packet with no files list, or a path written as shorthand;
- a packet whose Requirements line differs from its index line;
- a Pending task that uses a file another task creates, without a dependency
  on that task. A checkpoint orders the tasks indexed above it;
- with `--root`: a named file that is not on disk and that no task creates;
- with `--root`: a file marked `(new)` that already exists.

The file checks skip a Done task, a glob, and a backticked token that is not a
path, such as a method name.

What it cannot verify: that the order leaves the system working after each
task, that a claim about existing code is true, or that the change surface is
complete. Those stay with the Approval Check, the owner and `/build`.

## Stops

| Situation | What `/plan` does |
| --- | --- |
| The spec is not Approved, or has uncommitted edits | Returns to `/spec` |
| The spec contradicts itself or the repository, or planning needs behavior it does not state | Saves a bounded `SPEC CONFLICT` and stops |
| A technical question that reading cannot answer | Adds a spike task with a decision threshold, gated by a checkpoint |
| A foreseeable stop during build (schema, external access) | Lists it under Pre-authorizations with a recommended default |

`/plan` never chooses between conflicting behaviors and never edits the spec.

## Limits

- No independent reader reviews a plan. The author runs the Approval Check,
  the script checks the links, and the owner approves. `/spec` has an
  independent review; `/plan` does not.
- A material edit to an approved plan sets `Needs replan`. The owner approves
  again.

## Verification

Deterministic, free:

```bash
python3 tools/tests/test-check-plan.py
```

Live gate cases, paid. State the cost and get the owner's approval first.

```bash
python3 tools/evals/eval.py gates --tag plan
```

The plan cases are `plan_conflict_incomplete`, `plan_conflict_infeasible`,
`plan_editorial`, `plan_handoff`, `plan_preserved_req`, `plan_stale` and
`plansteps_external_tracker`.

After a ticket is built, `eval.py recall` reports how many of the changed
files the plan named. It is free.
