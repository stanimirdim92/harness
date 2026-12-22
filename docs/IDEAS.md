# Ideas

The unjudged parking lot — things worth doing that haven't been decided
yet. Format and how this differs from `docs/adr/*.md` (judged, built) is
defined in `claude/references/records.md`; don't
duplicate that explanation here.

Add freely, one line if that's all there is, but say what makes it worth
doing, not just what it is.

## Parked

- **Fix the class of bug, not the one line** — **S**. A reviewer names the
  pattern behind a finding, and the executor searches the change for the same
  defect before it hands back. No text in `claude/commands/build.md`,
  `claude/references/fix-routing.md` or the executor asks for this today.
  Anthropic made this change with three others: diff-only re-review, no
  repeated findings and a step back after three rounds. Together they cut
  changes that needed five or more review rounds from 8.9% to 1.5%. The post
  does not give the effect of each change. Probe it on a real ticket first.
  Source: `claude.dev/blog/solving-code-review-at-anthropic/` (2026-10-15).
- **Main-session read-size gate (the `shunt` pattern)** — **S**. Spotify's
  `shunt` plugin (`spotify/portal-ai-plugins` → `plugins/shunt/`, v0.2.0; the
  `sorantis` fork stops six days before it landed) turns "don't read big files
  inline" from a CLAUDE.md sentence into a `PreToolUse` hook: a `Read` without
  `offset`/`limit`, or `cat|head|tail|less|more`, on a file over 350 lines is
  denied with a redirect to a bulk reader. Same lesson 0044/0049/0055 applied
  here — a guarantee the config states is one the harness enforces — and the
  sentences it would enforce are still advisory:
  `claude/references/repository-precedent.md` §1 "Do not turn a
  bounded check into an inline repository survey" and `CLAUDE.md` §Session and
  context "Keep raw tool output … out of active context". The reader half is
  already the stronger one here: `repo-recon` reports `path:line` pointers
  (`agents/repo-recon.md` rule 1), which shunt's worker cannot — `bulk-read`
  streams unnumbered `cat` output and its README lists editing under "What
  doesn't get delegated". Only the forcing half is missing. Shape if adopted:
  one hook on `Read` + `Bash`, **main session only** — hook input carries
  `agent_id` inside a subagent, so every persona is exempt and recon and
  executors keep whole-file reads; `hookSpecificOutput` deny form, not shunt's
  legacy `decision`; fixtures in `tools/tests/test-hooks.sh` including the cases
  shunt's own evals get wrong (`cat f 2>/dev/null` and `cat a b c` pass its
  `>`/first-argument checks; `head -100 f` is blocked and eval #5 asserts it).
  Adopting it amends ADR 0051, which rejected size as a dispatch trigger — a
  size gate forces dispatch by size in practice. **Revisit when** the
  observation period's `run-metrics.sh` "LARGE TOOL RESULTS" section shows the
  main session repeatedly taking whole-file results over the threshold in areas
  a bounded check or recon should have covered, or 0051's own revisit clause
  fires (bounded checks expanding into inline surveys). Related: run
  `repo-recon` on a cheaper model for pure inventory questions — the cost lever
  shunt actually pulls (Gemini 2.5 Flash worker); ours is isolated context at
  the same per-token price. Source: Spotify Engineering, "Portal by Spotify cut
  my Claude Code token usage by 90%" (2026-09). The 90% is displaced
  main-context input estimated as chars/4 on an internal 162K-line Java
  monorepo; worker-side tokens and the follow-up targeted read an edit needs
  are not counted, and the committed fixtures (largest 602 lines) cannot
  reproduce the table.

- **Unattended-run prompt addition (Opus 5.5)** — **S**. It is worth doing for
  runs with nobody to answer, such as headless `claude -p` evals and scheduled
  agents. In those runs an early stop wastes the run. The Opus 5.5 guide says
  the model "is responsive to instructions that name the specific kinds of
  early stop you want it to avoid". Source:
  `platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5`,
  section "Unattended agentic runs". Conditions from the guide:
  - Add it at the end of the system prompt from the first request. A later
    addition changes `system` and invalidates earlier thinking blocks.
  - Leave it out of human-in-the-loop sessions, so not the interactive main
    session.
  - Keep a confirmation step for risky or irreversible actions.
  - Expect more tool calls and output tokens per task.

  The guide's text, verbatim:

  > A standing instruction from the user, the person you are working for. It
  > is about how your turns end. A message with no tool call in it ends your
  > turn, and the work stops there until you are asked to continue. The user
  > has seen you end turns in four ways while work they asked for was still
  > owed, and does not want any of them. One: a long summary of what was done
  > that closes by announcing the next step and has no tool call, so the next
  > thing never starts. Two: an offer to carry on with something unless the
  > user would prefer otherwise, which stops to wait for an answer the user
  > was not going to give. Three: a list of decisions for the user when, by
  > your own account, none of them blocks the rest of the work. Four: deciding
  > that this is a good place to report, because the turn has been long or a
  > milestone is done. Status notes are welcome, and so are your
  > recommendations on open decisions, but put them in the same message as
  > your next tool call and carry on with whatever does not depend on the
  > user's answer. If you notice yourself inviting the user to redirect you or
  > offering to wait, delete it and do the next thing. The stops the user does
  > want are the ones where nothing can move without them, or where the thing
  > blocking you is deliberately protected from you. This does not override
  > the need for confirmation on risky or destructive actions.

  Related, same page, section "Time signals for multiagent harnesses": a
  harness line such as `elapsed 340s / 1200s` after each message makes the
  model pace its work. Without a budget, the guide suggests one sentence:
  "Time matters here: do not spend time that can be avoided, and the earlier a
  correct result is obtained, the better." The budget is advisory, so keep a
  hard timeout.

- **Unattended pipeline as a workflow** — **L**. The owner's end goal is a
  ticket in and a reviewed candidate out, with nobody waiting between stages.
  ADRs 0109, 0114 and 0115 built this as Python runners. ADR 0119 removed
  them on 2026-11-03. They needed unattended modes in `/spec`, `/plan` and
  `/release`, and a `HANDOFF:` line only the runners read.

  **Shape.**
  - `/spec`, `/plan` and `/release` stay interactive; they hold the owner's
    judgment.
  - A `workflows/pipeline.js` (`/pipeline <TICKET>`) runs `/build` → `/test`
    → `/review` in fixed steps. Each stage's result line is the handoff:
    `BUILD COMPLETE`, `VERIFY PASS` / `VERIFY NOT REQUIRED`, the review count
    line and the review SARIF file.
  - Review fixes loop as `/build <TICKET> review fixes` → `/test` →
    `/review`, up to round 3 (ADR 0089).
  - It never pushes or ships.

  **Start conditions.**
  - An approved, committed plan, with a pre-authorization (`TD-###`) for each
    foreseeable stop (ADR 0116).
  - For distributed changes, the plan's Failure Modes table (ADR 0134), so
    design flaws are settled before code exists.
  - The project's readiness check passes in the ticket worktree: dependencies,
    frontend build, commit hooks and per-checkout databases.

  **Stop and notify the owner on:**
  - a blocker or decision with no pre-authorization;
  - VERIFY FAIL twice;
  - review round 3;
  - a pre-existing BLOCKER or REQUIRED finding (an owner decision);
  - any stage that ends without its result line.

  **What the LD-536 experiment (2026-11-13) showed an unattended run must
  survive.** Two arms ran the same ticket from the same base in `claude -p`
  sessions:
  - A headless `/test` ended its turn while the verifier ran in the
    background. The session exit killed the verifier, and the next `/review`
    blocked: $22 for no result. Fixed by the wait rule in `AGENTS.md`
    §Agent orchestration (ADR 0132).
  - The repo's shared `core.hooksPath` called a script that the base commit
    lacked, so every commit failed. The auto-mode classifier refused to
    switch hooks off; copying the current hook files in was the way through.
  - A fresh worktree had no frontend build, so 23 unrelated tests failed with
    `ViteManifestNotFoundException`. The readiness check must build it
    (`bin/worktree-setup.sh --build`).
  - The old command order (`/build` → `/review` decides → `/test`) made a run
    block and loop. Now `/test` follows `/build` and decides the exemption
    (ADR 0132).
  - Pre-existing defects surface at review: a 1-hour admin-role cache, and an
    unauthenticated log viewer (a BLOCKER). The run must stop on them, not
    fix them inside the ticket.
  - Parallel workstreams cost 1.6× for no quality gain (ADR 0136), so the
    pipeline runs them sequentially unless the owner asks.
  - Cost per stage, sequential arm: `/build` $3.23, `/test` $6.63, `/review`
    $22.88. Review is the costly stage. Shared tests for repeated classes
    (ADR 0135) and the plan's Failure Modes table cut fix rounds.

  **Prompting.** Needs the unattended-run prompt addition above, so runs do
  not stop early, and `subagentPromptCacheTtl: "1h"` (set 2026-11-13), so
  long verifier waits keep their cache.

  **Logging (built 2026-11-14).** `log-failure-event.sh` appends each
  `StopFailure` and `PermissionDenied` event to `~/.claude/logs/failures.jsonl`.
  Nothing reads it yet: open it by hand to see why a run stopped. A reader
  in `/release` or `run-metrics.sh` is still to be built.

  **Ready when** the next 3–5 tickets go `/build` → `/test` → `/review`
  interactively with no owner answer mid-run.

- **Executor stop hook that runs the typecheck** — **S**. From the Claude
  Code best-practices page (2026-11-13). `require-handoff-report.sh` checks
  the report's shape, not its truth. A SubagentStop hook on the executor would
  run the project's declared typecheck (PHPStan, `tsc --noEmit`). On failure it
  sends the executor back. It finds the typecheck the way
  `format-edited-file.sh` finds the formatter.
  - Cost: typecheck time on every executor stop.
  - Probe first: on 3–5 real tickets, count the executor handoffs whose
    typecheck fails although the report says it passed. Build it only if
    that happens.

- **Turn the OS sandbox back on (revisit ADR 0085)** — **M**. From the
  Claude Code sandboxing docs (2026-11-13). The docs trace ADR 0085's error,
  `bwrap: loopback: Failed RTM_NEWADDR`, to Ubuntu's AppArmor limit on user
  namespaces. This machine has `kernel.apparmor_restrict_unprivileged_userns
  = 1` and no `/etc/apparmor.d/bwrap` profile.
  - Fix: add the docs' `bwrap` AppArmor profile with `userns` (needs sudo).
    Then set `sandbox.enabled`, `allowUnsandboxedCommands: false`,
    `failIfUnavailable: true` and `sandbox.credentials` deny entries.
  - Why: a Bash deny rule matches text only. `/usr/bin/curl` or `sh -c` gets
    past it. The sandbox enforces file and network limits for every command.
  - Cost: a sandboxed command has a private `localhost`, and database drivers
    ignore the proxy. Tests against the host MySQL need `excludedCommands`,
    and those commands run without limits.
  - Probe: run leadbuster's full suite and one `/build` in the sandbox.
  - Scope: the sandbox covers Bash, PowerShell and Monitor only. Hooks, MCP
    servers and the file tools run outside it, so keep the `Read` denials.
  - Linked worktrees work: writes to the shared `.git` are allowed, while
    its hooks and config stay denied.
  - With it on, add `Bash(dangerouslyDisableSandbox:true)` as an `ask` rule,
    so an unsandboxed retry always asks. Consider `denyRead` on `~/` with
    explicit allows for the paths tools need.
  - Since v2.1.324, `sandbox.autoAllowBashIfSandboxed` defaults to `false`.
    A sandboxed command still asks unless an allow rule or this key says
    otherwise, so the sandbox no longer cuts prompts by itself.

- **Executor advisor consult line** — **S**. From the settings docs
  (2026-11-13). Executors may consult the advisor, but no prompt line says
  when. Add one line: consult before the first edit of a task and before
  the handoff. Probe on 3 tickets: count the executor findings that review
  later reports, with and without the line.

- **`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`** — **S**. Meant to strip credentials
  from the environment of commands that Claude Code runs, so `env` cannot
  print a token. The settings reference (2026-11-14) states other effects:
  `1` turns off the sandbox's auto-allow and ignores
  `allowNestedUserNamespaces: true`. The credential effect is unconfirmed.
  Probe it with the sandbox entry above: run `env` with and without it, and
  check that tests and `gh` still get the variables they need.

- **Smaller skill listing** — **S**. From the settings reference
  (2026-11-14). `skillListingBudgetFraction` (default 0.01 of the context)
  and `skillListingMaxDescChars` (default 1536) size the skill list that
  every session loads. Lowering them saves tokens on every turn, but a cut
  description can stop a skill from triggering.
  - Probe: measure the listing's tokens, then lower both values. Check on
    3–5 sessions that `/spec`, `/plan` and the skills they select still
    load when they should.

- **Root-owned managed settings for the guards** — **M**. Hooks in a
  root-owned `/etc/claude-code/managed-settings.json` that call root-owned
  copies of the guard scripts. An agent then cannot edit or remove a guard,
  even with write access to `~/.claude`. Needs `sudo` for every guard change.
  Never set `allowManagedHooksOnly`, `allowManagedPermissionRulesOnly` or
  `strictPluginOnlyCustomization`: they would switch off the user-level
  hooks, rules and plugins this harness depends on.

- **Freeze approved acceptance criteria** — **S**. From
  "Effective harnesses for long-running agents" (Anthropic, 2025-11-26):
  the feature list is JSON because "the model is less likely to
  inappropriately change or overwrite JSON files compared to Markdown
  files", and agents may only flip its `passes` field. The risk is an agent
  rewording or dropping a criterion so the work looks done. Here the spec
  criteria are Markdown; `check-spec`, `check-plan` and `check-ledger`
  check structure, but nothing blocks edits to approved criterion text.
  - Shape: a check that fails when approved criterion text changes after
    approval; verifiers change status only. No JSON migration. JSONL fits
    append-only logs, not in-place status.
  - Keep ADRs, plans and progress notes in Markdown: the articles keep
    that kind of content as prose too.
  - **Revisit when** probes on real tickets show an agent edited approved
    criterion text. Unmeasured so far.

- **Frozen checks written before `/build`** — **M**. From "Let the
  verifier review the implementation, and review the contract" (Tessl,
  2026-12-11): a check must state what the requirement says, not what the
  code already does. Here one executor writes the failing test and the code,
  and `/test` credits that test as `REQ-###` evidence by reading it
  (`docs/workflows/test.md` §Limits: "No script checks that match").
  Mutation probes at Deep show that a test is sensitive, not that it checks
  the scenario. Related to the entry above, which freezes the criterion
  text; this one freezes the check.
  - Shape: after plan approval, an agent that is not the executor writes
    one failing check per GIVEN/WHEN/THEN scenario. A hook or diff check
    refuses executor edits to those files. A wrong check goes back through
    an owner amendment (`spec-quality-gates.md` §2), never a quiet edit.
    `/test` runs the frozen checks.
  - Cost: one more agent run per build. Scenarios that need a browser or a
    person stay as they are.
  - **Revisit when** a review or a production defect shows a test that
    passed but did not check its `REQ-###` scenario. Unmeasured so far.

- **Pruning pass and a word budget per command file** — **M**. Owner agreed
  on 2026-11-21 to do it at the next harness update. Commands keep growing:
  from 11-10 to 11-21, `review.md` went from 2,428 to 3,102 words (+28%),
  `code-reviewer.md` +24% and `test-engineer.md` +15%. Each incident adds a
  clause and almost none are removed. The cost showed on 11-21: the ADR 0142
  `/code-review` trial never ran for 3 days, because a `skillOverrides` entry
  from `bc7826b` contradicted it. Shape: find clauses that no session
  transcript or SARIF shows being exercised, remove them, and set a word
  budget per command file that a check enforces.

## Considered and rejected

| Idea | Reason rejected |
|---|---|
| `repo-recon` on Haiku 5.5 (`claude-haiku-5-5`) to cut recon cost | Spec-eval on LD-380 (2026-10-11, branch `experiment/haiku-recon`) scored worse than the Sonnet 5.5 baseline. The spec's recurring misses are code-reading gaps, so the recon reader is the wrong place to save. Recon stays on Sonnet 5.5. |

- **Delta specs merged into living per-capability specs** (from
  Fission-AI/openspec): per-ticket specs become deltas
  (ADDED/MODIFIED/REMOVED/RENAMED requirements) against a living
  `docs/specs/<capability>/spec.md`, and `/release` owns merging the delta —
  fixes specs going stale after shipping, since nothing currently owns
  updating them. The `### Requirement:`/`#### Scenario:` anchors adopted in
  0040 are the prerequisite that makes the merge mechanical. Scope: ~3
  harness edits (`spec-driven-development`, `templates/spec.md`, `release.md`)
  plus an ADR; artifacts live per project; no new skill — fold the sync into
  `/release`'s Documentation attestation. Open decisions before adopting:
  (a) capability taxonomy — who names/bounds capabilities (proposed default:
  `/spec` proposes the capability name, approved with the spec);
  (b) bootstrap — lazy founding, where the first delta in an area *is* the
  initial living spec (proposed default), vs backfilling from shipped specs;
  (c) merge timing — proposed default: merge is required for the
  Documentation PASS, so GO cannot be issued with an unmerged delta (before
  GO writes truth for a possible NO-GO; after GO risks the forgetting this
  cures);
  (d) concurrent tickets touching one requirement — merge in dependency
  order, re-read the living spec from disk, mirroring sequential
  integration. A delta whose implementation was withheld is never merged.
  Cost honestly: a standing per-ship obligation and a new failure mode (a
  stale merge makes the living spec lie, worse than no spec); pays off with
  repeated tickets in the same area, overhead for one-offs. See
  `docs/adr/0040-openspec-conventions-adopted.md`.
