# `/build`: implementation by workstream

**Status:** in use on `main`. The deterministic checks pass. The live gate
cases have not run on the current text.
**Scope:** from an approved plan to an integrated candidate with scoped local
commits. It also runs the two repair paths.
**Previous stage:** [plan.md](plan.md). **Next stage:** [test.md](test.md).

This page is a map for maintainers. The linked files hold the rules.

## Flow

```mermaid
flowchart TD
  U[Owner: /build TICKET] --> T{Latest review handoff?}
  T -->|open BLOCKER or REQUIRED repairs| RF[Review fixes path]
  T -->|none| P{Plan and spec Approved, pin current?}
  P -->|no| X[Report and stop: /spec or /plan]
  P -->|yes| S[Read task packets, skip Done tasks]
  S --> G[Checkout readiness and test baseline]
  G --> D[One executor per workstream, tasks in dependency order]
  D --> C{Checkpoint at the boundary}
  C -->|fails| B[BUILD BLOCKED with the route]
  C -->|passes| D
  D -->|executor blocker or packet conflict| B
  D -->|all selected tasks done| I[Integrated verification, change-surface searches, docs]
  I -->|evidence gap| D
  I -->|clean| O[BUILD COMPLETE, handoff saved]
  O --> N["/clear, then /test"]
```

The main session runs `/build` and dispatches `executor` agents. Workstreams
run one after another unless the owner asks for parallel work in that run.

## Who does what

| Owner | Responsibility | Limit |
| --- | --- | --- |
| Main session | Scope, readiness, dispatch, checkpoints, integration, the report | Writes no production code. Dispatches no verifier or reviewer |
| `executor` | One task at a time: tests first, the change, focused checks, a scoped commit, `Status: Done` | Invokes only the skills `/build` selected. Has no browser tools |
| `figma-executor` | The same, for a task whose packet has a Figma `Design:` pointer | Used only for those tasks |
| Owner | Approves the plan before the run, answers blockers | Decides every `SPEC CONFLICT` |

## Who owns which rule

| Rule | Owner |
| --- | --- |
| The order of the run, dispatch, packets, completion, the two repair paths | [commands/build.md](../../claude/commands/build.md) |
| The executor's method: thin slices, retries, atomic commits, completion rules | [executor-development-discipline/SKILL.md](../../claude/skills/executor-development-discipline/SKILL.md) |
| Test-first development | [test-driven-development/SKILL.md](../../claude/skills/test-driven-development/SKILL.md) |
| The executor's input and report | [agents/executor.md](../../claude/agents/executor.md), [agents/figma-executor.md](../../claude/agents/figma-executor.md) |
| Target selection and the saved gate handoff | [target-selection.md](../../claude/references/target-selection.md) |
| The pin comparison before dispatch | [spec-pin.md](../../claude/references/spec-pin.md) |
| Parallel workstreams | [parallel-workstreams.md](../../claude/references/parallel-workstreams.md) |
| Which stage follows a repair | [fix-routing.md](../../claude/references/fix-routing.md) |
| Project documentation that the change must update | [documentation-practices.md](../../claude/references/documentation-practices.md) |
| Unplanned commits and the ledger check | [ticket-ledger.md](../../claude/references/ticket-ledger.md) |
| The baseline comparison | [junit-diff.py](../../claude/skills/executor-development-discipline/scripts/junit-diff.py) |
| Open review findings for a repair | [review-sarif.py](../../claude/skills/code-review-and-quality/scripts/review-sarif.py) |
| Codex entry point and executor roles | [codex/skills/build/SKILL.md](../../codex/skills/build/SKILL.md), [executor.toml](../../codex/agents/executor.toml) |

## Dispatch

- One executor serves one workstream, not one task.
- A later task resumes the same executor only when it was idle under about
  15 minutes and its context is under about 350k tokens. Otherwise a fresh
  executor gets the task packet, the previous handoff report and the
  workstream's commits.
- A task after a checkpoint is not ready until `/build` runs the checkpoint
  criteria and they pass.
- A task that the plan gives to `/test` or to a person is not dispatched. The
  report lists it under **Handed on**.
- Every executor has `executor-development-discipline` and
  `test-driven-development` preloaded. `/build` adds a task skill only when
  the task needs its method. A frontend task always gets
  `vercel-composition-patterns`, `vite` and `vitest`.

| Task | Added skill |
| --- | --- |
| Shared or public API or contract | `api-and-interface-design` |
| Compatibility, deprecation or migration | `deprecation-and-migration` |
| Auth, permissions, secrets or a trust boundary | `security-and-hardening` |
| A Figma `Design:` pointer in the packet | `figma-design-to-code` |
| Any frontend task | `vercel-composition-patterns`, `vite`, `vitest` |
| React performance | `vercel-react-best-practices` |
| Animated transitions between UI states | `vercel-react-view-transitions` |
| React Native or Expo | `vercel-react-native-skills` |

## The checks

```bash
bin/worktree-doctor.sh --infrastructure
python3 ~/.claude/skills/executor-development-discipline/scripts/junit-diff.py <baseline.xml> <after.xml>
python3 ~/.claude/skills/spec-driven-development/scripts/check-ledger.py <TICKET>
```

| Check | Fails on |
| --- | --- |
| Readiness | The default branch of the main checkout, a detached HEAD, or a doctor exit other than 0. The doctor is the project's own script |
| Baseline | A new failure, a newly skipped test, or a baseline test that the later run lacks |
| Static analysis with old failures | A diagnostic that the base run does not have, a different scope or tool version, or a count with no matching evidence |
| Change surface | A hit that no task changed and no task lists as unchanged |
| Ledger | A commit outside `/build` with no `unplanned commit` item |

Hooks enforce part of this on Claude. The settings register
[require-worktree-for-writers.sh](../../claude/hooks/require-worktree-for-writers.sh)
and
[require-isolated-test-runner.sh](../../claude/hooks/require-isolated-test-runner.sh).
The executor definition registers
[block-agent-push.sh](../../claude/hooks/block-agent-push.sh),
[require-commit-trailers.sh](../../claude/hooks/require-commit-trailers.sh) and
[require-handoff-report.sh](../../claude/hooks/require-handoff-report.sh).

## Results

| Result | When |
| --- | --- |
| **BUILD COMPLETE** | Every selected task that `/build` owns is implemented and integrated, every checkpoint in scope passed, the checks pass, and the commits are complete |
| **BUILD BLOCKED** | Every other end state. The report names each blocker and the stage it routes to |

Both reports give the tasks, the checkpoints, the commits, the exact commands
with their outcomes, and the candidate identity. A criterion that needs a real
browser is listed as `Needs real-browser check` for `/test`.

## Repair paths

| Command | Scope | Next stage |
| --- | --- | --- |
| `/build <TICKET> review fixes` | Each open BLOCKER and REQUIRED finding that is not pre-existing, plus any ADVISORY the owner named | From [fix-routing.md](../../claude/references/fix-routing.md), for the fix diff |
| `/build <TICKET> verify fixes` | Each `REQ-###` that the VERIFY FAIL names, with its reproduction | `/test` on the new candidate |
| `/build <TICKET> base merge` | The base conflict or failing check that `/review` or `/release` reported | From [fix-routing.md](../../claude/references/fix-routing.md), for the merge |

- A bare ticket key selects review fixes when the last review asks for them.
- After a VERIFY FAIL with no review, a bare ticket key reports
  `/build <TICKET> verify fixes` as the pending command and stops.
- Each repair uses a fresh executor and fixes test-first. Each commit carries a
  `Task:` trailer with the finding or requirement ids.
- An executor that finds the code already right changes nothing and reports the
  finding as disputed. The next review round decides.
- From the fifth ticket-wide review round, the run stops until the owner
  selects a fix or a changed design.
- The plan and the todo do not change on either path.

## Stops

| Situation | What `/build` does |
| --- | --- |
| The plan or the spec is not Approved, or the pin shows a behavior change | Reports it and stops before dispatch |
| The task packets cannot be read | Stops. It does not rebuild them from a summary |
| The candidate changed after the last review | Sends it to review again. It fixes nothing blind |
| The project's worktree setup script fails | Reports the step. With no documented override, BUILD BLOCKED |
| An executor reports a blocker or a packet conflict | Stops that workstream. Behavior goes to `/spec`, a plan defect to `/plan` |
| The runtime cannot give concurrent writers separate checkouts | Queues the workstreams |

## Limits

- `/build` proves no browser behavior. Component tests are not evidence for
  it.
- A green command proves only what the command exercised. `/build` checks
  executor evidence against the acceptance criteria.
- A change made in conversation skips this command. The session records it in
  the ledger, and a behavior change also needs a `DEC-###` in the spec.
- Token, cost and time figures appear only when the runtime exposes them.

## Verification

Deterministic, free:

```bash
python3 tools/tests/test-junit-diff.py
python3 tools/tests/test-check-ledger.py
bash tools/tests/test-worktree-hooks.sh
bash tools/tests/test-handoff-hook.sh
bash tools/tests/test-commit-trailers.sh
```

Live gate cases, paid. State the cost and get the owner's approval first.

```bash
python3 tools/evals/eval.py gates --tag build --tag gate --tag fix
python3 tools/evals/eval.py gates --tag executor --tag executorsteps
```

`eval.py tasks` runs whole tickets through the stages. It is paid too.
