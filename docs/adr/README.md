# Architecture Decision Records

One file per decision — why this repo's `.claude` config is built the way
it is, including choices reversed after contact with reality. Format and
the difference from `docs/IDEAS.md` (unjudged) is defined in
`claude/references/records.md`; don't duplicate
that explanation here, just the index.

| # | Decision | Status |
|---|---|---|
| 0001 | Superpowers overlap | Superseded by 0021 and [0039](0039-runtime-catalog-narrowed-by-observed-use.md); deleted, text in git at `dc9979a` |
| [0002](0002-model-split-sonnet-orchestrator-tiered-subagents.md) | Model split: Sonnet orchestrator, tiered subagents | Accepted |
| 0003 | Executor concurrency: sequential only, no parallel writers | Superseded by [0031](0031-parallel-executors-via-worktree-isolation.md) (2 concurrent with worktree isolation); deleted, text in git at `dc9979a` |
| 0004 | Reviewer batch cap: no high-risk exception | Superseded by [0133](0133-reviewers-run-at-once.md); deleted, text in git at `dc9979a` |
| [0005](0005-reviewer-trigger-matrix-single-source.md) | Reviewer trigger matrix: one file, not two copies | Accepted |
| [0006](0006-review-thin-wrapper-over-code-reviewer.md) | `/review`: thin wrapper over `code-reviewer`, not a second rubric | Accepted |
| [0007](0007-agents-doc-trimmed-to-match-built.md) | docs/agents.md: trimmed to match what's actually built | Accepted |
| [0008](0008-matt-pocock-skills-removed.md) | Matt Pocock's skills: removed, committing to the addyosmani SDLC shape | Accepted |
| [0009](0009-infra-security-reviewers-merged-into-security-auditor.md) | Infra + security reviewers merged into `security-auditor` | Accepted |
| [0010](0010-new-vendored-skills-deprecation-migration-security-hardening.md) | New vendored skills: `deprecation-and-migration`, `security-and-hardening` | Accepted |
| [0011](0011-plugin-set-dropped-feature-dev-added-official-plugins.md) | Plugin set: dropped `feature-dev`, added four `@claude-plugins-official` | Partially superseded by [0039](0039-runtime-catalog-narrowed-by-observed-use.md) (`code-simplifier` no longer globally enabled) |
| 0012 | Replaced `llm-integration-reviewer` with the `llm-application-dev` plugin's builder trio | Superseded by [0018](0018-llm-application-dev-switched-to-installed-plugin.md) (vendored → installed plugin); deleted, text in git at `dc9979a` |
| [0013](0013-added-qdrant-skills-skipped-langsmith.md) | Added `qdrant-skills@knowledge-work-plugins`, skipped langsmith | Accepted |
| 0014 | Extracted spec/plan/task templates to `references/templates/` | Superseded by [0015](0015-adopted-docs-adr-split-technical-decisions.md) (its `docs/adr/*.md` rejection); deleted, text in git at `dc9979a` |
| [0015](0015-adopted-docs-adr-split-technical-decisions.md) | Adopted `docs/adr/*.md`, split `TECHNICAL_DECISIONS.md` | Accepted |
| [0016](0016-c4-architecture-rewritten-around-structurizr-mcp.md) | `c4-architecture` rewritten around Structurizr MCP, DSL instead of Markdown | Accepted |
| [0017](0017-c4-architecture-people-vs-external-systems-plus-opt-in-deployment-dynamic.md) | `c4-architecture`: fixed people/external-system terminology, added opt-in Deployment/Dynamic views | Accepted |
| [0018](0018-llm-application-dev-switched-to-installed-plugin.md) | `llm-application-dev` switched from vendored files to an installed plugin | Accepted |
| [0019](0019-adr-recording-compared-against-adr-github-vercel-ecc.md) | `adr-recording` compared against adr.github.io, vercel/ai, and ECC's ADR skills | Accepted |
| [0020](0020-build-test-review-pipeline-split.md) | `/build` → `/test` → `/review`: split implementation from verification and review | Partially superseded by [0035](0035-independent-verify-made-risk-triggered.md) (VERIFY made risk-triggered) |
| 0021 | Reconcile Superpowers overlap with the current SDLC | Superseded by [0029](0029-build-selects-executor-skills.md) and [0039](0039-runtime-catalog-narrowed-by-observed-use.md); deleted, text in git at `dc9979a` |
| [0022](0022-agent-execution-context-evidence-and-measurement.md) | Agent execution: bounded context, evidence, and measurement | Accepted |
| [0023](0023-agents-doc-moved-to-synced-dotfiles-claude-docs.md) | `docs/agents.md` moved to `claude/docs/`, now synced | Accepted |
| [0024](0024-vendored-test-engineer-persona-for-test-verify-gate.md) | Vendored `test-engineer` persona, `/test` now dispatches it instead of investigating inline | Accepted |
| [0025](0025-security-auditor-provenance-corrected.md) | `security-auditor.md`'s provenance corrected: vendored from addyosmani/agent-skills, not written fresh | Accepted |
| [0026](0026-security-auditor-reconciled-with-reference-docs.md) | `security-auditor.md` reconciled with `security-checklist.md`/`ai-security.md`/`supply-chain.md` | Accepted |
| [0027](0027-vendored-shipping-and-launch-skill-no-ship-command.md) | Vendored `shipping-and-launch` skill, deliberately no `/ship` command | Partially superseded by [0028](0028-ship-command-as-synthesis-gate.md) (`/ship` added as a no-dispatch synthesis gate; skill stays deleted) |
| [0028](0028-ship-command-as-synthesis-gate.md) | `/ship` added as a synthesis gate, reversing 0027 | Partially superseded by [0030](0030-ship-accessibility-axis-dropped.md) (accessibility axis dropped) |
| [0029](0029-build-selects-executor-skills.md) | `/build` selects a compact execution skill for each executor | Accepted |
| [0030](0030-ship-accessibility-axis-dropped.md) | `/ship`'s accessibility axis dropped rather than improvised | Accepted |
| [0031](0031-parallel-executors-via-worktree-isolation.md) | Parallel executors enabled via worktree isolation, superseding 0003 | Partially superseded by 0042 (conditional third executor) and [0054](0054-executor-concurrency-condition-gated-not-capped.md) (cap removed; worktree isolation shown not to cover runtime state) |
| [0032](0032-unblock-triage-persona-removed.md) | `unblock-triage` persona removed; blocked-item triage belongs to each gate | Accepted |
| [0033](0033-canonical-disposition-and-scoped-commit-authority.md) | Canonical release disposition, scoped commit authority, gate-state integrity | Clarified by [0038](0038-verify-pass-test-only-candidate-identity.md); local tags allowed and push hook-denied by [0055](0055-multi-agent-enforcement-and-parallel-when-safe.md); reviewers label with the dispositions directly per [0082](0082-reviewers-label-with-dispositions.md) |
| [0034](0034-spec-driven-development-narrowed-to-define.md) | `spec-driven-development` narrowed to the DEFINE stage | Accepted |
| [0035](0035-independent-verify-made-risk-triggered.md) | Independent VERIFY made risk-triggered; `/review` owns the decision | Clarified by [0038](0038-verify-pass-test-only-candidate-identity.md); risk triggers superseded by [0104](0104-test-runs-every-production-change.md); decision point moved to `/test` by [0132](0132-test-before-review.md) |
| [0036](0036-specialist-reviewers-to-sonnet-and-narrowed-triggers.md) | Specialist reviewers to Sonnet/medium with narrowed triggers | Partially superseded by [0056](0056-role-tiered-models-blind-review-recon-width-writer-isolation.md) (tier reversed to Opus/xhigh; narrowed triggers and reference loading stand) |
| [0037](0037-fixed-session-context-reduced.md) | Fixed session context reduced: compact prompts and settings | Partially superseded by [0043](0043-automatic-memory-and-compaction-window-restored.md) (both settings changes reversed; the prompt compression stands) |
| [0038](0038-verify-pass-test-only-candidate-identity.md) | VERIFY PASS test-only commits may advance the BUILD candidate | Accepted |
| [0039](0039-runtime-catalog-narrowed-by-observed-use.md) | Runtime plugins narrowed; standalone engineering skills retained | Partially superseded by [0043](0043-automatic-memory-and-compaction-window-restored.md) (automatic memory no longer disabled); TDD skill re-enabled by [0083](0083-tdd-skill-back-in-the-executor.md); `incremental-implementation` removed by [0139](0139-incremental-implementation-skill-removed.md); Qdrant Skills and LLM Application Dev disabled in `settings.json` on 2026-11-08 (7b9a49c), no ADR |
| [0040](0040-openspec-conventions-adopted.md) | Four conventions adopted from Fission-AI/openspec; nothing vendored | Accepted |
| [0041](0041-recon-delegated-to-repo-recon-subagent.md) | Repository recon delegated to a `repo-recon` subagent | Partially superseded by [0051](0051-repository-recon-made-evidence-triggered.md) (agent isolation retained; dispatch is no longer mandatory); recon gains a limited Write by [0127](0127-repo-recon-writes-its-report-file.md) |
| 0042 | A third concurrent executor as a conditional exception, not a raised cap | Superseded by [0054](0054-executor-concurrency-condition-gated-not-capped.md); deleted, text in git at `dc9979a` |
| [0043](0043-automatic-memory-and-compaction-window-restored.md) | Automatic memory and the 500k compaction window restored, reversing 0037 | Partially superseded by [0124](0124-compaction-window-200k-orchestrator-stays-1m.md) (window back to 200k; automatic memory stands) |
| [0044](0044-config-security-hardening-pass.md) | Config security hardening: enforcement made to match the stated guarantees | Partially superseded by [0049](0049-durable-spec-pin-and-hook-bypasses.md) (alias-awareness was one normalisation gap of several) and [0086](0086-public-repo-and-permission-hardening.md) (project MCP servers off) |
| [0045](0045-spec-approval-state-change-impact-and-requirement-traceability.md) | Spec approval state, change-impact semantics, and requirement traceability | Accepted |
| [0046](0046-plan-technical-approach-spec-pinning-and-plan-gates.md) | Plan gains a technical approach, a spec pin, and its own approval state | Partially superseded by [0049](0049-durable-spec-pin-and-hook-bypasses.md) (the `hash-object` pin was not durable) |
| [0047](0047-skill-trim-by-deduplication.md) | Skills trimmed by de-duplication, not by cutting policy | Partially superseded by [0048](0048-repository-precedent-placement-corrected.md) (its reported per-run saving was a regression; placement corrected) |
| [0048](0048-repository-precedent-placement-corrected.md) | `repository-precedent.md` placement corrected: hot rules inline, cold ones referenced | Partially superseded by [0051](0051-repository-recon-made-evidence-triggered.md) (recon is no longer an every-`/spec` cost) |
| [0049](0049-durable-spec-pin-and-hook-bypasses.md) | Spec pin made durable; hook bypasses closed and put under test | Accepted |
| [0050](0050-compact-spec-and-plan-state-each-fact-once.md) | Compact specs and plans state each fact once | Accepted |
| [0051](0051-repository-recon-made-evidence-triggered.md) | Repository recon made evidence-triggered | Accepted |
| [0052](0052-spec-guidance-consolidated-around-human-approval.md) | Spec guidance consolidated around human approval | Accepted |
| [0053](0053-plan-guidance-consolidated-around-behavioral-tasks.md) | Plan guidance consolidated around behavioral tasks | Accepted |
| [0054](0054-executor-concurrency-condition-gated-not-capped.md) | Executor concurrency gated by conditions, not a fixed cap | Partially superseded by [0055](0055-multi-agent-enforcement-and-parallel-when-safe.md) (sequential default replaced by parallel-when-safe; conditions unchanged); default back to sequential by [0136](0136-sequential-workstreams-by-default.md) |
| [0055](0055-multi-agent-enforcement-and-parallel-when-safe.md) | Multi-agent rules enforced by the harness; parallel-when-safe replaces sequential-by-default | Accepted; reviewer turn cap raised to 100 by [0080](0080-reviewer-turn-cap-raised-to-100.md); recon read-only narrowed by [0127](0127-repo-recon-writes-its-report-file.md); parallel default reversed by [0136](0136-sequential-workstreams-by-default.md) |
| [0056](0056-role-tiered-models-blind-review-recon-width-writer-isolation.md) | Models tiered by role; blind reviewer; recon width; writer isolation structural | Partially superseded by [0058](0058-sequential-ticket-checkout-and-infrastructure-readiness.md) (executor isolation) and [0059](0059-codex-native-roles-and-hook-adapters.md) (session alias; Codex role tiers added); effort split per role by [0066](0066-opus-5-5-effort-and-early-stop-continuations.md); Haiku tier for Explore added by [0128](0128-explore-runs-on-haiku.md) |
| [0057](0057-worktree-base-guards-at-the-session-level.md) | The cost of `worktree.baseRef: head` is paid at the session level, and guarded there | Partially superseded by [0058](0058-sequential-ticket-checkout-and-infrastructure-readiness.md) (writer failures deny; infrastructure readiness added) |
| [0058](0058-sequential-ticket-checkout-and-infrastructure-readiness.md) | Sequential ticket checkout reuse and project infrastructure readiness | Codex enforcement extended by [0059](0059-codex-native-roles-and-hook-adapters.md); checkout policy retained |
| [0059](0059-codex-native-roles-and-hook-adapters.md) | Shared AGENTS source, native Codex roles, and hook adapters | Partially superseded by [0060](0060-codex-routine-roles-terra-xhigh.md) (routine roles use Terra/xhigh) |
| [0060](0060-codex-routine-roles-terra-xhigh.md) | Codex routine roles use Terra at xhigh | Accepted |
| [0061](0061-codex-cli-ticket-worktree-launcher.md) | Independent Codex CLI sessions in ticket worktrees | Accepted |
| [0062](0062-codex-rules-curated-file-separate-from-approvals.md) | Codex rules: a curated synced file, separate from the approvals file | Accepted |
| [0063](0063-sonnet-5-5-pins-and-fable-advisor.md) | Sonnet 5.5 replaces Sonnet 5; the advisor moves to Fable 5.1 | Partially superseded by [0126](0126-repo-recon-effort-medium.md) (repo-recon effort is medium) and [0177](0177-sonnet-5-6-and-opus-5-6-pins.md) (Sonnet pin is 5.6); revised: Fable 5.2 |
| [0064](0064-caveman-skill-dropped.md) | Caveman skill dropped | Accepted |
| [0065](0065-one-spec-per-ticket-capability-map-as-section.md) | One spec per ticket; the capability map is a section of it | Accepted |
| [0066](0066-opus-5-5-effort-and-early-stop-continuations.md) | Opus 5.5: medium session effort, and bounded continuations for early stops | Partially superseded by [0179](0179-carry-the-request-to-its-end.md) (early-stop text in sessions with a human) and [0181](0181-delegation-limit-and-fewer-progress-updates.md) (phase announcements); revised: top-level `effortLevel` is inert for Opus 5.5 |
| [0067](0067-change-surface-in-plans-and-plan-recall.md) | Change surface in plans, touch points in recon, and a plan-recall eval | Accepted |
| [0068](0068-sandbox-resumable-build-and-failure-signals.md) | OS sandbox, resumable `/build`, and failure signals from transcripts | Sandbox decision superseded by [0085](0085-sandbox-off-credential-read-denials.md) |
| [0069](0069-plain-writing-explain-page-and-generated-map.md) | Plain writing, an `/explain` review page, a generated harness map, and ticket-scoped plan recall | Partially superseded by [0146](0146-remove-explain-command.md) (the `/explain` page is removed) and [0180](0180-plain-english-without-ste.md) (ASD-STE100 and its sentence limits are gone) |
| [0070](0070-browser-checks-route-to-test-engineer.md) | Browser checks route to test-engineer, and the DevTools MCP is installed | Accepted |
| [0071](0071-harness-files-live-under-dotfiles.md) | Harness files live under `` | Accepted |
| [0072](0072-frontend-skills-vendored-and-figma-fetched.md) | Frontend skills: three vendored, Figma's fetched | Partially superseded by [0176](0176-vercel-agent-skills-vendored.md) (Vercel web frontend skills vendored; frontend tasks load composition, Vite and Vitest) |
| [0073](0073-ticket-trailers-on-commits.md) | Ticket trailers on commits | Accepted; enforced for writers and own-key rule amended by [0081](0081-spec-plan-checks-and-trailer-hook.md) |
| [0074](0074-review-findings-exported-as-sarif.md) | Review findings exported as SARIF | Accepted |
| [0075](0075-rfc-2119-keywords-in-requirements.md) | RFC 2119 keywords in requirements | Accepted; EARS rejection reversed by [0076](0076-ears-requirement-statements.md) |
| [0076](0076-ears-requirement-statements.md) | EARS requirement statements | Accepted |
| [0077](0077-writing-rule-checked-in-ci.md) | Writing rule checked in CI | Partially superseded by [0180](0180-plain-english-without-ste.md) (sentence length is no longer checked) |
| [0078](0078-mutation-probes-weakened-test-guard-section-references.md) | Mutation probes, a weakened-test guard, and checked section references | Accepted |
| [0079](0079-eval-integrity-and-paired-comparison.md) | Eval integrity and paired comparison | Partially superseded by [0152](0152-one-eval-runner-trials-and-baselines.md) ("run each side twice" became trials with a k-of-k rule; the rejected significance test stands) |
| [0080](0080-reviewer-turn-cap-raised-to-100.md) | Reviewer turn cap raised to 100 | Accepted |
| [0081](0081-spec-plan-checks-and-trailer-hook.md) | Spec and plan checks, and a commit trailer hook | Accepted |
| [0082](0082-reviewers-label-with-dispositions.md) | Reviewers label findings with the release dispositions | Accepted |
| [0083](0083-tdd-skill-back-in-the-executor.md) | The TDD skill is back in the executor | Accepted |
| [0084](0084-each-stage-starts-in-a-fresh-context.md) | Each pipeline stage starts in a fresh context | Accepted |
| [0085](0085-sandbox-off-credential-read-denials.md) | The OS sandbox is off; credential files keep Read denials | Accepted |
| [0086](0086-public-repo-and-permission-hardening.md) | Public-repo and permission hardening after the 2026-10-09 review | Accepted |
| [0087](0087-guards-fail-closed-without-jq.md) | Command guards fail closed without jq | Accepted; amended 2026-11-13 (`onFailure: "block"` on every guard) |
| [0088](0088-ticket-ledger-check.md) | A ticket ledger check after planning | Accepted |
| [0089](0089-review-converges-in-three-rounds.md) | Review converges in three rounds | Partially superseded by [0169](0169-review-converges-in-four-rounds.md) (the owner stop moves to the fifth round) |
| [0090](0090-pre-existing-findings-do-not-block.md) | Pre-existing findings do not block | Accepted |
| [0091](0091-review-md-guides-every-reviewer.md) | A project REVIEW.md guides every reviewer | Amended by [0094](0094-review-md-from-the-base-branch.md) (read from the base branch); nit cap removed by [0130](0130-no-advisory-cap.md) |
| [0092](0092-every-blocker-gets-an-independent-check.md) | Every BLOCKER gets an independent check | Amended by [0141](0141-review-adopts-failure-scenarios-and-gap-sweep.md) (REQUIRED findings checked at Standard and Deep) |
| [0093](0093-review-eval-and-noise-count.md) | A review eval from shipped bugs, and a count of review noise | Accepted; the SARIF file moved to docs/reviews by [0120](0120-review-sarif-committed-under-docs.md); CAUGHT needs the defect named, by [0143](0143-review-eval-judges-the-defect-not-the-location.md) |
| [0094](0094-review-md-from-the-base-branch.md) | REVIEW.md is read from the base branch | Accepted |
| [0095](0095-ship-checks-the-current-base.md) | /ship checks the candidate on the current base | Accepted |
| [0096](0096-paths-that-always-need-a-person.md) | Paths that always need a person | Amended by [0102](0102-security-review-on-every-round.md) (security runs always) |
| [0097](0097-bug-fixes-carry-a-root-cause-trace.md) | Bug fixes carry a root-cause trace | Accepted |
| [0098](0098-reviews-catch-stale-instructions.md) | Reviews catch instruction lines a change makes untrue | Accepted |
| [0099](0099-review-reports-start-with-a-count.md) | Review reports start with a count | Accepted |
| [0100](0100-shipped-bugs-become-eval-cases.md) | Bugs found after merge are logged by layer and become eval cases | Accepted; amended by [0110](0110-shipped-bugs-become-bug-tickets.md) |
| [0101](0101-ship-asks-about-a-feature-flag.md) | /ship asks how new behavior is turned off | Accepted |
| [0102](0102-security-review-on-every-round.md) | Security review runs on every round | Accepted |
| [0103](0103-reviewers-answer-every-review-md-rule.md) | Reviewers answer every REVIEW.md rule | Accepted |
| [0104](0104-test-runs-every-production-change.md) | `/test` runs every production change, and runs it for real | Amended by [0132](0132-test-before-review.md) (`/test` decides the exemption) |
| [0105](0105-repeated-findings-fixed-at-the-source.md) | Repeated findings are fixed at the source | Amended by [0135](0135-shared-tests-catch-repeated-classes.md) (shared tests second in the order) |
| [0106](0106-risk-tiers-and-review-depth.md) | Risk tiers set review depth | Accepted; `/test` column amended by [0154](0154-review-scope-optional-fix-test-full-suite-by-impact.md) (the full suite runs when `suite-scope.py` says so) |
| [0107](0107-project-formatter-hook-and-no-style-findings.md) | The project's formatter formats; reviewers drop style | Accepted |
| [0108](0108-overnight-review-fixes.md) | Review findings are fixed overnight | Accepted; the overnight runner removed by [0119](0119-headless-runners-removed.md) |
| 0109 | Unattended pipeline with batched decisions | Superseded by [0119](0119-headless-runners-removed.md); deleted, text in git at `dc9979a` |
| [0110](0110-shipped-bugs-become-bug-tickets.md) | A shipped bug becomes a bug ticket the pipeline fixes | Accepted |
| [0111](0111-reviewer-changes-are-rescored.md) | Reviewer changes are rescored | Accepted |
| [0112](0112-person-time-per-ticket.md) | Person-time and shipped bugs are counted per ticket | Accepted |
| [0113](0113-active-time-and-cost-per-ticket.md) | Active time and cost are counted per ticket | Accepted |
| 0114 | The pipeline runner supplies gate handoffs | Superseded by [0119](0119-headless-runners-removed.md); deleted, text in git at `dc9979a` |
| 0115 | One ticket runs end to end; only High-risk questions wait | Superseded by [0119](0119-headless-runners-removed.md); deleted, text in git at `dc9979a` |
| [0116](0116-lessons-from-ld-507.md) | Lessons from LD-507: same quality, less owner time and fewer tokens | Accepted (evals pending) |
| [0117](0117-evals-carry-tags-and-a-holdout-split.md) | Evals carry tags and a holdout split | Accepted |
| [0118](0118-figma-tools-only-in-figma-copies.md) | Figma tools only in figma- copies of executor and test-engineer | Amended 2026-11-07 (d97010b): the copies grant a fixed read-only set of ten Figma tools (`FIGMA_TOOLS` in `validate-frontmatter.py`), not `mcp__figma__*`. Amended 2026-12-08: the set is granted under both the claude.ai connector and `figma` plugin names |
| [0119](0119-headless-runners-removed.md) | Headless runners removed | Partially superseded by [0170](0170-chain-runs-build-test-review.md) (`/chain` starts `/build`, `/test`, `/review` and `/release`) |
| [0120](0120-review-sarif-committed-under-docs.md) | Review SARIF committed under docs/reviews | Partially superseded by [0145](0145-one-review-sarif-per-ticket.md) (one file per ticket, not per round) |
| [0121](0121-git-workflow-skill-removed.md) | The git-workflow-and-versioning skill is removed | Accepted |
| [0122](0122-agents-md-worktree-rules-moved-to-reference.md) | Worktree rules moved from AGENTS.md to a reference | Accepted |
| [0123](0123-filter-passing-test-output.md) | Filter the output of passing test runs | Accepted |
| [0124](0124-compaction-window-200k-orchestrator-stays-1m.md) | Compaction window back to 200k; the orchestrator stays on opus[1m] | Partially superseded by 0129 (window raised to 400k; opus[1m] stands) |
| [0125](0125-subagent-doc-alignment-pins-fields-cache.md) | Subagent model pins enforced, frontmatter fields checked, executor cache 1h | Revised: 1h cache for every subagent; partially superseded by 0174 (Sonnet-pinned personas take no per-call model) |
| [0126](0126-repo-recon-effort-medium.md) | repo-recon runs at effort medium | Revised: recon back on `high` |
| [0127](0127-repo-recon-writes-its-report-file.md) | repo-recon writes its report to a file | Accepted |
| [0128](0128-explore-runs-on-haiku.md) | Explore runs on Haiku | Retired; custom override removed |
| 0129 | Compaction window raised to 400k | Superseded by 0160; deleted, text in git at `dc9979a` |
| [0130](0130-no-advisory-cap.md) | No cap on ADVISORY findings | Partially superseded by [0154](0154-review-scope-optional-fix-test-full-suite-by-impact.md) (under the default `Scope: diff`, ADVISORY findings are one line each) |
| [0131](0131-executor-searches-before-adding.md) | The executor searches before it adds, and checks its own diff | Accepted |
| [0132](0132-test-before-review.md) | `/test` runs after every `/build`, before `/review` | Accepted |
| [0133](0133-reviewers-run-at-once.md) | Reviewers run at once | Accepted |
| [0134](0134-failure-modes-in-the-plan.md) | The plan lists failure modes for distributed changes | Accepted |
| [0135](0135-shared-tests-catch-repeated-classes.md) | Shared tests catch repeated finding classes before review | Accepted |
| [0136](0136-sequential-workstreams-by-default.md) | Workstreams run sequentially by default | Accepted |
| [0137](0137-scripted-mutation-probes.md) | Mutation probes are scripted, one mutant per run | Accepted |
| [0138](0138-references-split-by-reader.md) | References split by reader | Accepted |
| [0139](0139-incremental-implementation-skill-removed.md) | The incremental-implementation skill is removed | Accepted |
| [0140](0140-spec-always-invokes-jira-ticket.md) | `/spec` always takes its Jira intake from the jira-ticket skill | Partially superseded by [0158](0158-one-intake-skill-for-every-source.md) (the skill is now `intake`; the rule stands) |
| [0141](0141-review-adopts-failure-scenarios-and-gap-sweep.md) | Review adopts failure scenarios, a wider check and a gap sweep | Accepted |
| 0142 | Claude Code's built-in `/code-review` runs in `/review` as a trial reviewer | Superseded by 0157; deleted, text in git at `dc9979a` |
| [0143](0143-review-eval-judges-the-defect-not-the-location.md) | review-eval judges the defect, not only the location | Accepted |
| [0144](0144-fix-rounds-skip-test-until-review-converges.md) | Fix rounds skip /test until review converges | Partially superseded by [0147](0147-fix-rounds-run-test-on-the-fix-diff.md) (fix rounds run `/test` on the fix diff; the closing round and the executor's same-failure sweep stand) |
| [0145](0145-one-review-sarif-per-ticket.md) | One review SARIF per ticket | Accepted |
| [0146](0146-remove-explain-command.md) | Remove the /explain command | Accepted |
| [0147](0147-fix-rounds-run-test-on-the-fix-diff.md) | Fix rounds run /test on the fix diff | Partially superseded by [0153](0153-converged-fix-round-goes-to-release.md) (no full-depth `/test` and no closing round after a converged fix round) and by [0154](0154-review-scope-optional-fix-test-full-suite-by-impact.md) (the fix-diff `/test` runs only when the owner asks) |
| 0148 | Owner messages do not override pipeline gates | Superseded by [0171](0171-owner-gate-override-and-chain-auto-approval.md); deleted, text in git at `dc9979a` |
| [0149](0149-laravel-kit-mirrors-leadbuster-verbatim.md) | The Laravel kit mirrors Leadbuster verbatim | Partially superseded by [0150](0150-harness-private-laravel-kit-complete.md) (repository visibility, SECURITY.md and ARCHITECTURE.md) |
| [0150](0150-harness-private-laravel-kit-complete.md) | The harness is private; the Laravel kit mirrors the security and architecture docs | Accepted |
| [0151](0151-ship-renamed-release.md) | `/ship` is renamed `/release`, so the built-in `/ship` no longer hides it | Accepted |
| [0152](0152-one-eval-runner-trials-and-baselines.md) | One eval runner, with trials, baselines and a verdict | Accepted |
| [0153](0153-converged-fix-round-goes-to-release.md) | A converged fix round goes straight to /release | Accepted |
| [0154](0154-review-scope-optional-fix-test-full-suite-by-impact.md) | Review stays on the diff; the fix-round /test is optional; the full suite runs by impact | Accepted |
| [0155](0155-one-docs-commit-per-stage.md) | One docs commit per stage | Accepted |
| [0156](0156-ticket-wide-review-and-behavioral-evidence.md) | Ticket-wide review and behavioral verification | Accepted |
| [0157](0157-remove-built-in-reviewer.md) | Remove the built-in code review trial | Accepted |
| [0158](0158-one-intake-skill-for-every-source.md) | One intake skill for every source, with a checked handoff | Accepted |
| [0159](0159-project-secrets-denied-env-testing-readable.md) | Project secret files are denied; `.env.testing` stays readable | Accepted |
| 0160 | Compaction window raised to 500k, reversing 0129 | Superseded by [0178](0178-compaction-window-400k.md); deleted, text in git at `77ac561` |
| [0161](0161-spec-gate-uses-iso-25010-characteristics.md) | The spec gate checks the ISO/IEC 25010:2023 quality characteristics | Accepted |
| [0162](0162-generated-standards-registry.md) | The standards registry is generated, and each level comes from the files | Accepted |
| [0163](0163-spec-gate-two-reviews-owner-closes.md) | The spec gate runs two reviews, and the owner closes the second | Partially superseded by [0164](0164-plan-gate-two-reviews-owner-closes.md) (the plan gate takes the same rule) |
| [0164](0164-plan-gate-two-reviews-owner-closes.md) | The plan gate runs two reviews, and the owner closes the second | Accepted |
| [0165](0165-spec-review-runs-before-the-owner-answers.md) | The first spec review runs before the owner answers the open questions | Accepted |
| [0166](0166-review-checks-for-a-base-conflict.md) | `/review` checks for a conflict with the current base | Accepted |
| [0167](0167-post-deploy-work-goes-to-a-follow-up-ticket.md) | Work proven only after the deploy goes to a follow-up ticket | Accepted |
| [0168](0168-spec-asks-about-a-switch-on-its-own.md) | `/spec` asks about an unrequested switch as its own question | Accepted |
| [0169](0169-review-converges-in-four-rounds.md) | Review converges in four rounds | Accepted |
| [0170](0170-chain-runs-build-test-review.md) | `/chain` runs build, test, review and release after plan approval | Accepted |
| [0171](0171-owner-gate-override-and-chain-auto-approval.md) | The owner can skip a gate; `/chain` auto-approves a spec or plan with no open questions | Accepted; amended 2026-12-04 (auto-approval in every `/spec` and `/plan` run) |
| [0172](0172-cross-model-reviewer-and-cheaper-codex-models.md) | A cross-model reviewer in `/review`, and cheaper Codex models | Accepted |
| [0173](0173-review-catches-stale-spec-pointers.md) | Reviews catch spec `path:line` pointers a change moves | Accepted |
| [0174](0174-sonnet-personas-run-on-their-pin.md) | Sonnet-pinned personas always run on their pin | Accepted |
| [0175](0175-executor-effort-stays-high.md) | Executor effort stays high, measured against medium | Accepted; clarified by [0177](0177-sonnet-5-6-and-opus-5-6-pins.md) (the setting key is now `claude-sonnet-5-6`; effort not re-measured on 5.6) |
| [0176](0176-vercel-agent-skills-vendored.md) | Vercel agent skills: web skills vendored; frontend tasks load composition, Vite and Vitest | Accepted |
| [0177](0177-sonnet-5-6-and-opus-5-6-pins.md) | Sonnet 5.6 and Opus 5.6 replace the 5.5 pins | Accepted |
| [0178](0178-compaction-window-400k.md) | Compaction window lowered to 400k, reversing 0160 | Accepted |
| [0179](0179-carry-the-request-to-its-end.md) | Sessions carry a request to its end | Accepted |
| [0180](0180-plain-english-without-ste.md) | Prose for people is plain English, without ASD-STE100 | Accepted |
| [0181](0181-delegation-limit-and-fewer-progress-updates.md) | Sessions work directly on small jobs and give fewer progress updates | Accepted |

Adding a new decision: create the next-numbered `NNNN-kebab-title.md`
(4-digit, zero-padded — MADR-style, matches the files already here) and
add one row here. If it fully replaces an earlier entry, state the reversal
in the new entry, delete the old file, unlink its row and mark it
"Superseded by NNNN; deleted, text in git at <sha>". If it replaces only
part, leave the old file as-is and mark it "Partially superseded by NNNN
(what changed)".
