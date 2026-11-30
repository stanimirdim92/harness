# `/spec` — independent specification review trial

**Status:** trial candidate on `experiment/spec-agents`. Fable reviewed and repaired it on 2026-11-30. The Astra review, the live gate cases and the `spec-lead` smoke test are open.
**Base inspected:** `stanimirdim92/harness` main at `df96fdbad5f8adc4f798a4a6c8dd4a5e36c58874`.
**Scope:** spec orchestration, independent semantic review, evidence receipt, native Codex compatibility, checks and documentation. No template relocation or reduction of specification content.

## Why

The existing harness already delegates repository investigation to `repo-recon`, and its specification skill and shared quality gates are substantial. Keep that methodology. A short spec is not the goal: correct, complete and enforceable behavior is. The author should not be the only judge of the spec's semantic correctness.

The historical LD-380 specification shows why. Its duplicate predicate is place ID OR hash, whereas its proposed lock takes place ID if present, otherwise hash. Two matching requests with different available signals could acquire different locks. This is a counterexample to the specification's mechanism proof, not a confirmed current production defect. The current quality gates already require a shared serialization point; a fresh reviewer should challenge whether the proposed mechanism actually provides it.

## Execution graph

```mermaid
flowchart TD
  U[Owner / ticket] --> L[Main session: /spec or spec-lead]
  L --> I[Intake and design evidence]
  I --> R[repo-recon]
  R --> D[Draft or revise specification]
  D --> C[Existing Approval Check and shape check]
  C --> V[Fresh spec-reviewer]
  V -->|FAIL: fix or owner decision| D
  V -->|BLOCKED| B[Report blocker; do not approve]
  V -->|PASS| P[Fingerprint-bound review receipt]
  P --> H[Explicit owner approval of reviewed draft]
  H -->|Receipt stale or absent| V
  H -->|Valid| A[Record approval; shape check; Jira policy; commit]
  A --> N[Fresh normal session: /plan]
```

Both `/spec` in a normal Claude session and `$spec` in a normal Codex session use this sequence. The optional Claude `spec-lead` main-session profile is a focused way to run the same command, not another copy of the workflow. It does not create a nested agent. Existing approval, reapproval, source coverage, Figma, default-decision, capability-map, recon, invariant and lifecycle rules remain mandatory whenever applicable.

## Runtime roles and ownership

| Owner | Responsibility | Authority |
| --- | --- | --- |
| Main session / spec lead | Intake, evidence, questions, draft/revisions, dispatch, findings reconciliation, receipt and approved-docs commit | Command, skill and shared gates; never approves itself |
| `repo-recon` | Read repository and write bounded evidence report | Existing persona and write hook; no design choices |
| `spec-reviewer` | Independently challenge exact draft against sources, evidence and all quality gates | Read-only tools; no edits, execution, dispatch, approval or commit |
| Owner | Resolve material decisions and approve exact reviewed draft | Explicit approval only |
| `/plan` | Consume committed approved spec and pin revision | Existing plan rules remain unchanged |

### Claude launch and isolation

Use the selected project/ticket worktree (not the harness checkout):

```bash
claude --agent spec-lead
```

Then enter `/spec LD-XXX`. The normal `/spec LD-XXX` entry point also works from the ordinary Claude main session and enforces the same independent review gate. For a new ticket worktree, use the project's normal launcher or `claude --worktree LD-XXX --agent spec-lead`, after confirming its behavior locally. Do not set `spec-lead` as the global default agent.

The root profile grants the two named child roles through `Agent(repo-recon, spec-reviewer)`. The installed spawn-depth pin stays `1`, teams and fork mode stay disabled. The existing dispatch hook rejects `spec-lead` as a child even when no model override is supplied. The frontmatter validator recognizes the one main-only exception and checks its exact tool grant. All actual worker personas remain non-orchestrating. This does not claim that every tool grant is a sandbox: main-session permissions and project restrictions still apply.

In the experimental profile, end the session after the approved spec handoff; launch a normal fresh session for `/plan`. `/clear` alone may retain the selected main-agent profile. Do not run `/plan` under the dedicated spec profile.

**Runtime smoke test needed.** The Claude Code documentation covers `--agent` tool restrictions and the `Agent(type, type)` allowlist. It does not cover four things this profile relies on: a bare `mcp__*` in `tools:` (only `mcp__<server>__*` is documented there), `AskUserQuestion` in a main-thread agent, `ToolSearch` in an agent tool list, and what `/clear` does to the profile. Use plain `/spec` for the first trial ticket. Then verify the installed Claude version's `--agent` support, named-child allowlist, deferred MCP tools and skill discovery in the main profile. Check `AskUserQuestion`, Jira read/conditional comment, Figma reads, repo-recon write scope, reviewer tool grants, and approval/commit behavior. If the restricted profile cannot use required connectors, report blocked or use ordinary `/spec` in the same ticket checkout; never skip a gate.

### Codex

Codex's ordinary main session is the lead. The native `spec-reviewer` TOML pins `gpt-6-astra` / high, read-only sandbox and no child agents; its role policy joins the existing readers. Repo-recon retains its existing Terra/xhigh configuration. No new native coordinator role and no nested delegation.

Native role restrictions must actually be active. A generic spawn that cannot enforce the read-only and no-child boundary is not equivalent to this reviewer. If required delegation is unavailable, the gate is blocked. Restart after installation and review/trust the native hook definitions as documented in the runtime conventions.

## Dependency map for maintainers

Paths are linked from this document. Mandatory means mandatory when `/spec` is invoked, not when doing unrelated work. Existing conditional concerns still require evaluation; no ticket-size shortcut is introduced.

| Kind | Source | When it is used |
| --- | --- | --- |
| Entry point | [commands/spec.md](../../claude/commands/spec.md) | Every spec run; canonical sequence and approval handoff |
| Optional session profile | [agents/spec-lead.md](../../claude/agents/spec-lead.md) | Explicit Claude main-session launch only |
| Method | [spec-driven-development/SKILL.md](../../claude/skills/spec-driven-development/SKILL.md) | Every spec run |
| Intake | [intake/SKILL.md](../../claude/skills/intake/SKILL.md) | A Jira ticket, or any target with a saved intake; see [intake.md](intake.md) |
| Intake readiness | [intake-quality-gates.md](../../claude/references/intake-quality-gates.md), [check-intake.py](../../claude/skills/intake/scripts/check-intake.py) | Before recon: exit 0 is the only result that lets `/spec` continue |
| Investigation | [repo-recon.md](../../claude/agents/repo-recon.md) | Before drafting/revision as prescribed by recon policy |
| Evidence policy | [repository-precedent.md](../../claude/references/repository-precedent.md) | Recon dispatch and claimed reuse |
| Risk | [risk-tiers.md](../../claude/references/risk-tiers.md) | Defaults, questions and consequential choices |
| Quality policy | [spec-quality-gates.md](../../claude/references/spec-quality-gates.md) | Source coverage, semantic quality, approval, traceability, invariants, lifecycle |
| Template | [spec.md](../../claude/references/templates/spec.md) | Applicable feature/change spec shape |
| Template | [bugfix-spec.md](../../claude/references/templates/bugfix-spec.md) | Applicable defect spec shape |
| Contract method | [api-and-interface-design/SKILL.md](../../claude/skills/api-and-interface-design/SKILL.md) | Interface/capability design where applicable |
| Independent reviewer | [agents/spec-reviewer.md](../../claude/agents/spec-reviewer.md) | Every approvable new/revised candidate |
| Review gate | [spec-review-gate.md](../../claude/references/spec-review-gate.md) | Independent review, resolution and preapproval receipt |
| Shape check | [check-spec.py](../../claude/skills/spec-driven-development/scripts/check-spec.py) | Before presentation and after recording approval |
| Receipt check | [check-spec-review.py](../../claude/skills/spec-driven-development/scripts/check-spec-review.py) | Before dispatch fingerprint; verify before presentation/approval |
| Commit rules | [ticket-ledger.md](../../claude/references/ticket-ledger.md) | Approved-docs commit |
| Plan handoff | [spec-pin.md](../../claude/references/spec-pin.md) | Approved committed candidate and later planning |
| Runtime policy | [AGENTS.md](../../claude/AGENTS.md) | Global orchestration and pipeline boundaries |
| Hooks | [require-pinned-model.sh](../../claude/hooks/require-pinned-model.sh), [limit-recon-write.sh](../../claude/hooks/limit-recon-write.sh) | Dispatch and recon writes |
| Codex adapter | [spec/SKILL.md](../../codex/skills/spec/SKILL.md) | Shared workflow in Codex |
| Codex role | [spec-reviewer.toml](../../codex/agents/spec-reviewer.toml) | Native read-only reviewer |
| Codex policy | [policy.py](../../codex/hooks/policy.py) | Native role enforcement |

This is a stage-centric human navigation page, not another policy source. Commands, skills, reference files and runtime hooks stay canonical. The list describes principal dependencies; conditional project instructions, design evidence and deeper transitive links are not an exhaustive static graph.

## The review contract

The main session checks existing gates, then dispatches a new reviewer context with the exact candidate and independent source evidence. Do not send the author's reasoning transcript or previous reviewer's judgment. The reviewer can inspect relevant code directly. Required external evidence must be supplied from successful reads, not invented or reduced to an unsupported assertion. A blocked review is not a pass.

The reviewer reports BLOCKER, REQUIRED and ADVISORY findings. BLOCKER and REQUIRED findings block approval. The author resolves findings in the spec or through the owner decision process, then runs the existing checks and a fresh review. After three unsuccessful reviews in a revision, stop and present evidence and a repair recommendation. This is a stop-and-escalate rule, not a gate exemption or a lifetime retry cap.

The review receipt sits beside the actual spec. A canonical ticket `-SPEC.md` has a corresponding `-definition-review.md`; project overrides remain supported. The receipt includes the reviewer result, counts, candidate SHA-256 and checkout HEAD, followed by the actual report and the list of reviewed inputs. It is committed with ticket docs upon approval. Do not confuse it with implementation review SARIF or a release handoff.

The fingerprint binds the preapproval spec bytes to HEAD. Re-read and check the receipt immediately before approval. Any candidate or HEAD change forces a new review. The approval edit and optional Jira comment ID are the only prescribed changes permitted after review; rerun the shape check after the approval edit. The historical preapproval receipt should remain unchanged.

**Limits:** the receipt checker validates the candidate identity and the report shape: one report, a complete PASS, advisory findings only, coverage present, nothing unverified, and a list of reviewed inputs. It does not authenticate a model invocation, prove the reviewer was independent, judge findings, or hash every external source and dirty/untracked input. The command must establish those inputs are unchanged. The trial does not yet add a runtime approval-write hook or a `/plan` receipt requirement. Historical approved specs are accepted under the existing policy; a behavioral revision through `/spec` uses the new gate.

## Changed files and deployment

The branch changes the shared command, the spec skill's handoff step, the orchestration rule, the dispatch hook, the frontmatter validator and its tests, the Codex role, policy and adapter, the map parser, the workflow eval inputs and watch list, three gate cases, the contracts catalogue and the README. It adds the two agents, the review gate, the receipt checker and its tests, and these documentation pages. It changes no source spec, no template, no plan, build, test, review or release rule, and no global spawn-depth setting.

`~/.claude/{agents,commands,hooks,skills,references}` link into the harness checkout. A checkout of this branch is therefore already installed. Restart Claude and Codex sessions after a change.

After a change to a persona, hook, command, skill or reference, regenerate the generated files from the harness root:

```bash
python3 tools/checks/harness-map.py
python3 tools/evals/eval.py gates --write-watched
```

### Deterministic verification

Run every step of `.github/workflows/ci.yml`. `tools/README.md` shows how to list them. The receipt checker's own tests are `python3 tools/tests/test-spec-review.py`.

### Behavioral verification

The existing workflow runner grants Read/Glob only. It tests decisions, not real agent dispatch. The positive approval fixture now supplies a simulated independent PASS receipt, and the negative fixture supplies an explicit approval with no receipt. Prior measured replay files are historical and are not rewritten. Run new measurements, not historical replay, before claiming effectiveness:

```bash
python3 tools/evals/eval.py gates --tag ownerspec --tag spec-review
python3 tools/evals/eval.py gates --tag spec --tag specgate
```

The first line runs the approval cases: a valid receipt, a missing one and a stale one. The second line runs the other `/spec` cases, which now carry the gate text and have no Agent tool.

Also run the full relevant gates suite according to current CLI help. The commit requires an honest `Eval:` trailer from the current gates run, or `Eval: not run - <actual reason>` per existing policy. A deferred eval is not a claim that the new workflow passed. Do not use implementation-review eval results as evidence of specification-review effectiveness.

## Handoff to Fable and Astra

Review the **diff and every added file**, independently, against current main. Do not merely rubber-stamp the new persona. Apply the harness's writing-for-agents methodology to instructions and existing check/eval policies. Fix defects, preserve all original requirements, and record the actual executed verification. Specifically:

1. Verify main-profile runtime semantics from current Claude documentation and a real launch. Confirm the profile cannot be dispatched as a worker and both named children run from the selected ticket checkout. Confirm normal `/spec` and Codex `$spec` behave equivalently.
2. Trace the entire specification path: intake, Figma access failure, decision brief, capability-map approval, fresh and focused recon, default decisions, draft, shape check, independent reviewer, revision loop, explicit approval, metadata readback, Jira opt-in/update, commit, and fresh plan session. No gate may disappear or run out of order.
3. Review the receipt checker adversarially. Test exact draft, changed prose, changed HEAD, missing/duplicate/malformed fields, mismatched raw report, incomplete review and fresh-session approval. Assess whether source evidence fingerprints or a stronger runtime hook are necessary before adopting the gate as permanent. Check that existing approved specs and editorial revisions retain their intended semantics. Do not confuse a receipt with proof of actual model dispatch.
4. Review the source/evidence boundary: original Jira acceptance criteria, child/linked tickets, owner decisions, Figma frames and recon limits must reach the reviewer without access to writer reasoning. Check whether a conditional Figma reader or durable design evidence is needed. A summary alone is not independent source coverage.
5. Audit Codex installation, role configuration, reader grants, fallback behavior, native hook activation, role enumeration, validators and map generation. Do not loosen permissions to make a smoke test pass.
6. Run every deterministic check and the focused workflow evals, then broader relevant suites. Review new and stale eval cases for changed assumptions. Use actual evidence in the commit trailer. Do not invent model invocation evidence.
7. On representative real or isolated historical tickets, compare existing `/spec` with the revised workflow: use LD-596 (bugfix), LD-578 (frontend/security), LD-580 (data ownership, migration, async jobs), LD-387 (complex product/API/UI), LD-380 (concurrent identity mechanism). Preserve requirement coverage and detailed scenarios. Measure late findings prevented, false positives, owner interruptions, model requests, tokens/cache, wall time, and number of review loops. Do not optimize for document length alone.
8. Check the historical LD-380 lock counterexample: same hash with different place-ID availability must not produce distinct uncoordinated writers if the claimed guarantee covers those requests. Do not assume the historical production implementation still matches that spec. Check LD-580 for in-flight measurements after a URL rewrite and stale amended decisions. These are review probes, not predetermined findings or instructions to modify production tickets.
9. Report remaining blockers, unresolved runtime assumptions, changed policy/ADR needs and a go/no-go recommendation for the trial. Record a new ADR through the existing ADR skill once the maintainer accepts the approach. Do not reuse historical ADR numbers.

Fable and Astra should review the same candidate independently before sharing findings. Reconcile conflicts in the maintainer session and rerun checks on the final candidate. The separate [relocation proposal](relocation.md) is not part of this behavioral experiment.

## Review status

Fable reviewed the candidate on 2026-11-30 and repaired the defects it found. Astra reviews the same candidate independently, before it reads Fable's findings.
