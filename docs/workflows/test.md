# `/test`: independent verification

**Status:** in use on `main`. The deterministic checks pass. The live gate
cases have not run on the current text.
**Scope:** from a BUILD COMPLETE candidate to one VERIFY result.
**Previous stage:** [build.md](build.md). **Next stage:** [review.md](review.md).

This page is a map for maintainers. The linked files hold the rules.

## Flow

```mermaid
flowchart TD
  U[Owner: /test TICKET] --> R{Repair or single observation?}
  R -->|yes| FR[Route from fix-routing.md]
  R -->|no| E{Every changed file exempt?}
  E -->|yes| NR[VERIFY NOT REQUIRED]
  E -->|no| H{BUILD handoff matches git?}
  H -->|no| VB[VERIFY BLOCKED]
  H -->|yes| T[Risk tier, depth, suite-scope.py at Deep]
  FR --> T
  T --> M[Match BUILD evidence to each criterion]
  M -->|all covered| VP[VERIFY PASS]
  M -->|gaps or independence needed| D[One test-engineer in its own worktree]
  D -->|production defect proved| VF[VERIFY FAIL: back to /build]
  D -->|cannot get trustworthy evidence| VB
  D -->|evidence for each REQ| VP
  VP --> N["/clear, then /review"]
  NR --> N
```

The main session runs `/test` and dispatches at most one verifier. BUILD's
results are prior evidence. The verifier selects and runs its own checks.

## Who does what

| Owner | Responsibility | Limit |
| --- | --- | --- |
| Main session | Scope, the candidate comparison, crediting BUILD evidence, the packet, the result | Runs no implementation. Never hands a browser check to the person |
| `test-engineer` | Runs the candidate: browser, HTTP, worker, shell. May add tests, fixtures and test configuration | Changes no production code. Works in an isolated worktree from HEAD |
| `figma-test-engineer` | The same, when a check must prove a match with a Figma design | Reports each mismatch and edits no production code |
| Owner | May ask for full verification of an exempt change | A message does not lower the gate |

## Who owns which rule

| Rule | Owner |
| --- | --- |
| The order of the run, the packet, ownership of test changes, the four results | [commands/test.md](../../claude/commands/test.md) |
| The verifier's method, including mutation probes and serving the candidate | [agents/test-engineer.md](../../claude/agents/test-engineer.md), [agents/figma-test-engineer.md](../../claude/agents/figma-test-engineer.md) |
| Which changes need verification and which are exempt | [verification-triggers.md](../../claude/references/verification-triggers.md) |
| Risk tier and depth | [risk-tiers.md](../../claude/references/risk-tiers.md) |
| Repairs, fix diffs and single observations | [fix-routing.md](../../claude/references/fix-routing.md) |
| Target selection and the saved gate handoff | [target-selection.md](../../claude/references/target-selection.md) |
| The spec pin for this candidate | [spec-pin.md](../../claude/references/spec-pin.md) |
| Old static-analysis failures | [commands/build.md](../../claude/commands/build.md) §Existing static-analysis failures |
| The full-suite decision at Deep | [suite-scope.py](../../claude/skills/code-review-and-quality/scripts/suite-scope.py) |
| Browser checks | [browser-testing-with-devtools/SKILL.md](../../claude/skills/browser-testing-with-devtools/SKILL.md) |
| Codex entry point and verifier role | [codex/skills/test/SKILL.md](../../codex/skills/test/SKILL.md), [test-engineer.toml](../../codex/agents/test-engineer.toml) |

## What gets verified

- Each acceptance criterion maps to a `REQ-###` and its scenarios. Coverage is
  reported per requirement, not per file.
- Each task that BUILD lists under **Handed on** to `/test` is in scope.
- Matching BUILD evidence is credited with its source. A suite pass proves
  only the suite result.
- A high-risk boundary, Deep depth, a protected path and an owner request each
  need an independent probe.
- A change to a rendered surface or a page-facing endpoint needs browser
  evidence. The verifier serves the candidate on `127.0.0.1` itself.
- At Deep, the verifier runs mutation probes, and `suite-scope.py` decides the
  full suite.

## The check

```bash
python3 ~/.claude/skills/code-review-and-quality/scripts/suite-scope.py --base <base>
```

| Exit | Meaning |
| --- | --- |
| 0 | The listed focused tests and the checks the requirements need. No full suite |
| 1 | The full suite runs once, for the printed reasons |
| 2 | **Full suite: Not verified**. Run the full suite |

## Results

| Result | When | Next |
| --- | --- | --- |
| **VERIFY PASS** | Each requirement in scope has executed evidence, the required checks pass, and test-only changes are committed | `/review` |
| **VERIFY NOT REQUIRED** | Every changed file is exempt. The report names each exemption | `/review` |
| **VERIFY FAIL** | A reproduced production defect, with its `REQ-###`, expected and actual | `/build <TICKET> verify fixes` |
| **VERIFY BLOCKED** | The candidate, the handoff, the environment or a capability prevents trustworthy evidence | The smallest action that unblocks |

- A repair is labeled `Scope: fix diff` and ends as **VERIFY PASS (fix diff)**.
- Each changed surface needs a runtime line: what ran, against what, and what
  was observed. A green suite with no runtime line is BLOCKED.
- The report keeps the source of each result. Inherited results and code
  reasoning are not reported as checks the verifier ran.

## Test-only changes

- `/test` may commit tests, fixtures and test configuration as one `test:`
  commit with a `Refs:` trailer.
- `/test` sets a task handed on to it to `Done` when its runtime line passes.
- When a new test proves a production defect, the verifier keeps the
  reproduction as a patch or report and restores its own uncommitted test
  changes.
- The defect then routes to `/build`, to `/spec` or to `/plan`.

## Stops

| Situation | What `/test` does |
| --- | --- |
| The BUILD handoff is missing | VERIFY BLOCKED. It does not invent the evidence or rerun the build |
| Production code changed after BUILD | VERIFY BLOCKED |
| BUILD declared an uncommitted diff | VERIFY BLOCKED until `/build` commits it. The verifier's worktree does not hold it |
| A required browser or Figma capability is missing | VERIFY BLOCKED for that check |
| The comparison of old static-analysis failures has no support | VERIFY BLOCKED |
| `/review` later sets a higher depth | The earlier result does not cover it. Verify again at that depth |

## Limits

- The main session credits BUILD evidence by reading it. No script checks
  that match.
- A production fix makes the previous result invalid. The fix goes through
  `/build`.
- Visual parity with a design is not a machine check. A Figma comparison
  names both screenshots, and a person can still disagree.
- The verifier's worktree starts from HEAD, so it tests commits only.

## Verification

Deterministic, free:

```bash
python3 tools/tests/test-suite-scope.py
bash tools/tests/test-isolated-test-runner.sh
bash tools/tests/test-filter-test-output.sh
```

Live gate cases, paid. State the cost and get the owner's approval first.

```bash
python3 tools/evals/eval.py gates --tag testgate --tag testresult --tag ownertest
python3 tools/evals/eval.py gates --tag verifier --tag verifiersteps
```
