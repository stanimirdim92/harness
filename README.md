# harness (Claude Code / Codex)

This repository holds the Claude Code and Codex harness: the syncable config
from `~/.claude` and `~/.codex`, the runners, the checks, the tests, the
evals and the decision records. It moved here from `setup_scripts` on
2026-10-25 with its history; the `dotfiles/` level it lived under is gone.
On a machine, `tools/setup/link_dotfiles.sh` symlinks these into place (backing up any
existing real file as `<name>.bak` the first time). Re-run it any time,
including right after `git clone` on a new machine:

    ./tools/setup/link_dotfiles.sh

It prints what each destination will become — `new`, `relink`, `backup`, or
`ok` — and asks before touching anything. Six of the destinations are whole
directories (`agents`, `skills`, `hooks`, `commands`, `references`, `docs`); a
real one is moved aside to `<name>.bak` intact rather than merged, so the plan
marks those `BACKUP` with their entry count. `--dry-run` prints the plan and
stops; `--yes` skips the prompt and is required when stdin is not a terminal.
A re-run with nothing to do says so and does not prompt.

For independent Codex CLI sessions, run `codex-worktree LD-123` from anywhere
inside a project. It creates `<main-checkout>/.codex/worktrees/LD-123` on
`codex/LD-123`, or reopens that ticket's checkout without resetting it. Open
another terminal and run `codex-worktree LD-124` for concurrent work. Each gets
its own files, branch, and Codex session; a per-ticket lock prevents duplicate
launcher sessions in the same checkout. These are persistent CLI worktrees,
separate from the desktop app's managed worktrees.

New ticket branches start from the invoking checkout's committed `HEAD`; update
your base first. Existing ticket branches retain their own history. Uncommitted
source changes stay in their original checkout. The launcher copies only files
that are both ignored and selected by `.worktreeinclude`, keeps existing target
files, and skips source symlinks. It then runs the shared infrastructure guard
and the project's executable `bin/worktree-setup.sh`, when present, before
starting `codex -C <ticket-checkout>`. Leadbuster's setup reconciles its own
dependency copies; its test runner owns database/Redis isolation. Worktrees do
not isolate development servers, fixed ports, or other shared services.

Use `codex-worktree --dry-run LD-123` to inspect without changes, or
`codex-worktree --no-setup LD-123` for specification/planning without dependency
setup. Pass Codex arguments after `--`, e.g. `codex-worktree LD-123 -- -m gpt-6.2-sol`.
Setup failures stop before Codex and retain the checkout for repair/retry.
Worktrees remain after exit; use the project's cleanup procedure and
`git worktree remove` when a ticket is finished. The launcher locally excludes
`/.codex/worktrees/` through `.git/info/exclude`, without editing project files.
See [ADR 0061](docs/adr/0061-codex-cli-ticket-worktree-launcher.md).

Find a previous conversation with `/find-session the Ticker rewrite after grouping`
in Claude or `$find-session the Ticker rewrite after grouping` in Codex.
The [shared skill](claude/skills/find-session/SKILL.md) searches local prompts
and transcripts without building an index. From the harness checkout you can
also run `python3 claude/skills/find-session/scripts/search.py --project leadbuster tickerrepository redesign grouping`.

`tools/run/run-metrics.sh` reports measured run metrics from a Claude Code
transcript — tool-call batching, token totals, main-session vs subagent split,
main-session tool results over a line threshold (whole files read inline), and
failure signals (errored and denied tool results, handoff-gate blocks, turn
caps, repeated commands) — with `--since`/`--until` to scope a single `/build`
and `--row` to print a ready observation-log row. See
`claude/references/agent-run-metrics.md`.

`python3 tools/evals/eval.py recall` scores a shipped ticket's plan
against what changed: the share of changed files its tasks named. Run it from
the project checkout:

```bash
python3 ./tools/evals/eval.py recall --repo ./ \
    --ticket LD-380 --subject-only --show-commits \
    --plan docs/tasks/LD-380-plan.md --plan docs/tasks/LD-380-todo.md \
    --range <commit before the ticket>..<last commit of the ticket>
```

Check the `scored commits` list before trusting the number, then record it in
`docs/observation-log.md` §Plan recall. Options and how to read the
result: `tools/evals/plan-recall/README.md`.

`python3 tools/evals/eval.py` is the one command for every eval: the gate
cases, the add-business pipeline run, the shipped-bug cases, and plan recall.
`tools/evals/README.md` says when to run each one and how to read its report.

`tools/README.md` describes each tool folder. `.github/workflows/ci.yml` runs every deterministic check in `tools/` on each
push to `main` and each pull request — hooks, handoff gate, persona frontmatter and settings pins, artifact
paths, workflow-runner logic, the Codex installer, and the metrics script. The
real-model eval suites are excluded; they spend tokens and stay manual runs.
Real-run evidence — failures, cost, turns — goes in `docs/observation-log.md`.

This repo's own build decisions (why an agent is configured one way and
not another, including choices reversed after contact with reality) are
recorded in `docs/adr/*.md` — read that before re-proposing
something already tried and rejected here.

Architecture and source ownership: [ARCHITECTURE.md](ARCHITECTURE.md).

To document another project, open a session in that project and use
`/project-docs` in Claude or `$project-docs` in Codex. The default selects a small
useful set; add `full set` for architecture, design, conventions, commands,
testing, security, and a repository map. Use `refresh ARCHITECTURE.md TESTING.md`
to update selected files, and `onboarding` for an `ONBOARDING.md`. The skill reads the project's source and existing
rules; it does not copy Leadbuster's architecture into other projects.

Synced:
- `codex/bin/codex-worktree` -> `~/.local/bin/codex-worktree` — one independent terminal Codex session per ticket worktree; requires `~/.local/bin` on `PATH`.
- `claude/AGENTS.md` -> `~/.claude/CLAUDE.md` and `~/.claude/AGENTS.md` — one canonical source for global working rules. Claude 2.1.277+ supports project `AGENTS.md`; its documented global entry point remains `~/.claude/CLAUDE.md`, which links directly to this source.
- `claude/settings.json` -> `~/.claude/settings.json` — model, permissions, hooks, active plugins, and context settings. The OS sandbox is **off** (`docs/adr/0085-sandbox-off-credential-read-denials.md`): its bubblewrap network setup failed on the owner's machine (`bwrap: loopback: Failed RTM_NEWADDR`). `permissions.deny` keeps `Read` denials for `~/.ssh`, `~/.aws`, `~/.config/gh`, `~/.git-credentials` and the Docker, npm, Composer, Claude and Codex credential files; they stop a file read, not a shell command such as `cat`. Built-in automatic memory is **enabled** (`autoMemoryEnabled: true`) alongside versioned `docs/MEMORY.md` and the episodic conversation-search plugin, which reverses `docs/adr/0037-fixed-session-context-reduced.md`; see `docs/adr/0043-automatic-memory-and-compaction-window-restored.md` for the reversal and the precedence rule that resolves the three memory surfaces. The auto-compact window is 400k for the main session and every subagent (`docs/adr/0178-compaction-window-400k.md`)
- `claude/statusline.sh` -> `~/.claude/statusline.sh` — status line script wired via `settings.json`'s `statusLine.command`, re-run every 10 s. Row 1: model, effort and modes, session name, repo, branch, worktree (base, ahead/behind, uncommitted files) or worktree count, PR, lines changed. Row 2: context bar and tokens, cost, wall and API time. Row 3: 5-hour and 7-day usage with reset times, prompt cache, version. Git runs with `--no-optional-locks`, so a refresh never holds the index lock
- `claude/agents/` -> `~/.claude/agents/` (whole directory) — custom subagents: `distributed-systems-reviewer` (timeouts/idempotent retries/backoff/circuit breakers/backpressure/checkpointing, for anything crossing a process/network/queue boundary), `executor` (dispatched by `/build` to implement one task end-to-end; never invokes another agent), `repo-recon` (read-only survey dispatched by `/spec` and `/plan` so the recon reads stay in the agent's own context and only a pointer report returns — see `docs/adr/0041-recon-delegated-to-repo-recon-subagent.md`), `spec-reviewer` and `plan-reviewer` (read-only; each challenges a candidate specification or plan in a fresh context before the owner's approval request — see `docs/workflows/spec.md` and `docs/workflows/plan.md`) — first-party — plus vendored `code-reviewer` (five-axis review), `blind-reviewer` (reviews the diff without the spec or plan, so it reports what the change appears to do), `security-auditor` (vulnerability detection, threat modeling, and hardening across input handling, auth, data protection, infra, third-party integrations, and LLM/OWASP-LLM-Top-10 surfaces — see `docs/adr/0025-security-auditor-provenance-corrected.md` for its actual addyosmani origin, which superseded `infra-reviewer`/`security-reviewer`), and `test-engineer` (dispatched by `/test` as the bounded verifier, which runs the change on a local instance — browser, HTTP, worker, shell; also answers direct test-design/coverage-analysis requests) — all three MIT-licensed, see `claude/skills/ADDYOSMANI_AGENT_SKILLS_LICENSE`. `figma-executor` and `figma-test-engineer` are the same two personas plus the Figma tools, dispatched only for a task or claim that links a Figma design (`docs/adr/0118-figma-tools-only-in-figma-copies.md`). The former `ai-engineer`/`prompt-engineer`/`vector-database-engineer` personas (production LLM app/RAG/agent architecture, prompt optimization, vector search/embedding) come from the installed `llm-application-dev@claude-code-workflows` plugin, which is off in `enabledPlugins` until a project turns it on — see `docs/adr/0018-llm-application-dev-switched-to-installed-plugin.md`
- `claude/skills/` -> `~/.claude/skills/` (whole directory) — first-party `dotfiles-sync`, `adr-recording`, `codebase-audit` (user-only `/codebase-audit`: a whole-project audit that runs the app and screenshots every page), `codebase-test` (user-only `/codebase-test`: an audit of whether the test suite catches real regressions, proved with hand-made breaks and mutation), `intake` (the one intake and grilling skill, for Jira, GitHub, Figma, Slack, repository documents and pasted requests: it collects every required source, grills the tech lead and product owner, and saves one confirmed intake that `skills/intake/scripts/check-intake.py` checks before `/spec` starts; its ticket mode drafts or refines a ticket in the shape of `references/templates/ticket.md`; the domain questions adapt Matt Pocock's `grilling` and `domain-modeling` skills at commit `adadb05`, MIT, `skills/intake/LICENSE`; `docs/adr/0158-one-intake-skill-for-every-source.md`), `c4-architecture`, `project-docs`, and `executor-development-discipline`; vendored `spec-driven-development`, `planning-and-task-breakdown`, `test-driven-development`, `code-review-and-quality`, `deprecation-and-migration`, `security-and-hardening`, `api-and-interface-design`, and `browser-testing-with-devtools` (selected by `/build`/`/test` as a materially required task-specific skill for browser-facing work, and by `test-engineer`) under `ADDYOSMANI_AGENT_SKILLS_LICENSE`. `writing-for-agents` (applied before editing any agent instruction) comes from Matt Pocock, MIT, `skills/writing-for-agents/LICENSE`; the user-only `retro` skill adapts his retro method. The user-only `learn` skill (`/learn <topic>`) teaches the core 20% of a topic, then quizzes you. The user-only `update-blueprint` skill (`/update-blueprint`) transfers the current project's architecture, tools and rules into the new-project blueprint in the `setup_scripts` repository. Frontend skills vendored at pinned commits: from vercel-labs/agent-skills under `VERCEL_AGENT_SKILLS_LICENSE`, `vercel-composition-patterns`, `vercel-react-best-practices`, `vercel-react-view-transitions` and `web-design-guidelines` (`docs/adr/0176-vercel-agent-skills-vendored.md`; `/build` loads `vercel-composition-patterns`, `vite` and `vitest` for every frontend task) and `vite` / `vitest` (generated from the official docs by antfu/skills, `ANTFU_SKILLS_LICENSE`). Figma's `figma-design-to-code` is fetched, not committed — its repository has no licence — by `tools/setup/fetch-figma-skill.sh` (which `mcp/setup.sh` runs after adding the Figma server) into a gitignored folder, hash-checked against a pinned commit; see `docs/adr/0072-frontend-skills-vendored-and-figma-fetched.md`. The review skill matches requests to review a diff or PR and is preloaded by the primary reviewer in `/review`. `test-driven-development` is on again and preloaded into every executor beside `executor-development-discipline`, which keeps only what is specific to `/build` (`docs/adr/0083-tdd-skill-back-in-the-executor.md`)
- `claude/commands/` → `~/.claude/commands/`. The six stages are `/spec`, `/plan`, `/build`, `/test`, `/review` and `/release`. `/chain` runs the stages from `/spec` to `/release` in a row; `/spec` and `/plan` approve themselves there when no open question remains, and the run stops at the release verdict or an owner decision. Verification credits matching BUILD evidence and dispatches outstanding checks. Release uses the reviewed candidate and recorded findings. See the [workflow map](docs/harness-map.html) for stage inputs and outputs.
- `claude/references/` -> `~/.claude/references/` (whole directory) — shared checklists (`definition-of-done.md`, `security-checklist.md`) that the SDLC skills point at with a `../../references/` path, `records.md` (the Ideas/Decisions/Memory practice moved out of `CLAUDE.md` so it isn't force-loaded into every subagent), `reviewer-triggers.md` (the single trigger-condition matrix `/review` reads when dispatching specialist reviewers), `repository-precedent.md` (how to use a `repo-recon` report and what to do when there is no precedent — previously restated in `/spec`, `/plan` and `spec-driven-development`; the evidence order itself stayed inline in `spec-driven-development` because it is five lines needed on nearly every run, and `repository-precedent-example.md` holds the worked report separately for the same reason — see `docs/adr/0048-repository-precedent-placement-corrected.md`), `intake-quality-gates.md` (the single source for when an intake is ready — its three states, required sources, scope identity and the check's exits — shared by the `intake` skill and `/spec`), `spec-quality-gates.md` and `plan-quality-gates.md` (the single sources for closure checks, approval state, id ownership, the invariant-mechanism and data-lifecycle gates, and the `REQ-###` trace from `/spec` through `/release` — the plan side also carries spec-revision pinning via `git hash-object` and the rules for bounded spike tasks; several consumers, one copy each, same reason as `reviewer-triggers.md`), `agent-run-metrics.md` (lightweight actual-only signals for tuning executor/workstream/model policy), and `templates/` (`spec.md`, `bugfix-spec.md`, `plan.md`, `task.md`, `intake.md` (the saved intake, format 2, which `check-intake.py` reads), `ticket.md` (the agent-ready ticket shape and its Definition of Ready, used by the `intake` skill's ticket mode) — the canonical document shapes `spec-driven-development`/`planning-and-task-breakdown` point at instead of embedding their own copy, so the two skills can't drift apart on format either; `bugfix-spec.md` leads with reproduction evidence and makes preserved behavior its own requirement — see `docs/adr/0045-spec-approval-state-change-impact-and-requirement-traceability.md`); must stay a sibling of `skills/`, not nested inside it. The References section of `docs/harness-map.html` lists every file
- `claude/hooks/` -> `~/.claude/hooks/` (whole directory) — scripts referenced by `settings.json`'s `hooks` key: `format-edited-file.sh` (PostToolUse on Edit/Write; runs the project's own formatter on the edited file, only when the project declares and installs one — Pint, PHP-CS-Fixer, Biome, Prettier, ruff, black, rustfmt, gofmt — `docs/adr/0107-project-formatter-hook-and-no-style-findings.md`), destructive-bash blocking (`rm -rf`, block-device writes, recursive chmod/chown, and the git equivalents — `reset --hard`, `clean -f`, `branch -D`, `checkout .`/`restore .`), and a force-push-to-main/master warning plus a plain-push confirm in local IDE sessions (`$CLAUDE_CODE_REMOTE` unset). Both hooks expand the `.gitconfig` aliases that reach those commands (`rlc`, `co`, `fu`, and the `push` typo family) before matching, since a grep for the spelled-out command lets every alias through; keep the two lists in sync when that `[alias]` section changes. The worktree startup/dispatch hooks share `worktree-readiness.sh`: projects may expose a fast, nonmutating `bin/worktree-doctor.sh --infrastructure`; stale or missing ticket infrastructure warns on startup and denies writing dispatch, including mid-ticket. Sequential executors inherit the ticket checkout; concurrent dispatch explicitly requests isolation (see `docs/adr/0058-sequential-ticket-checkout-and-infrastructure-readiness.md`). Three further hooks are **agent-scoped** — declared in `executor.md` and `test-engineer.md` frontmatter, not in `settings.json` — so they run only while those writing personas run: `block-agent-push.sh` hard-denies every spelling of `git push` and the `gh` commands that push or publish (local commits and tags stay allowed), `require-commit-trailers.sh` denies a commit whose new message has no `Refs: <TICKET>` trailer (`docs/adr/0081-spec-plan-checks-and-trailer-hook.md`); `settings.json` also runs it with `--trailer-block` in every session, where it denies only a `Refs:` or `Task:` line that `git interpret-trailers --parse` does not return, and `require-handoff-report.sh` (a `SubagentStop` hook) refuses to let the persona finish until its report carries verification outcomes, a commit id, and the working-tree state — see `docs/adr/0055-multi-agent-enforcement-and-parallel-when-safe.md`. `require-pinned-model.sh` (PreToolUse on Agent) denies a per-call `model` that does not raise a persona's pinned tier (`docs/adr/0125-subagent-doc-alignment-pins-fields-cache.md`). `settings.json` also pins `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` (no subagent can spawn another), `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=0` (a named subagent never silently becomes a teammate without worktree isolation), and `CLAUDE_CODE_FORK_SUBAGENT=0` (Claude cannot spawn a conversation fork that inherits the main session's full context and tool pool; `/subtask` still works when you start one yourself)
- `codex/config.toml` -> merged into `~/.codex/config.toml` by `codex/install-config.py` (the linker runs it; `docs/adr/0086-public-repo-and-permission-hardening.md`). The local file is a regular file, not a link: the Codex app writes trusted projects, desktop preferences, plugins and hook trust there, and those stay on the machine. The base sets `sandbox_mode = "workspace-write"` with network on, `approvals_reviewer = "user"`, and the MCP servers with pinned versions. Base keys win on every merge; `install-config.py --check` shows whether a merge is pending, and CI runs `--lint` so no machine state is committed. If your `~/.codex/config.toml` is still a symlink into this repo, run `cp --remove-destination "$(readlink -f ~/.codex/config.toml)" ~/.codex/config.toml` before you pull, so the app's state is kept
- `codex/rules/harness.rules` -> `~/.codex/rules/harness.rules` — curated per-command approval rules, generic across machines and projects. These are convenience, not a security boundary: `sandbox_mode` is what enforces. `~/.codex/rules/default.rules` is deliberately **not** synced: Codex writes every TUI approval there, and while it was a symlink into this repo, one-off approvals and the blanket `sed -n` removed in `docs/adr/0044-config-security-hardening-pass.md` flowed back into git. The linker retires that old link, keeping any approvals written through it as a local file — see `docs/adr/0062-codex-rules-curated-file-separate-from-approvals.md`
- `claude/AGENTS.md` -> `~/.codex/AGENTS.md` — the same shared global working rules, without a second source copy.
- `codex/agents/` -> `~/.codex/agents/` — native Codex roles reusing the shared persona bodies. Executor, test-engineer and repo-recon use gpt-6.2-sol/medium; the reviewers use gpt-6.2-sol/high. Native roles disable nested delegation and attach role policies; recon/review default to a read-only sandbox.
- `codex/hooks/` -> `~/.codex/hooks/` and `codex/hooks.json` -> `~/.codex/hooks.json` — Codex adapters for the shared destructive-command, push, worktree/readiness, isolated-test-runner, startup, and writer-handoff guards. Hooks require Codex trust review before they run; these are accident guards on supported tool paths, not a complete security boundary.
- `codex/references/` -> `~/.codex/references/` — Codex invocation, model routing, independent context, hook activation, and runtime compatibility instructions.
- `codex/skills/*` → `~/.agents/skills/*`. The Codex entry points are `$spec`, `$plan`, `$build`, `$test`, `$review` and `$release`. Adapters read the shared Claude instructions. See [Codex workflow conventions](codex/references/workflow-runtime.md) for invocation and tool mapping.

The main `tools/setup/link_dotfiles.sh` setup calls the Codex installer. To install
or repeat only the Codex skill setup, run `python3 codex/install-skills.py`
from the repository root. The main setup preflights every destination before
mutation, refuses to overwrite an existing `.bak`, and reverts paths changed by
the current run if a later link fails. The Codex installer likewise preflights
conflicts and rolls back adapter links created by a failed run.
`python3 codex/install-skills.py --check` verifies installed link targets
without changing files; it does not test model behavior or connector access.
Use `--dest PATH` for an isolated installation check. Links point at this checkout,
so rerun setup on each machine at its actual checkout location.

After changing native agents or hooks, start a new Codex session and review/trust
the new definitions in CLI `/hooks`, including role-layer hooks when surfaced.
Untrusted hooks are skipped. On a surface without a native-role selector, the
workflow passes the model and persona explicitly, but role-specific hooks and
sandbox defaults do not load; the runtime reference documents that limitation.
Live parent permission overrides can also supersede role sandbox defaults.
`python3 tools/tests/test-codex-harness.py` checks real Git fixtures, installed hook
commands, and role declarations without spending model tokens. See
[ADR 0059](docs/adr/0059-codex-native-roles-and-hook-adapters.md).

Superpowers, Code Simplifier, and Commit Commands remain installed/known for
project-scoped opt-in but are not globally enabled. Qdrant and LLM Application
Dev are installed and off in `enabledPlugins` of `claude/settings.json`; see
`docs/adr/0039-runtime-catalog-narrowed-by-observed-use.md`.

Since these are symlinks, editing the file in the repo or letting the app
edit it live (e.g. `/model`, `codex mcp add`) are the same thing — just
`git status` in this repo afterwards to see what changed, and commit when
you want to snapshot it. Adding a new agent/skill/hook file needs no script
change (whole directories are linked) — see
`claude/skills/dotfiles-sync/SKILL.md` for the full checklist.

MCP servers: **not symlinked** — see `claude/mcp/setup.sh`. Run it
by hand once per machine (`./claude/mcp/setup.sh`, no secrets needed);
`claude mcp add` writes into `~/.claude.json`, which mixes server config with
per-project trust state and can carry OAuth tokens/API keys, so it belongs
in the "not synced" list below, not linked like the rest. The script writes
auth headers as literal `${VAR}` placeholders
that Claude Code expands at load time, so the stored config holds variable
names rather than tokens — export those variables in the shell that starts
Claude Code. Re-running the script skips any server that already exists
instead of aborting on the first duplicate name.

The script also checks that the `gh` CLI is installed and logged in; GitHub
work uses `gh`, not an MCP server.

The script also adds Chrome DevTools MCP (`chrome-devtools-mcp@latest`,
`--isolated`, a throwaway Chrome profile per run) for real-browser checks.
Only `test-engineer` holds its tools; executors have none, so `/build` lists
browser-dependent criteria as `Needs real-browser check` and `/review` routes
them to `/test` (`docs/adr/0070-browser-checks-route-to-test-engineer.md`). It
needs Node 20+ and a local Chrome. The Codex config uses `@latest` too, so
both pick up each new release on start.

The filesystem MCP server is deliberately **not** configured. At user scope
rooted on `$HOME` it reached around `settings.json`'s `Read` deny paths
(`~/.ssh`, `~/.aws`, `~/.config/gh`, `~/.git-credentials`) — that deny list
constrains Claude Code's own file tools, not an MCP server — while the built-in
`Read`/`Write`/`Glob`/`Grep` tools already cover the workspace. Run
`claude mcp remove filesystem` on a machine that still has it.

Deliberately **not** synced:
- `~/.claude.json` — MCP server config (user/local scope) plus per-project trust
  state and possible OAuth tokens/API keys. Use `claude/mcp/setup.sh`
  to reproduce the MCP servers on a new machine instead.
- `~/.claude/.credentials.json` — OAuth tokens, machine-specific secrets.
- `~/.claude/plugins/installed_plugins.json`, `known_marketplaces.json` — regenerated
  automatically from `settings.json`'s `enabledPlugins` / `extraKnownMarketplaces`.
- `claude/skills/synced/`, `claude/skills/session-start-hook/`
  (gitignored) — Claude Code's own bundled/example skills (docx, pdf, pptx, xlsx,
  skill-creator, morning, session-start-hook), auto-materialized inside the
  symlinked `skills/` directory whenever one gets listed as available in a
  session. Same "regenerated automatically" category as the plugin files above,
  just written into a path this repo otherwise curates deliberately.
- `~/.claude/{projects,sessions,cache,downloads,shell-snapshots,file-history,
  session-env,backups,ide,daemon,jobs,paste-cache}`, `~/.claude/history.jsonl`,
  `~/.claude/policy-limits.json`, `~/.claude/.last-*` — runtime state/logs, not config.
- `~/.codex/{sessions,shell_snapshots,tmp,.tmp,mcp-oauth-locks}`, the `*.sqlite*`
  state/memory/log/goals databases, `installation_id` — runtime state, machine-specific.
- `~/.codex/skills/.system/*` — vendor-shipped system skills bundled with Codex itself,
  not user config.
- `~/.ai/mcp/mcp.json` — currently empty (0 bytes), nothing to sync yet.
- `~/.config/superpowers/` — the `episodic-memory` plugin's archived conversation
  transcripts and local SQLite/vector index. Rebuilds itself from `~/.claude/projects`
  and `~/.codex/sessions` on each machine; nothing here is worth carrying over, and
  transcripts can hold anything that was ever pasted into a session.

## Workflow stages

The existing `/spec` command remains the shared workflow for Claude and Codex.
The main session dispatches repository recon and independent specification
review; no agent dispatches another.
Each stage has a maintainer page: [intake](docs/workflows/intake.md),
[spec](docs/workflows/spec.md), [plan](docs/workflows/plan.md),
[build](docs/workflows/build.md), [test](docs/workflows/test.md),
[review](docs/workflows/review.md) and [release](docs/workflows/release.md).
[chain](docs/workflows/chain.md) runs every stage in a row.
