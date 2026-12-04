# Component Response Contracts

Every component in this harness that another component consumes — a hook feeding
the host runtime, a persona feeding an orchestrating command, a command feeding
the next command or the human — communicates through a fixed response shape.
This document is that shape, catalogued once per component and grouped by kind,
per rule 8 (Modules Communicate Through Contracts, `AGENTS.md`): consume the
published interface, never the implementation behind it.

This is a reference, not the source of truth. When a hook, agent, or command
changes its output shape, edit that file first; update this document in the
same change. Nothing automated checks that this document still matches its
sources — review it whenever a file listed below changes shape.

## 1. Claude hooks

`../hooks/` holds the hooks and one sourced library. Each hook is a
script for the event its row names. It reads one JSON object on stdin and prints one JSON
decision object on stdout, always exiting 0 — the decision, not the exit code,
is what the host runtime acts on (per
[code.claude.com/docs/en/hooks](https://code.claude.com/docs/en/hooks)).

| Hook | Event / matcher | Scope | Response shape |
|---|---|---|---|
| `block-agent-push.sh` | `PreToolUse` (`Bash`) | `executor`, `test-engineer` and their Figma variants only (via their frontmatter `hooks:`) | `permissionDecision: "deny"` |
| `block-destructive-bash.sh` | `PreToolUse` (`Bash`) | global | `permissionDecision: "deny"` |
| `require-commit-trailers.sh` | `PreToolUse` (`Bash`) | `executor`, `test-engineer` and their Figma variants only | `permissionDecision: "deny"` on a new commit message without `Refs:` (ADR 0073) |
| `format-edited-file.sh` | `PostToolUse` (`Edit`\|`Write`\|`MultiEdit`) | global | no decision: runs the project's own formatter on the one file, prints one line on failure (ADR 0107) |
| `filter-test-output.sh` | `PostToolUse` (`Bash`) | global, test runners only | `updatedToolOutput` with a shortened passing run, or silent (ADR 0123) |
| `warn-force-push.sh` | `PreToolUse` (`Bash`) | global | `permissionDecision: "ask"` |
| `require-isolated-test-runner.sh` | `PreToolUse` (`Bash`) | global, evidence-gated | `permissionDecision: "deny"` or silent allow |
| `require-worktree-for-writers.sh` | `PreToolUse` (`Agent`\|`Task`) | dispatch of `executor`/`test-engineer` and their Figma variants only | `permissionDecision: "deny"` or silent allow |
| `require-pinned-model.sh` | `PreToolUse` (`Agent`\|`Task`) | dispatch with a per-call `model` to a persona in `claude/agents/` | `permissionDecision: "deny"` or silent allow (ADR 0125) |
| `limit-recon-write.sh` | `PreToolUse` (`Write`) | `repo-recon` only (via its frontmatter `hooks:`) | `permissionDecision: "deny"` for any path but its own report, or silent allow (ADR 0127) |
| `require-handoff-report.sh` | `SubagentStop` | `executor`, `test-engineer` and their Figma variants only | `decision: "block"` or silent allow |
| `warn-stale-base.sh` | `SessionStart` (`startup`\|`resume`) | global | `systemMessage` + `additionalContext`, or silent |
| `eval-todo-hint.sh` | `SessionStart` (`startup`\|`resume`) | global | same envelope as `warn-stale-base.sh` with the one line `evals: <n> tickets without recall, <m> bugs without a case — run eval.py todo`; silent on zero, failure or more than 2 seconds |
| `reinject-ticket-files.sh` | `SessionStart` (`compact`) | global | plain stdout naming the ticket's `docs/tickets/<TICKET>/<TICKET>-{open,todo,plan}.md`, or silent |
| `log-failure-event.sh` | `StopFailure`, `PermissionDenied` | global | silent; appends one JSON line to `~/.claude/logs/failures.jsonl` (never `tool_input`) |
| `worktree-readiness.sh` | not a hook — a sourced shell function | shared library | `0`/`1` return + one line on stdout |

### `PreToolUse` deny/ask — `{hookSpecificOutput: {hookEventName, permissionDecision, permissionDecisionReason}}`

`block-agent-push.sh`, `block-destructive-bash.sh`, `require-isolated-test-runner.sh`,
`require-worktree-for-writers.sh`, `require-pinned-model.sh`, and
`limit-recon-write.sh` all deny with:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "<one paragraph, addressed to the caller>"
  }
}
```

`warn-force-push.sh` uses the same envelope with `"permissionDecision": "ask"` —
the one hook in this set that interrupts for confirmation rather than refusing
outright, reserved for a force-push to `main`/`master`, `push --mirror`, and a
plain push from a local IDE session (`CLAUDE_CODE_REMOTE` unset).

A command not matched by the hook's own trigger condition produces no stdout at
all — an empty response is a silent allow, not a passing decision to report.

**Consumers and specifics:**

- **`block-agent-push.sh`** denies `git push` in every spelling (aliases and
  common typos normalized first) and the `gh` commands that publish without the
  word push (`pr create`, `pr merge`, `release create`, `repo sync`). Scoped to
  the writer personas by their own frontmatter, not globally.
- **`block-destructive-bash.sh`** hard-blocks a fixed list of destructive
  commands, globally, regardless of persona.
- **`require-isolated-test-runner.sh`** denies a bare `php artisan test` /
  `phpunit` / `paratest` invocation only when *both* conditions hold: the
  project ships `bin/worktree-test.sh`, and more than one Git worktree is
  currently live. Either missing, it allows silently — this hook never assumes
  a project wants the discipline. The denial reason names the replacement
  command (`composer test`) and explains the shared-database failure mode it
  prevents.
- **`require-worktree-for-writers.sh`** gates dispatch of the writer
  personas via the `Agent`/`Task` tool. It denies when: the dispatch
  input cannot be verified (missing/malformed JSON, non-string fields); `cwd`
  is missing, unreadable, or not a verifiable Git checkout; `HEAD` is detached;
  the checkout is the default branch in the main (non-worktree) checkout; or
  `worktree_infrastructure_ready` (below) reports not-ready. A parser failure
  (no `jq` and no `python3`) still returns a valid deny JSON via a
  dependency-free fallback string, never a raw shell error.

### `SubagentStop` block — `{decision: "block", reason}`

`require-handoff-report.sh` reads the writer persona's report — the latest
`SubagentHandback` call in its transcript, plus any text after it; the last
assistant message when there is no handback (ADR 0116) — and denies completion with:

```json
{"decision": "block", "reason": "Handoff report incomplete — add: <missing pieces>. The orchestrator accepts evidence, not a completion claim."}
```

It checks four things by pattern, not by meaning — a shape check, not a
truth check: verification language paired with an outcome word, the word
`commit`, working-tree language, and no first-person announced next step
("Next, I'll …") without a named blocker. Missing any one names it in
`reason`. It blocks **at most twice** per agent run (a counter keyed by
`agent_id` in `$HARNESS_HANDOFF_STATE_DIR`; a third stop goes through and
resets it) and allows silently on any transcript-read failure, so a broken
hook can never wedge a build. The Codex adapter (`policy.py`) applies the same
contract to `last_assistant_message`. Scoped to the writer personas only; every other persona passes
through untouched.

### `SessionStart` — `{systemMessage, hookSpecificOutput: {hookEventName, additionalContext}}`

`warn-stale-base.sh` runs at session start and warns, never blocks (a
`SessionStart` hook has no deny path):

```json
{
  "systemMessage": "<the same warning, verbatim>",
  "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "<the same warning, verbatim>"}
}
```

It fires under exactly two conditions: the checkout sits *on* the default
branch and is behind `origin/<default>` (`git pull` fixes it), or a fresh
ticket worktree carries no commits of its own yet and is behind (its base was
already stale when `claude --worktree` branched from local `HEAD`). Every
other arrangement — ongoing branch work, a checkout already current — produces
no output. It also folds in the infrastructure-readiness check (next section)
ahead of the Git-base check, so both concerns surface in one startup message.
Called with `--report`, it emits this JSON directly; this is the entry point
the Codex adapter (§2) reuses.

### Shared library — `worktree_infrastructure_ready(top)`

Not a hook. A shell function sourced by `require-worktree-for-writers.sh` and
`warn-stale-base.sh`. Contract: **return 0 with no output on ready, return 1
with one explanatory line on stdout on not-ready.** It looks for the project's
own `bin/worktree-doctor.sh --infrastructure`; when absent, it falls back to
comparing the current worktree against the main checkout for that same file.
Callers turn a `1` into their own response shape (a `deny` in the writer-dispatch
hook, a plain warning line in the session-start hook) — this function never
speaks the hook protocol itself.

## 2. Codex hook adapter

Codex has one native hook entry point per event, not eight. `../../codex/hooks.json`
routes `SessionStart`, `PreToolUse` (`Bash`\|`Agent`\|`spawn_agent`), and
`SubagentStop` (writer roles only) to a single script:

```
python3 "$HOME/.codex/hooks/policy.py" [role]
```

`policy.py` is the only Codex-side hook logic. It normalizes the Codex payload
shape to the Claude one, then **calls the same bash hooks above as
subprocesses** (`SHARED = .../claude/hooks`), passing through their JSON output
byte-for-byte when they return one. The two harnesses share one set of policy
reasons; nothing is reimplemented or restated in Python.

**Response shape by event**, matching Claude's own envelopes:

| Event | Response |
|---|---|
| `SessionStart` | delegates entirely to `warn-stale-base.sh --report` |
| `PreToolUse` | `{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision, permissionDecisionReason}}` |
| `Stop` / `SubagentStop` | `{decision: "block", reason}` or `{}` |

**What `policy.py` adds beyond delegation:**

- **Role-scoped dispatch denial.** A Codex persona itself may never dispatch
  another agent (`Harness personas may not dispatch other agents.`) — Codex has
  no per-persona tool grant to enforce this by omission, so the adapter denies
  it explicitly for every role.
- **A read-only shell allowlist** (`read_only_shell()`) for the five reader
  roles (`repo-recon`, `code-reviewer`, `blind-reviewer`, `security-auditor`,
  `distributed-systems-reviewer`), because Codex sandboxing has no equivalent to
  Claude's `tools:` frontmatter grant. It permits a fixed command set (`pwd`,
  `ls`, `cat`, `head`, `tail`, `nl`, `wc`, `stat`, `readlink`, `realpath`,
  `true`, bounded `rg`/`sed -n`, and `git --no-pager {status,diff,show,log,...}`
  with `--no-ext-diff --no-textconv` on diff/show/log) and denies everything
  else with `permissionDecisionReason: "This persona may only read repository
  evidence..."`. Edits, notebook/REPL tools, and any further dispatch are
  denied outright for readers regardless of shell content.
- **Unrecognized role** (not in the writer or reader sets) raises and is
  reported through the same failure path below — never silently allowed.
- **A single failure path.** Any parse, subprocess, or validation failure
  becomes, per event: a `SessionStart` context message, a `Stop`/`SubagentStop`
  block, or a `PreToolUse` deny — each carrying `"Codex harness policy could not
  verify this call: <error>"`. Codex never receives a bare stack trace or a
  silent pass on a broken hook input.

## 3. Claude agent report contracts

Personas live in `../../claude/agents/`. Each is invoked with a bounded
task packet and returns one report in a fixed shape; each persona's
`description` and the command files name who dispatches it and when.

| Persona | Report shape | Finding ids |
|---|---|---|
| `repo-recon` | `## Recon: [area]` markdown template | — |
| `executor` | bullet-list handoff (consumed by `require-handoff-report.sh`, §1) | — |
| `test-engineer` | bullet-list evidence-per-`REQ-###`, or `## Test Coverage Analysis` template | — |
| `figma-executor` | the `executor` report: same body, plus the Figma tools (ADR 0118) | — |
| `figma-test-engineer` | the `test-engineer` report: same body, plus the Figma tools (ADR 0118) | — |
| `code-reviewer` | `## Review Summary` template, `APPROVE`\|`REQUEST CHANGES` | `CODE-N` |
| `blind-reviewer` | `## Blind Review` template | `BLIND-N` |
| `security-auditor` | `SEC-N` findings list | `SEC-N` |
| `distributed-systems-reviewer` | `DIST-N` findings list | `DIST-N` |
| `spec-reviewer` | `## Independent specification review` template, `PASS`\|`FAIL`\|`BLOCKED` | `SR-N` |
| `plan-reviewer` | `## Independent plan review` template, `PASS`\|`FAIL`\|`BLOCKED` | `PLAN-N` |

### `repo-recon`

The `## Recon: [area]` template in `../agents/repo-recon.md` §Report: Rules
and precedent, Verification, Touch points (for `/plan`), Claimed reuse,
Constraints, Unknowns. Reads widely; only pointers, verification, constraints
and unknowns leave its context — its own reads never enter the caller's.
It writes that report to `docs/tickets/[TICKET]/[TICKET]-recon-[area].md` (Write is
limited to that path by `limit-recon-write.sh`). Its reply is short: the path,
hit counts per section, and key Unknowns.

### `executor`

No fenced template — a fixed bullet checklist that `require-handoff-report.sh`
(§1) and `commands/build.md` both parse by content, not by markup:

- behavior implemented; tests added/changed;
- exact verification commands and outcomes;
- workstream verification when applicable;
- required checks not run and why;
- commit message/id;
- working-tree state;
- required scope expansion; anything noticed but untouched;
- blocker, if incomplete.

### `test-engineer`

Dispatched by `/test`: one evidence entry per in-scope `REQ-###` (test/check,
exact command and outcome, candidate/version, unverified portion — evidence
provenance distinguished from inherited results and code reasoning), reproduced
defects, test-only files/commits and tree state, required checks not run.
Asked only for coverage analysis instead, it returns the `## Test Coverage
Analysis` template (Current Coverage / Recommended Tests / Priority).

### `code-reviewer`

The `## Review Summary` template in `../agents/code-reviewer.md` §Review
Output Template. It starts with the count line (ADR 0099), then the verdict,
BLOCKER / REQUIRED / ADVISORY with `CODE-N` ids, the REVIEW.md checklist
(ADR 0103), the Root-cause check for a bug fix (ADR 0097), What's Done Well,
and a Verification Story that includes the weakened-test list.
`REQUEST CHANGES` while any BLOCKER or REQUIRED finding is unresolved,
`APPROVE` otherwise — a review recommendation, never a release verdict.

### `blind-reviewer`

```markdown
## Blind Review

**Findings:** N BLOCKER · N REQUIRED · N ADVISORY · N intent-dependent — or **Nothing to fix.**

**What this change appears to do:** [2-4 sentences, read from the diff alone]

### BLOCKER
- [BLIND-1] [file:line] (confidence: high|med|low) [...]

### REQUIRED
- [BLIND-2] ...

### ADVISORY
- [BLIND-3] ... [behavior + recommended action]

### Intent-dependent
- [BLIND-4] [file:line] [the two readings, and what would settle it]

### Not verified
- [what could not be determined, and the command/file that would settle it]
```

Receives the diff alone — no spec, plan, acceptance criteria, or goal. "What
this change appears to do" and the Intent-dependent section are unique to this
persona; `/review` (§5) is the only place both get resolved, since only it
holds the diff and the actual intent together.

### `security-auditor`

`SEC-N`, disposition (`findings.md` §Dispositions), confidence, file:line, attack
path/failure mode, impact, specific remediation. No GO/NO-GO, no dispatch of
another agent.

### `distributed-systems-reviewer`

`DIST-N`, disposition (`findings.md` §Dispositions), confidence, file:line, failure
scenario, recommendation, in the fenced report template of
`agents/distributed-systems-reviewer.md`.

### `spec-reviewer`

The `## Independent specification review` template in
`../agents/spec-reviewer.md` §Findings and result: the candidate fingerprint
the caller supplied, the result, the BLOCKER / REQUIRED / ADVISORY counts,
then Findings (`SR-N`, severity first), Coverage and Not verified. Its
severities are defined in that file for a specification, not in `findings.md`.
`/spec` saves the report unchanged in the review receipt, and
`check-spec-review.py` reads it there (`spec-review-gate.md` §3).

### `plan-reviewer`

The `## Independent plan review` template in `../agents/plan-reviewer.md`
§Findings and result: the same header and sections as `spec-reviewer`, with
`PLAN-N` findings. Its severities are defined in that file for a plan.
`/plan` saves the report unchanged in the review receipt, and
`check-plan-review.py` reads it there (`plan-review-gate.md` §3).

### Shared conventions

Confidence (`high`/`medium`/`low`) travels separately from the disposition — a
low-confidence finding keeps its true disposition, marked low-confidence,
rather than being downgraded. When a defect is an instance of a pattern, the
finding names the class and lists every instance in the diff, so one fix round
removes all of them (ADR 0089). Style is not a finding: formatting, layout,
import order and naming taste belong to the project's formatter and linter,
unless that linter fails on a changed line or `REVIEW.md` asks (ADR 0107).
Every finding, ADVISORY included, states what a user or developer would
notice and a recommended action. A finding only a browser can settle is
written as a check (page, steps, what to look for); `/review` routes it to
`/test`, and to the owner only when the verifier cannot run it.
Under `Scope: diff` (the default) a persona reports only defects the diff
introduces, reaches or makes worse, and writes ADVISORY findings as one line;
under `Scope: wide`, a defect present at the candidate base that the
diff does not introduce or reach is marked `pre-existing` (`findings.md` §Scope, §Dispositions, ADR 0154).
When the packet holds the project's `REVIEW.md`, its definition of Important
(BLOCKER or REQUIRED), its do-not-report list and its always-check rules apply
(ADR 0091, 0094). Use the reporting threshold in `findings.md`.
A `maxTurns` cap ending a run early is reported as a partial result with everything unexamined named explicitly; a truncated
report is never presented as clean or complete. No persona issues GO/NO-GO,
and no persona invokes another agent or slash command — only a command or the
user orchestrates (`AGENTS.md` §Agent orchestration).

## 4. Codex roles

The roles live in `../../codex/agents/*.toml`, one per dispatched Claude persona plus
`executor-high` (a higher-effort/different-model variant of `executor` for
build-orchestrator-selected high-risk workstreams). **Their response contract
is not redefined — each role's `developer_instructions` explicitly directs it
to read and follow the matching file in §3**, e.g.:

```
Read ~/.codex/references/workflow-runtime.md, then ~/.claude/agents/executor.md.
... Follow the shared persona body ... Claude frontmatter does not configure Codex.
```

| Role | Claude persona followed | Model | Sandbox |
|---|---|---|---|
| `repo-recon` | `repo-recon` | `gpt-6.2-sol` (medium) | read-only |
| `executor` | `executor` | `gpt-6.2-sol` (medium) | workspace-write |
| `executor-high` | `executor` | `gpt-6.2-astra` (medium) | workspace-write |
| `test-engineer` | `test-engineer` | — | workspace-write |
| `code-reviewer` | `code-reviewer` | — | read-only |
| `blind-reviewer` | `blind-reviewer` | — | read-only |
| `security-auditor` | `security-auditor` | — | read-only |
| `distributed-systems-reviewer` | `distributed-systems-reviewer` | — | read-only |
| `spec-reviewer` | `spec-reviewer` | `gpt-6.2-sol` (high) | read-only |
| `plan-reviewer` | `plan-reviewer` | `gpt-6.2-sol` (high) | read-only |

`[agents] enabled = false` on every role (no further dispatch), and every role
wires `[[hooks.PreToolUse]]` to `policy.py <role-name>` (§2) as its enforcement
— Claude enforces the same boundary through tool grants and hook frontmatter
instead, but the response shape each role produces is identical either way.

## 5. Command stage-gate contracts

The commands live in `../../claude/commands/` and own the pipeline
(`docs/harness-map.html` §Pipeline): `/spec -> /plan -> /build -> /test -> /review -> /release`.
Intake (the `intake` skill) precedes ticket specifications. For initial verification use
`verification-triggers.md`; for repairs and evidence requests use
`fix-routing.md`. Stage reports survive a session switch through the handoffs
in `target-selection.md`.

| Command | Artifact | Terminal states |
|---|---|---|
| `/spec` | `docs/tickets/[TICKET]/[TICKET]-SPEC.md` (a multi-capability initiative adds a `## Capability Map` section, not files), and beside it the review receipt `[TICKET]-definition-review.md` | Draft \| Needs reapproval \| Approved |
| `/plan` | `docs/tickets/[TICKET]/[TICKET]-plan.md` / `-todo.md`, or a bounded `SPEC CONFLICT` | Draft \| Needs replan \| Approved, Ready for `/build` |
| `/build` | scoped local commits | **BUILD COMPLETE** \| **BUILD BLOCKED** |
| `/test` | verification report and any test-only commits | **VERIFY NOT REQUIRED** \| **VERIFY PASS** \| **VERIFY FAIL** \| **VERIFY BLOCKED** |
| `/chain` | none of its own: the artifacts, handoffs and commits of the stage runs it starts | the `/release` verdict \| **CHAIN STOPPED** |
| `/review` | the review SARIF `docs/tickets/[TICKET]/[TICKET].sarif`, one per ticket, committed | count line, or **REVIEW BLOCKED** |
| `/release` | — (a decision only) | **GO** \| **NO-GO** \| **SHIP BLOCKED** |

### `/build` → BUILD COMPLETE / BUILD BLOCKED

**BUILD COMPLETE** only when every selected task `/build` owns is implemented
(tasks handed on to `/test` or a person are listed, not implemented), every
workstream integrated, every plan checkpoint in scope executed and passed,
required verification meets `../commands/build.md` §3 with executed evidence, scoped local commits
are complete (or the uncommitted exception was explicitly requested), and the
tree is in the expected state. **BUILD BLOCKED** in every other terminal
state — never reported with open blockers, skipped checkpoints, or unimplemented
selected tasks. Both include: tasks/workstreams completed, handed on or
blocked (with blocker and routing stage), checkpoints and outcomes, commits, exact
verification commands/outcomes, required scope expansions, untouched items
noticed, branch/tree state, the full candidate identity, and actual run
metrics when exposed (never estimated).

### `/test` → verification report

Use [the verification command](../commands/test.md) for the result and evidence
fields. A PASS identifies the candidate and the executed evidence for each
in-scope requirement, including its source. A repair carries unaffected
evidence forward and identifies what was checked on the new revision.

### `/review` → findings and requirement evidence

[The review command](../commands/review.md) owns the report. [Findings](findings.md)
owns scope, dispositions, aliases, advisory IDs and the SARIF format. The report
includes the evidence for each requirement and the status of earlier open findings.

### `/release` → GO / NO-GO / SHIP BLOCKED

[The release command](../commands/release.md) owns the decision criteria,
report template and owner-selected next steps. GO establishes readiness.
External actions require their own authorization.

## 6. Operator tools

Scripts under `../../tools/` and `../../codex/bin/` are invoked directly by
a human or by CI, not dispatched as agents. Each has a fixed exit-code and
stdout contract.

### Shared validator contract

`validate-frontmatter.py`, `validate-artifact-paths.py`, and
`check-references.py` share one output shape: a per-item status line, then one
summary line.

```
<check-name>: <n> checked -- <m> problem(s) -- PASSED|FAILED
```

Item-line prefixes differ by what they guard: `ok `/`FAIL` (frontmatter),
`ok  `/`FAIL` with an indented `L<n>: <token> -- not a canonical artifact path`
(artifact paths), `BROKEN` (references). **Exit 0 when clean, 1 on any
violation** — all three, no exceptions.

| Tool | Guards |
|---|---|
| `validate-frontmatter.py` | Reviewer `tools:` grants, writer `hooks:` blocks, and the three settings.json pins stay as `docs/adr/0055` declares them |
| `validate-artifact-paths.py` | One canonical spec/capability-map/plan/todo path convention across every pipeline file that names one |
| `check-references.py` | Every relative cross-reference (`../`, `./`, `templates/`) between harness files resolves |

### `link_dotfiles.sh`

`link_dotfiles.sh [-y|--yes] [-n|--dry-run] [-h|--help]`. Prints its plan,
asks for confirmation (required non-interactively via `-y`), then links.
**Exit 0** on success or a completed dry run; **exit 1** when declined or on
any link failure, having changed nothing beyond what completed atomically.

### `run-metrics.sh`

`run-metrics.sh [session.jsonl | --list | --since T --until T | --large-lines N]`.
Reports measured-only figures (never estimated) from a transcript: tool-call
batching, token usage, main/subagent split, oversized inline results. **Exit 1**
on a missing dependency (`jq`), bad argument, or unreadable transcript; **0**
otherwise, including `--list`/`--help`.

### `codex-worktree`

`codex-worktree [--dry-run] [--no-setup] TICKET [-- CODEX_ARGS...]`. Creates or
reuses `.codex/worktrees/<ticket>` on branch `codex/<ticket>`, copies
`.worktreeinclude` matches, runs the project's `bin/worktree-setup.sh` when
present, verifies checkout readiness via `require-worktree-for-writers.sh`
(§1) before and after setup, then execs `codex` in that checkout. Every
message is prefixed `codex-worktree: `. **Exit 0** on success or a completed
dry run; **exit 1** on any `RuntimeError`/`OSError`/`ValueError` (printed to
stderr as `FAILED: <reason>`, checkout retained for retry); **exit 130** on
`KeyboardInterrupt` (checkout retained). A per-ticket flock prevents two
launches of the same ticket from racing.
