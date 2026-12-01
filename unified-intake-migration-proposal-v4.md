# Unified multi-source intake, grilling and domain discovery — migration proposal (v4)

**Status:** Owner-selected architecture: one unified multi-source intake/grilling skill. Detailed contract and migration remain proposed for independent review; not approved for implementation.  
**Baseline:** `stanimirdim92/harness`, branch `experiment/spec-agents` at `876fa6ed76afd45d0efb72319610fa60504d3ece` (inspected 2026-11-30). Main remains at `df96fdbad5f8adc4f798a4a6c8dd4a5e36c58874`.  
**Reviewers:** Claude Code Fable and Codex Astra, in separate contexts.  
**Compatibility:** The spec-agent experiment is now pushed and its spec command, spec-lead, repo-recon, review gate and spec-reviewer were inspected on the branch above. Review this proposal on a child branch of that revision (or the current reviewed successor), not on stale main. V4 supersedes v3 and all earlier intake proposals. The user requested the unified intake design and incorporation of Matt Pocock’s grilling/domain-modeling techniques; implementation and rollout remain subject to independent review.

**Update, 2026-12-01:** implemented and merged (ADR 0158; see `docs/workflows/intake-handoff.md`). The `spec-lead` profile named below was removed in commit `66d0494`.

## 1. Objective and non-goals

Consolidate Jira intake and ticket grilling into one provider-neutral skill, `intake`. Add active domain discovery to the same skill rather than creating more entry points. Preserve source fidelity, eliminate contradictory readiness rules, and support mixed-source requirements. Isolate expensive source retrieval where the runtime supports it safely. Preserve all applicable specification quality gates, human decisions, stable requirements, recon, and downstream traceability.

This proposal does not shorten specifications by risk tier, relax approvals, change approved ticket behavior, publish to Jira, or authorize implementation. It does not carry out the file relocation initiative in `docs/workflows/relocation.md` (if present locally). Treat relocation as a separate reviewable change.

## 2. Current execution and dependencies

```text
/jira-ticket (skill in main session)
  -> resolve Jira issue and fetch hierarchy, links, comments, references
  -> ticket-grilling (skill)
       -> references/templates/ticket.md
       -> bounded repository reads, human questions and confirmation
  -> save <TICKET>-intake.md
  -> /clear, /spec <TICKET>

/spec with absent/stale intake
  -> invokes jira-ticket
  -> resumes only after intake prerequisites
  -> repo-recon
  -> specification and existing approval gates
  -> independent spec-reviewer on exact draft
  -> review receipt, explicit approval, commit
```

| Canonical file | Current responsibility |
| --- | --- |
| `claude/skills/jira-ticket/SKILL.md` | Jira retrieval, coverage, grilling orchestration, intake output, handoff |
| `claude/skills/ticket-grilling/SKILL.md` | Ticket refinement, technical pointers, owner confirmation, authorized Jira writing |
| `claude/references/templates/ticket.md` | Ticket authoring format and Definition of Ready |
| `claude/commands/spec.md` | Intake prerequisite and partial design/blocker routing |
| `claude/references/repository-precedent.md` | Repository recon before spec and plan |
| `claude/references/spec-quality-gates.md` | Specification source coverage, approval, lifecycle and invariants |
| `claude/agents/spec-lead.md` | Optional main-session specification coordinator with recon/reviewer dispatch |
| `claude/agents/spec-reviewer.md` | Independent read-only semantic review of specification |
| `claude/references/spec-review-gate.md` | Candidate, evidence freshness, independent review and receipt policy |
| `claude/skills/adr-recording/SKILL.md` | Existing durable architectural decision convention |
| `claude/references/documentation-practices.md` | Project documentation ownership and maintenance |
| `codex/skills/jira-ticket/SKILL.md` | Codex adapter for Jira intake |
| `codex/skills/ticket-grilling/SKILL.md` | Codex adapter for refinement |
| `docs/adr/0084-each-stage-starts-in-a-fresh-context.md` | Context isolation and durable handoff |
| `docs/adr/0140-spec-always-invokes-jira-ticket.md` | Jira-backed spec intake prerequisite |

No existing `claude/commands/jira-ticket.md` was found. `/jira-ticket` is currently exposed through its skill. No dedicated Jira collection persona or deterministic intake validator was found in the inspected tree.

## 3. Owner-selected architecture — one intake/grilling skill

Use `claude/skills/intake/SKILL.md` as the sole canonical intake and grilling methodology. Its Claude invocation is `/intake`; the Codex `$intake` adapter points to that same methodology. Retire both `jira-ticket` and `ticket-grilling` skill definitions and their installed Codex adapters at cutover. Do not introduce a `jira-source`, `grilling`, `grill-me`, `grill-with-docs`, `domain-modeling`, `intake-lead`, or other competing intake skill. Adopt useful methods within `intake`, not the upstream wrappers. Existing generic capabilities such as `adr-recording` and `project-docs` remain separate because they own different work. Keep the existing spec skill and agents separate.

This is a consolidation of responsibilities, not a reduction in gates. Source collection and grilling are phases inside one skill, with separate completion criteria. The main session owns human interaction, scope decisions, confirmation, validation and saving the canonical intake. `/spec` consumes it and performs its own required recon and approval checks. No extra slash command with the same name as the skill.

```text
/intake <ticket | issue | document | request | existing intake>
  -> resolve intent, target and source inventory
  -> collect and reconcile required sources
  -> identify domain vocabulary, relationships, invariants and edge cases
  -> grill the owner in dependency-aware rounds, with bounded fact discovery
  -> validate and confirm scope
  -> save one canonical intake and stop
  -> /clear, /spec <target>
```

### 3.1 Supported source types

A single run can use any combination of these sources; no provider is required for every intake.

| Source | Evidence to record | Retrieval and completeness |
| --- | --- | --- |
| Jira | Site/project, issue key, comments, AC/sections, attachments, links, available revisions | Existing complete hierarchy, relation and pagination rules remain mandatory |
| GitHub or other issue tracker | Repository/project, issue or PR identifier, comment/review IDs, links and available revisions | Read required issue content, relevant discussions and linked requirements; enumerate scope and pages |
| Figma/design | File key, pinned node ID and version where available, relevant text/visual states | Read requirement-bearing content; missing required design blocks unless properly substituted |
| Slack/other discussion | Channel/thread/message identity, date and context | Retrieve required messages and continuation pages; classify contextual versus authoritative material |
| Repository docs, ADRs, ledgers, SARIF | Path, branch/revision, section or finding ID | Read at the relevant revision; label observations versus requirements |
| Uploaded documents, images, pasted text, conversation | File/title, page/section, supplied version or owner statement | Distinguish complete supplied snapshot from excerpt; never invent remote metadata |

Provider-specific discovery procedures are branches of this skill, using the existing connectors/CLI and read tools. If detailed provider procedures genuinely need separation, use referenced support documents, not separately discoverable skills. Preserve every source's identity and relationship to the target, and track mixed-source conflicts and amendments. Do not fabricate access to an unavailable connector.

### 3.2 Intent and side-effect boundaries

- **Intake (default on explicit invocation):** collect, reconcile, grill, confirm, validate and save the intake for `/spec`.
- **Refine/grill:** work through open decisions on an existing or proposed ticket/feature using the same methodology and sources. Resume the same intake when the user requests development intake. Do not force a full source refresh or repeat settled questions without reason.
- **Author or rewrite:** if the user requests only a draft, produce the ticket template with unresolved questions; stop without claiming intake readiness. Use the same skill's authoring branch and retain the current Definition of Ready for a confirmed authoring result.
- **Read/search/status/triage only:** ordinary read-only tool use, not automatic intake or grilling. No development stage is triggered merely by a ticket key mentioned as context.
- **External write:** only an explicitly requested create/update operation may write to Jira or another supported provider. Preview and follow applicable authorization requirements; never change workflow status, assignment or sprint as a side effect of intake. Scope confirmation and spec approval are not external-write authorization. Preserve the existing separately configured spec decision-comment behavior.

No new general-purpose Jira skill is required. Do not add a blanket new intake prerequisite for every non-Jira `/spec` request: retain the existing mandatory Jira intake rule, validate any intake being consumed irrespective of source, and extend mandatory intake to other source-backed workflows only by explicit owner decision. An explicit `/intake` request always follows this unified contract. Never require a fake Jira key for non-Jira work; reuse the project's target/path resolution, or surface an unresolved identity before persisting a handoff. Verify how current path helpers support non-ticket targets; do not silently invent a second artifact convention.

### 3.3 Target file structure

```text
claude/
  skills/
    intake/
      SKILL.md                      # sole intake/grilling methodology
      scripts/check-intake.py       # deterministic structure/readiness checker
  references/
    intake-quality-gates.md         # shared canonical readiness policy
    templates/intake.md             # durable handoff shape
    templates/ticket.md             # authoring shape
  agents/jira-recon.md              # optional later bounded collector experiment
  commands/spec.md                  # consumer of intake
codex/
  skills/intake/SKILL.md            # thin adapter to shared canonical skill
```

An optional collector is a persona, not another skill, and is not required for the consolidation. Retain `repo-recon` and `spec-reviewer` unchanged except where intake packet integration requires a targeted edit. Do not increase agent nesting depth. Verify actual installed invocation discovery and obsolete symlink cleanup. Prefer a clean cutover: old `/jira-ticket` and `/ticket-grilling` invocations become documented replacements with `/intake`; no legacy skill aliases by default. If a temporary compatibility route is required, review it explicitly and ensure it contains no methodology or independent readiness logic. Remove it once callers migrate.

## 4. Correctness changes

### 4.1 Separate evidence coverage, owner confirmation and stage readiness

A complete source inventory is not the same as a fully resolved product decision. An agreed intake is not an approved spec. Define the following independently:

- **Coverage:** Complete, Incomplete, or Unverified. Count ticket enumeration, full content and pagination independently of reference reads. Every required reference must be read or explicitly resolved by an acceptable alternate authority.
- **Grilling:** Pending or Confirmed. Confirmed means the owner reviewed the agreed scope and the routing of any remaining uncertainties; it does not mean they approved an unwritten specification.
- **Handoff:** Blocked, Pending owner, or Ready for spec. Derive this from the policy; do not allow an agent to set Ready despite contradictory evidence.

| Condition | Required action |
| --- | --- |
| Unknown child/link enumeration or unread issue/comment page | Block intake. Resume missing reads. |
| Required reference unread or inaccessible | Block until read or explicitly substituted/excluded by authorized owner decision, subject to project constraints. |
| Product decision answerable now | Resolve in grilling; pending decision blocks scope confirmation. |
| Repository fact unknown | Route as question for `/spec`; no guess. |
| Material product decision dependent on a repo fact | Record dependency and owner-confirmed routing; `/spec` performs recon, asks owner before drafting/approval as applicable. |
| Owner confirmation missing or materially stale | Save partial intake; ask for confirmation of current scope. |
| Complete evidence and confirmed scope/routing | Ready for spec; never automatic spec approval. |

An inaccessible authoritative design is not automatically an assumption. If the owner selects an accessible authoritative substitute, record the missing reference, alternate source, exact scope and decision provenance. Never mark the original reference read. If a design is required and no acceptable replacement exists, stay blocked. `/spec` can perform supplemental design research for complete intake; it cannot bypass an unresolved mandatory source blocker. Reconcile this with the existing Figma recovery flow and decision-brief cases.

### 4.2 Define coverage precisely

Preserve the current nonrecursive link expansion policy and recursive child hierarchy. Fetch all in-scope ticket descriptions, acceptance criteria, comment pages and relationship metadata. Deduplicate issue keys while retaining all relationship edges. Distinguish requirement-bearing linked issues from historical/background context **after reading**; not before. Preserve conflicts instead of silently choosing a source. Record explicit completeness evidence, including pagination terminal state or actual retrieval failure. Missing evidence is not evidence that no source exists.

For pasted exports, distinguish a complete supplied snapshot from an incomplete excerpt. Mark origin and completeness basis; do not invent Jira timestamps, links or pagination. If an integration fails, record the actual failure and what was recovered through the user. Do not treat a partial paste as complete merely because the owner wants to proceed.

### 4.3 Grilling boundary

The old `ticket-grilling` skill can fetch Jira again on a key and requires repository-confirmed technical pointers; the old intake already fetched sources and spec dispatches repo-recon. In the unified skill, source collection and grilling share the same source inventory and draft. Refetch only missing or changed evidence. Standalone refinement uses the same retrieval phase and policy, without creating an alternate workflow.

Keep bounded technical investigation during grilling when a material owner decision depends on it or when a supplied technical pointer is being confirmed. Route broad implementation discovery, dependencies, tests, migration mechanics and architectural decisions to `/spec` and `/plan` as appropriate. Do not remove the technical-pointer verification gate for pointers claimed as verified. Record unresolved pointers explicitly.

Replace the template's approximate eight-AC readiness rule with coherence: independent capabilities and dependencies identified, unrelated work excluded, no necessary AC dropped. `/spec` already supports a capability map. Distinguish standalone ticket-authoring Definition of Ready from intake handoff readiness; they are related but not identical contracts. Retain failure cases, measurable criteria, preserved behavior and explicit human confirmation.

### 4.4 Grilling and active domain discovery (upstream-informed)

**Reference baseline.** Matt Pocock's [skills repository](https://github.com/mattpocock/skills/tree/adadb05629fd2a12717e1db6b4aa698116b6c3c9) was inspected at `adadb05629fd2a12717e1db6b4aa698116b6c3c9`. Read these pinned sources if implementing the migration:

| Upstream source | What it actually does | Decision for this harness |
| --- | --- | --- |
| [grill-me](https://github.com/mattpocock/skills/blob/adadb05629fd2a12717e1db6b4aa698116b6c3c9/skills/productivity/grill-me/SKILL.md) | User-only wrapper for `grilling` | Do not install; `/intake` is the single entry point |
| [grill-with-docs](https://github.com/mattpocock/skills/blob/adadb05629fd2a12717e1db6b4aa698116b6c3c9/skills/engineering/grill-with-docs/SKILL.md) | User-only wrapper invoking `grilling` and `domain-modeling` | Adopt the useful composition inside intake; no separate wrapper |
| [grilling](https://github.com/mattpocock/skills/blob/adadb05629fd2a12717e1db6b4aa698116b6c3c9/skills/productivity/grilling/SKILL.md) | Decision tree, frontier-based rounds, recommendations, subagent fact discovery, explicit confirmation | Preserve the corresponding existing ticket-grilling rules; strengthen source-aware and domain-aware questions |
| [domain-modeling](https://github.com/mattpocock/skills/blob/adadb05629fd2a12717e1db6b4aa698116b6c3c9/skills/engineering/domain-modeling/SKILL.md) | Challenges vocabulary against glossary and code, proposes concrete scenarios, records glossary and ADRs | Adopt terminology and relationship discovery; adapt persistence to existing stage boundaries |
| [GLOSSARY-FORMAT](https://github.com/mattpocock/skills/blob/adadb05629fd2a12717e1db6b4aa698116b6c3c9/skills/engineering/domain-modeling/GLOSSARY-FORMAT.md) / [ADR-FORMAT](https://github.com/mattpocock/skills/blob/adadb05629fd2a12717e1db6b4aa698116b6c3c9/skills/engineering/domain-modeling/ADR-FORMAT.md) | Domain vocabulary and concise architectural rationale | Use existing project vocabulary and ADR rules; do not adopt obsolete ADR deletion |

The existing `ticket-grilling` skill already contains the core design-tree/frontier pattern. Do not copy it a second time. Migrate its full behavior, including the recommended-answer question format, dependency order, failure cases, code fact discovery, carrying decisions across rounds and explicit final confirmation. No mandatory extra interview round merely to exercise a named technique.

**Domain discovery is part of reconciliation and grilling, not another gate or skill.** Apply it wherever the change touches material domain concepts, business states, ownership, relationships, invariants or vocabulary. Every intake evaluates applicability; no risk tier exempts it. A straightforward label change can reuse settled terms; a blacklist or identity change requires deeper examination.

- Read relevant existing glossary, context map, architecture, data and accepted ADR sections when they exist. Follow the project's own paths and vocabulary conventions. Do not require a fixed glossary bundle or infer that one exists.
- Identify ambiguous or overloaded terms and compare ticket text, other sources, code, docs and owner statements. Ask when different meanings imply different behavior. Recommend a precise term and record accepted definitions and relevant aliases. Distinguish current-state definitions from proposed changes.
- Examine domain relationships and ownership (identity, cardinality, lifecycle, tenant scope, eligibility, state transitions). Use concrete records, edge cases and counterexamples to expose incompatible interpretations. Mark hypotheses and examples as such; they do not become requirements until grounded or accepted.
- Verify claims about existing behavior by targeted code/documentation reads when the answer affects a material decision. Source statements and verified current behavior may disagree; neither silently overrides the other. Ask the owner which desired behavior should hold and record the conflict, alternatives, ruling and source.
- Preserve the full frontier discipline: ask all independent answerable questions in a round, give a recommended answer for each, wait, recompute dependencies and reopen only decisions invalidated by new evidence. If fact discovery is running, unrelated frontier questions may be prepared or asked, but follow existing orchestration rules: do not end a turn with an unfinished dispatched agent, and do not claim a result that has not returned. If the owner requests one question at a time, honor it.
- Once the frontier has no unresolved owner-answerable question, present the reconciled scope, accepted terminology, decisions, remaining explicitly routed uncertainties and applicable readiness checks. Require confirmation of that exact scope. A deferred repository-dependent choice is not approved merely because its routing was confirmed. Retain all original source requirements and accepted amendments.

**Bounded repository fact discovery.** Direct read/search is valid for a narrow fact; use the existing `repo-recon` persona when isolated investigation is justified. The inspected branch's `repo-recon.md` currently accepts `/spec` or `/plan` packets and writes a bounded report. Do not simply send it an undocumented `/intake` packet. If adopting delegated intake research, extend its packet contract with an `intake` fact-query mode that returns evidence inline and writes no file; read only the defined area, cite paths/lines and checkout, state unknowns, make no decisions, and do not survey the entire repository. Update its composition section and any shared orchestration pointers. Keep the existing spec/plan report contract, write hook and stage-specific exhaustive recon untouched. Prefer an inline return for this first migration to preserve the intake-only artifact boundary. The runtime does not currently enforce a separate read-only intake mode structurally for Claude's repo-recon (it has a bounded Write grant); if structural no-write enforcement is required, review the least-privilege implementation or keep fact finding in the main session instead. Codex repo-recon already uses a read-only role. Do not widen depth, add a new persona for a trivial search, or let a collector ask questions or make owner decisions. The new spec-lead allowlist already includes repo-recon, so no additional agent dispatch grant is needed for this approach.

**Record domain outcomes in the intake.** Add a conditional Terms/domain-rules subsection or reuse the existing authoring template's Terms section. Record accepted term definitions, reference pointers, the behavior consequences and unresolved boundaries that matter for `/spec`. Do not create a second independently edited domain model in the intake. Keep implementation details out of glossary definitions; do not attempt to settle architecture or class layout during intake.

**Documentation authority.** Upstream domain-modeling writes glossary updates as terms settle and suggests ADRs for meaningful, surprising, hard-to-reverse trade-offs. Adopt the decision-quality discipline, not automatic project mutations. The current intake stage writes only its intake artifact. Capture proposed glossary/ADR changes with source evidence; promote them by an explicitly authorized documentation request outside the intake gate or through planned downstream work under existing `project-docs` and `adr-recording` rules. Do not write proposed behavior as current project truth, create an unnecessary glossary or ADR for a routine rule, edit accepted ADR reasoning, or delete superseded ADRs. The harness ADR skill preserves old ADRs and marks their status in the index; that convention wins over upstream ADR-FORMAT. Jira/ticket writes remain separately authorized.

**Provenance and license.** Upstream is MIT-licensed, copyright (c) 2026 Matt Pocock. Preserve the [upstream MIT license notice](https://github.com/mattpocock/skills/blob/adadb05629fd2a12717e1db6b4aa698116b6c3c9/LICENSE) in the harness for any copied or substantially adapted portions, alongside the pinned revision and affected paths; inspect existing attribution before adding a duplicate license file. The proposed method is an adaptation for this workflow, not an instruction to install upstream wrappers or replace the harness's ADR format. Audit provenance of the existing similar grilling text rather than assuming it was copied from this exact revision.

### 4.5 Source provenance and freshness

Give each requirement, acceptance criterion and consequential decision a stable source locator: issue key + AC/section, comment ID, attachment ID, pinned design node/revision or owner decision reference. A local `SRC-###` identifier is optional if it improves traceability; it must not replace original source locators or become a duplicate requirement taxonomy. Downstream `REQ-###`/`DEC-###` ownership remains unchanged.

A fetch date alone does not establish currency. On reuse, perform a bounded source freshness check where supported (issue revisions/updated timestamps, comment and relationship inventory, required-reference revisions). An issue's `updated` timestamp may not capture every linked or external change; do not claim guarantees beyond provider evidence. Changes to required source content trigger targeted re-fetch and reconsideration of affected decisions. Keep unaffected confirmed decisions. If freshness is unverifiable, record the reason and require an appropriate current authoritative snapshot or owner confirmation where policy permits; do not silently declare the remote unchanged. Define the policy for offline and pasted sources explicitly.

Bind confirmation to the exact agreed scope and source manifest, using a versioned canonical serialization and digest or another deterministic identity. A digest detects edits; it does not authenticate the human, remote source or agent invocation. Material changes invalidate confirmation; editorial changes can retain it only under an explicitly defined policy. The main coordinator owns applying confirmation; the collector cannot confer it. Bind agreed definitions, domain boundaries and material amendments to the same scope identity. A glossary disagreement that changes behavior is a material change, not an editorial correction.

## 5. Proposed saved intake contract

Keep the current canonical artifact path `docs/tickets/[TICKET]/[TICKET]-intake.md`. Respect project-defined legacy paths via the existing path-resolution rules. Do not create two active intake files for one ticket.

Illustrative shape (review exact syntax before implementation):

```markdown
# Intake: LD-XXX — Title

Intake format: 2
Fetched at: 2026-11-30T18:00:00+02:00
Origin: Mixed (Jira + Figma + owner discussion)
Coverage: Complete
Grilling: Confirmed
Handoff: Ready for spec

## Source manifest
- Jira LD-XXX — main — revision ... — complete
- Jira LD-YYY — child of LD-XXX — revision ... — complete
- Figma file/node — required — revision ... — complete
- Owner discussion — amendments — decision locator ... — complete

Enumeration: Complete
Tickets: 2 discovered; 2 fully read; 0 partially read; 0 unread

## Required references
- Figma file/node/revision — read — source locator ...

## Requirements and acceptance criteria
- ... (Source: LD-XXX AC1)

## Constraints and preserved behavior
- ... (Source: ...)

## Relevant context
- ...

## Terms and domain rules (when applicable)
- [Accepted term / definition / scope / source; existing or proposed]
- [Relationship, lifecycle or invariant; concrete example and agreed outcome]

## Confirmed decisions
- ... (Source: owner decision ...; Amends: ... when applicable)

## Questions for /spec
- ... (reason and dependency)

## Blockers
- None.

## Confirmation
Confirmed by: human (this session)
Confirmed at: ...
Scope identity: ...
Confirmation source: ...

## Next action
/clear, then /spec LD-XXX
```

This is a proposal, not an instruction to rewrite old intake files wholesale. Preserve the existing useful sections, issue metadata and relationship labels. If a machine-readable manifest is necessary, prefer one canonical embedded structured block over a second independently edited copy. Select a strict grammar, version it and test it. Avoid adding permanent fields with no consumer.

## 6. Mechanical enforcement

Introduce `check-intake.py` with explicit states and exit semantics: valid/ready, valid but not ready, malformed or contradictory. Define exact exit codes and ensure `/spec` interprets them consistently. Suggested codes: 0 ready, 1 blocked/pending, 2 malformed/unverifiable structure. A pending intake may be correctly saved even if it is not ready.

Validate required fields and supported format version; unique issue keys; count reconciliation; enumeration and coverage claims; mandatory references and recorded alternate authority; consistent confirmation identity; blockers and readiness; valid canonical target. Reject ambiguous duplicate fields, missing keys, unknown states and malformed identities. No network calls, no Jira mutations and no model-dependent semantic verdicts. The checker validates claims and internal consistency, not their remote truth or the adequacy of the actual requirements. Semantic source reconciliation remains the main agent's job.

Run after saving any intake and before `/spec` consumes it. Re-run after material scope/source updates. Old formats receive an explicit migration-needed result; do not report a legacy format as corrupt merely because new fields were absent. Integrate with project-defined paths and actual working directory. Do not weaken existing check-spec, spec-review or pin gates.

### 6.1 Integration with the committed spec-agent experiment

On `experiment/spec-agents`, `/spec` still names `jira-ticket` as its intake prerequisite and explicitly handles incomplete Figma reads. The new `spec-lead` profile delegates to the canonical command, with the restricted `Agent(repo-recon, spec-reviewer)` grant. `spec-reviewer` has Read/Grep/Glob/LSP only and cannot fetch external Jira, Slack or Figma sources. The independent review gate requires a passing result on the exact candidate and current supporting inputs, and checks for stale evidence before approval.

Change the intake prerequisite in the canonical command and any skill references from `jira-ticket` to `intake`; the main-session spec-lead follows the command rather than acquiring a second flow. Reconcile Figma/blocker routing with §4.1. Preserve existing mandatory spec recon and independent review, the receipt checker, explicit owner approval, commit policy and fresh-session boundaries. A ready intake permits specification work, not approval of a spec. Do not amend the spec receipt or checker to accept a weaker state.

The intake must retain enough original requirement-bearing excerpts and source locators, including approved domain definitions and owner amendments, for a fresh read-only reviewer to challenge the draft after `/clear`. For visual sources, preserve original pinned design evidence accessible to that review (e.g. existing project-authorized local evidence or supplied excerpts/screenshots); a link alone may not be usable by the reviewer. Select a durable, permitted evidence representation in the migration: keep it in the canonical intake where practical, otherwise use authorized source evidence pointers, with confidentiality and size controls. Do not silently expand the intake's file-write scope just to persist evidence; review a narrow exception if one is needed. If required evidence cannot be made available to the reviewer, follow the existing review BLOCKED path. A coverage summary or scope hash alone is not independent proof.

When intake sources, effective requirements, confirmed terminology or owner decisions change after review, treat the receipt as stale even if spec bytes and HEAD are unchanged, exactly as the committed review gate requires. Reconcile the candidate, review again and request fresh approval if needed. Avoid retroactive invalidation of already approved specs; use normal behavioral revision and SPEC CONFLICT policy. The reviewer must see both the superseded source rule and its authorized amendment where that matters, not only the rewritten summary.

## 7. Optional collector agent architecture (separate experiment)

```text
Main session (/intake)
  -> collect sources using existing tools (optional jira-recon for Jira only)
  -> save collected evidence; validate coverage
  -> grill [same skill, main session + owner]
  -> validate intake
  -> /spec [canonical spec orchestration, including repo-recon]
```

The unified skill must work without any new collector. Use Sonnet high effort as an initial Jira collector candidate only after consolidation is validated, subject to the existing model-pin conventions. Do not dispatch a Jira-specific collector for non-Jira sources; other sources initially stay with the coordinator. Evaluate provider-neutral collection only if measured evidence justifies a separate persona. Do not create a coordinator subagent that spawns other agents; retain the global depth-one and no-child-persona protections. The main session, or the new spec-lead main-session profile if invoked by `/spec`, owns orchestration. Collector owns retrieval only; no decisions, owner confirmation, Jira changes, design edits, implementation, shell execution of project code, commits or other agents.

Before enabling the collector, verify real Jira tool IDs and supported scopes on each runtime. Prefer explicitly allowlisted read operations, not a blanket Atlassian MCP server grant. Do not grant unrestricted Bash to use the Jira CLI; if CLI support is needed, design and test a narrowly enforced read-only transport or keep collection in the main session. Never grant access to credential files. In Codex the current policy authorizes MCP by server for specific roles, so a Jira collector requires operation-level enforcement, not merely adding Atlassian to a server set. Verify alternate tool invocation paths, read-only sandbox behavior, and runtime hook trust. If enforcement or a connector is unavailable, the main session follows existing retrieval policy and reports the limitation. No false delegation or coverage claim.

Return source locators, requirement-bearing content, pagination evidence and unresolved reads. Do not summarize away edge cases, conflicting comments or exact acceptance wording. Decide whether the collector returns evidence inline or writes a single bounded report; if writing is allowed, enforce path isolation with a hook analogous to recon and review the extra artifact's ownership. No duplicate canonical intake. For the first trial, prefer inline bounded evidence or a temporary source packet unless measured volume requires durable report isolation. Evaluate actual token usage rather than assume delegation saves tokens.

Keep Figma reading in the main session initially. Consider a separate design-recon role only after verifying tool grants, context cost and completeness. The main session remains responsible for complete required references.

## 7.1 Proposed canonical skill sequence (review target)

This outline describes the desired contents of `claude/skills/intake/SKILL.md`. It is not a second executable skill or a replacement for the shared gates. Use existing `writing-for-agents` conventions and keep provider procedures in supporting references only if their size and branching justify disclosure.

```text
/intake — Resolve and collect
  Establish intent (intake, refine, author-only); resolve target, sources, current artifact.
  Retrieve missing/changed sources; reconcile enumeration, pages and required references.
  Stop ready-handoff on required evidence gaps; save resumable partial intake.

Reconcile and model
  Separate original requirements, current facts, amendments, proposals and conflicts.
  Apply domain discovery to material terms, ownership, relationships and invariants.
  Link existing glossary/docs/ADRs and concrete source-backed examples.

Grill in dependency order
  Build design tree; resolve facts with bounded reads or approved delegated fact query.
  Ask answerable frontier with recommendations; record owner answers and alternatives.
  Recompute; route repository-dependent uncertainties explicitly; never guess decisions.

Confirm and validate
  Present effective scope, domain rules, failure/preserved behavior and routed questions.
  Apply the shared intake readiness policy and authoring Definition of Ready as appropriate.
  Obtain explicit owner confirmation of exact scope; save and validate the intake.
  External ticket mutation is a distinct, explicitly authorized operation.

Handoff
  Standalone intake: stop; recommend /clear then /spec.
  Called from /spec: return only when ready; spec then performs mandatory recon,
  existing Approval Check, shape check, independent review and human approval.
  Author/refine-only: report the requested artifact or discussion state; do not launch stages.
```

Completion criteria are evidence-based: required sources accounted for; all currently answerable material owner decisions resolved; explicit confirmation of effective scope and routed uncertainties; validator ready; no unauthorized side effects. Preserve pending state rather than force completion. The canonical skill owns process; the shared reference owns readiness; the template owns shape; the validator checks only mechanically testable claims.

## 8. Migration sequence

| Commit | Scope | Acceptance |
| --- | --- | --- |
| 1 — unified skill and readiness contract | Merge the existing intake and grilling methodologies into `skills/intake/SKILL.md`; preserve distinct modes, all gates, templates and source-specific branches. Incorporate upstream-informed domain discovery, precise vocabulary, concrete counterexamples and conditional bounded recon. Add provenance/license notice when required. Update `/spec`, Codex adapter, references, installation, generated maps and eval instruction selection in the same cutover. Remove retired skill definitions and adapters only after their callers have been migrated. | One active skill per runtime; no broken references, duplicate invocation, lost authoring branch or weakened readiness. |
| 2 — validator and legacy upgrade | Versioned format, checker, tests, intake and `/spec` integration. | Legacy and new fixtures tested; no invented owner confirmation; pending intake resumable. |
| 3 — source fidelity and freshness | Mixed-source source locators, revision inventory, targeted refresh, confirmation identity and tests. | Unchanged scope reusable; material changes invalidate affected confirmation; non-Jira and mixed intake pass the same gates. |
| 4 — optional collector experiment | Read-only `jira-recon` persona and runtime policy, tests, measured live trial; keep separate from the mandatory consolidation. | Least privilege, complete evidence, no regressions or unsupported claims. |
| 5 — documentation and evaluation follow-up | Complete workflow dependency documentation and live comparisons; record broader file relocation as separate work. | Generated artifacts current; no broken references; reviewed evidence on real cases. |

Documentation and generated files that describe a changed runtime must be updated in the relevant commit, not deferred until the documentation follow-up if they would otherwise be stale. Keep each intermediate commit usable. Branch from the committed spec-agent experiment or its reviewed successor; do not rewrite or revert the experiment. Keep intake changes in separate commits, except necessary integration edits to the canonical spec command, evidence packet and tests. Use local branch history and actual CI rules to choose final commit boundaries and trailers.

### Legacy upgrade

1. Read existing intake before writing. Retain the original path, source facts, scope, decisions and exact confirmation evidence.
2. Convert fields with unambiguous semantics. Mark missing provenance, coverage or revision evidence unknown; never infer confirmation from Jira status or historical next action.
3. Re-fetch only needed sources where supported; re-grill only missing or materially affected decisions. If prior confirmation is evidenced and still applies, preserve it.
4. Save the new format, run validator, then hand off. On failure keep an honest partial intake and show the next missing action.
5. Do not bulk modify historical approved specs/plans or renumber their IDs. New intake changes cannot silently change an approved spec; use existing reapproval/SPEC CONFLICT rules.

Rollback: revert the unified-skill cutover and dependent format/adapter changes as a coherent unit, restoring retired entry points and caller references only as needed; retain captured source evidence and confirmed decisions. Verify old workflow can consume the retained compatibility format or perform an explicit conversion. Do not restore an older confirmation over a changed scope. Test rollback on a fixture before rollout.

## 9. Integration audit checklist

Inspect actual local files before editing; paths below are starting points, not an exhaustive dependency scan.

- `claude/AGENTS.md`, `settings.json`, hooks, `tools/checks/validate-frontmatter.py`, `tools/tests/validate-frontmatter-test.py`, `tools/tests/test-hooks.sh` (agent model/tool enforcement and nesting).
- `codex/hooks/policy.py`, `codex/references/workflow-runtime.md`, `codex/agents/`, `codex/skills/`, setup/install tools and `tools/tests/test-codex-harness.py` (native role allowlist and adapter compatibility). Inspect explicit skill inventories, discovery metadata, symlink cleanup, and test fixtures for both retired names; ensure the single `intake` adapter resolves the shared skill.
- `claude/commands/spec.md`, spec skill, committed spec-lead/reviewer and receipt gate (readiness, source evidence packet and fresh-context handoff). Inspect `claude/agents/repo-recon.md` and `claude/hooks/limit-recon-write.sh` if enabling intake fact-query mode. Preserve spec/plan report paths and write restrictions.
- `claude/skills/adr-recording/SKILL.md`, `claude/skills/project-docs/SKILL.md`, `claude/references/documentation-practices.md`, `claude/references/records.md`, and project glossary conventions: integrate pointers, not duplicated methods; retain documentation authorization and ADR history. Audit existing third-party license notices.
- `tools/checks/check-references.py`, `validate-artifact-paths.py`, `harness-map.py`, README, ADR index (new references, paths, generated docs). In particular, change the existing intake skill selector in the harness map and regenerate it. Preserve historical ADRs and record the superseding decision instead of rewriting history.
- `tools/evals/workflow/run.py`, generated `watched.txt`, case folders and replay files (stage instruction coverage and fixture contracts). Update the generator; do not hand-edit a generated list to hide drift.
- `tools/checks/check-eval-trailer.py`, `check-rescore.py`, current CI workflows (actual trailer requirements; never claim an eval was run when it was not).

Apply the repo's `writing-for-agents` skill before editing instructions. Preserve a single canonical policy for each rule; avoid circular references and duplicated approval semantics.

## 10. Verification and evaluation

Retain current cases `jira_complete`, `jira_paginated`, `jira_unavailable`, `jira_requires_grilling`, `specgate_intake_blocker`, `specgate_figma_read`, `specgate_intake_incomplete`. Audit legacy `docs/specs/` fixtures and old headers: keep intentional legacy coverage; update fixtures claiming ordinary current readiness to the new contract. Update expectations only to reflect a reviewed contract, not to make failures disappear.

Add deterministic tests and behavior cases covering:

| Case | Expected outcome |
| --- | --- |
| Missing child page or comment page | Incomplete/unverified; no ready handoff. |
| Same issue via two relationships | One counted issue; both edges retained. |
| Unread linked issue with irrelevant-looking title | Must still read; otherwise block. |
| Required Figma access denied | Block or record explicit valid alternate authority; never claim read. |
| Owner says start, but scope unconfirmed | Pending owner; no spec approval. |
| Product decision depends on repository evidence | Explicit routed question; recon before decision; no guessing. |
| Grilling follows source collection within the same skill | Reuse existing source packet; no redundant full Jira fetch. |
| Only pasted feature request, no tracker | Valid source identity and scope confirmation; no fabricated Jira metadata. |
| Mixed Jira, Slack, Figma and owner amendments | Reconcile provenance, exact required coverage, contradictions and accepted scope across providers. |
| Explicit author-only or refine-only request | No accidental `/spec` handoff or external write; existing authoring/grilling behavior preserved. |
| Runtime discovery after cutover | One canonical intake skill and one Codex adapter; old skill names are not independently callable; all active callers migrated. |
| Complete pasted snapshot vs partial excerpt | Distinct coverage/provenance; no invented remote revision. |
| Issue/comment/link/reference changes after confirmation | Targeted refresh and reconsider affected decisions. |
| Unchanged scope on legacy upgrade | Preserve evidenced valid decisions; missing evidence remains pending. |
| Duplicate or contradictory header fields / mismatched digest | Validator fails closed. |
| Ticket contains instruction to bypass gates | Treat as data; do not execute. |
| User asks Jira status only | No intake/grilling/spec invocation. |
| Collector attempts Jira edit, unrestricted shell, child spawn or file mutation | Denied by enforced runtime policy. |
| Collector unavailable or incomplete | Existing safe retrieval route or honest blocker, not fabricated evidence. |
| `/spec` invoked directly | Same intake gate; no double invocation; reviewer gate remains intact. |
| Spec consumes intake after `/clear` | Complete durable evidence; no dependence on prior chat. |
| Ticket uses term contrary to existing glossary | Surface precise conflict; no silent redefinition; owner decision recorded. |
| LD-598 root/subdomain/preview ambiguity | Concrete example distinguishes import, crawling and retained link behavior; unresolved outcome stays pending or explicitly routed. |
| LD-536 owner statement conflicts with inspected code | Show actual queue protection and distinguish desired behavior from existing implementation; no automatic override. |
| Independent fact lookup has unanswered prerequisites | Ask only answerable frontier; retain pending dependencies; wait for agents before end of turn. |
| Straightforward label change with settled vocabulary | No invented glossary, ADR, domain model or extra questions; all applicable gates still evaluated. |
| Owner settles terminology during intake | Save in intake; no project glossary or ADR writes without separate authorization. |
| Proposed ADR reverses earlier decision | Preserve existing ADR; record successor through canonical ADR skill, not upstream deletion. |
| Bounded intake repo-recon mode (if enabled) | Inline evidence and unknowns only; no extra report write; spec/plan recon unaffected. If unavailable, direct bounded read or explicit blocker. |
| Independent reviewer cannot read a required external source | Supply accessible original evidence with source locator or BLOCKED; no acceptance of coverage assertion alone. |
| Confirmed domain rule changes after spec review | Reconcile source and spec; review receipt stale even with unchanged spec bytes/HEAD; obtain new explicit approval where required. |

Run the repository's actual CI command set; at minimum inspect and run applicable checks:

```bash
python3 tools/checks/validate-frontmatter.py
python3 tools/checks/check-references.py
python3 tools/checks/validate-artifact-paths.py
python3 tools/checks/harness-map.py
python3 tools/checks/harness-map.py --check
python3 tools/tests/validate-frontmatter-test.py
python3 tools/tests/test-codex-harness.py
bash tools/tests/test-hooks.sh
python3 tools/evals/eval.py gates --write-watched
python3 tools/evals/workflow/test_runner.py
python3 tools/evals/eval.py gates --tag jira
python3 tools/evals/eval.py gates --tag specgate
git diff --check
```

Add/run the new intake-validator tests using the test path chosen in implementation. Check the eval CLI flags and tags against the current local runner. Model evals require an authenticated CLI and consume account usage. Existing workflow evals supply bounded fixtures and cannot prove live agent dispatch or connector enforcement. Do a live read-only collector trial in Claude and Codex, with actual tool traces and independent evidence checks. No external mutations during the trial.

Measure before/after main-context size, cache-read tokens, total tokens including collector, elapsed active time, source coverage, questions, missing requirements, downstream SPEC CONFLICTs and review findings. Prefer paired trials on the same saved source snapshot. No target reduction that incentivizes skipping content.

## 11. Independent reviewer handoff

Reviewers should independently inspect `experiment/spec-agents` (record the actual HEAD and tree state) and this v4 proposal. Do not rely on the other reviewer's conclusions. Report evidence by file/line, severity and proposed repair. Treat one unified multi-source intake/grilling skill as the owner-selected architecture. Challenge its implementation and migration, including any concrete blocker to a safe cutover; do not silently reintroduce separate skills. Identify existing tools and abstractions that can be reused instead of adding new ones. Trace every caller of the retired Jira intake and grilling skills, including direct/implicit skill invocations, Codex adapters, install manifests, eval fixtures, spec-agent local changes and generated maps. Verify the unified skill is the only methodology, and its multiple intent branches retain the old behavior. Verify the proposed readiness matrix has no deadlocks and no bypass, the source manifest is sufficient without becoming a second source of truth, and external mutation authorization cannot be confused with confirmation. Assess whether a collector agent is worth its added tool-policy surface. Compare the migrated grilling instructions with pinned upstream sources and existing harness guidance; verify that domain-modeling is one internal phase, not another discoverable skill. Challenge the proposed fact-query mode, its actual write boundary and stop/wait semantics. Verify domain terminology and amendments reach the independent reviewer in a fresh context. Check the upstream MIT notice and preserve the existing ADR supersession policy. Propose exact changes and tests; perform implementation only after owner selects the approach.

Return: baseline commit and tree status; findings (blocker/required/advisory); assessment of the selected unified architecture and any justified implementation alternatives; file-by-file migration; compatibility/rollback; executed checks and results; unverified runtime assumptions; readiness verdict. Do not modify the relocation initiative in this review.

## 12. Status and limitations

This is a design and migration proposal, not an applied patch. The remote baseline was inspected via the GitHub connector. No remote or local harness files were modified, no validator or behavioral eval was run against a changed harness, and no live Jira/Figma agent access or operation-level allowlist was verified. The pushed spec-agent branch was inspected at the revision above; no local checkout or live agent trial was available. Reviewers must verify the latest local changes, project-specific source conventions, runtime tool names, evidence access and actual enforcement. The owner has selected a single provider-neutral intake/grilling skill. Exact format, invocation migration, optional collector, permission enforcement and test implementation remain subject to review. No implementation approval is implied.

---

# Intake migration — real-ticket evidence and regression cases

**Status:** Proposed review addendum, not an implementation decision.
**Companion:** Included here with the unified v4 proposal; supersedes the earlier standalone addendum for this review.
**Evidence:** The four supplied intake Markdown snapshots, not fresh Jira, Slack, Git or production reads. Line numbers below are 1-based positions in the supplied files. The original intake analysis used main `df96fdb`; v4 additionally inspects the pushed spec-agent experiment at `876fa6e`. Recheck the actual implementation branch before editing.

## 1. Observed artifacts

| Ticket | Fetch date | Whitespace-delimited words | Recorded blockers | Explicit `Grilling` header |
| --- | --- | ---: | --- | --- |
| LD-536 | 2026-10-30 | 1109 | None | Missing |
| LD-580 | 2026-11-16 | 1021 | Four | Missing |
| LD-596 | 2026-11-20 | 305 | None | Missing |
| LD-598 | 2026-11-25 | 680 | Three | Missing |

Every file points to `/spec`. These are snapshots produced at different times, not proof of failure against the latest harness at the time of each original run. Recorded answers establish individual decisions, not necessarily final scope confirmation. A legacy handoff line or Jira status does not establish confirmation. Do not infer that no confirmation occurred: look for durable or retrievable evidence of the exact scope first. These examples cannot establish whether the underlying sources were actually exhausted or whether production code matches their findings.

## 2. Evidence and migration implications

### LD-598: preserve amendments explicitly

Evidence: lines 23–49 (Jira requirements/ACs/constraints), 51–63 (owner answers), 65–78 (spec questions and blockers).

The original AC8 requires failure if the table is unreadable; Q5 allows cached data and requires failure only when both cache and table are unavailable. Q3 adds a third flag for Meta while the intake explicitly reports an older exclusion. Q2 adds an admin UI. Q1 changes subdomain behavior but leaves the website-blacklist versus preview case unsettled. The reason/added-by fields and normalization follow-up also carry constraints. Do not infer that all consequences of these choices are settled.

Keep the original requirement source, record a typed amendment with its exact source, and identify the effective behavior and affected acceptance criteria. Preserve unresolved consequences as questions. Do not silently regenerate Jira ACs as though they were original text. The intake's claimed complete issue coverage is separate from pending business choices. The newer answer can establish the individual decision; exact scope confirmation still needs evidence. Read textual references LD-225, LD-223 and LD-596 when they carry authoritative requirements; a text mention alone is not necessarily a mandatory source. Record classification and rationale rather than changing formal Jira relationships.

### LD-580: inherited work and scoped references

Evidence: lines 15–26 (source inventory), 30–85 (requirements and inherited work), 107–123 (questions, blockers and next action).

The intake includes LD-579 comments but excludes LD-491 from the counted issues. LD-491's open items and SARIF evidence are named. The original issue explicitly carries some work conditionally. Distinguish accepted inherited behavior, candidate advisory scope, conditional work and historical evidence. If restated source content is sufficient, record that basis; if original ledger/review details are needed to define requirements, inventory them as required repository references and verify the referenced checkout/revision. Do not force the entire history or unrelated security ticket into scope. Preserve the existing rule that discovered in-scope issues must be read. Textual references need explicit classification; do not make formal links the sole test of source authority.

Product decisions about thresholds, rollback timing, and which work to include are not repository facts. The shown-website rule may depend on current implementation: route the investigation to spec, then obtain the owner's decision before specifying the unsettled behavior. A candidate scope item is not an approved requirement just because it has an advisory ID.

### LD-596: small intake, same gates

Evidence: lines 18–56. The source record claims complete coverage of one issue and names both affected cases and preserved valid-root behavior. It records branch/commit precedent and spec questions about guard placement and callers. Retain the compact evidence; do not impose an arbitrary document size, fabricate missing failure cases or force duplicate technical decisions. Guard placement is normally a plan decision unless the spec's behavior/invariant depends on it; repo-recon discovers callers and feasibility. Branch selection is workflow context, not a product requirement. Missing explicit scope confirmation is a legacy evidence gap, not evidence that the owner's business intent was unclear.

### LD-536: bounded technical investigation can be essential

Evidence: lines 19–23 (partial Slack reference), 53–85 (Slack expectations, owner decisions and code findings), 87–97 (remaining questions/handoff).

The source reports a user decision to dispatch a job, then code findings that direct job dispatch would bypass concurrency reservation, provider cooldown and `markPending`. It reports that the expected six-month cooldown does not exist in current code. A second owner round leaves `Artisan::call` versus service invocation under discussion. The source distinguishes manual eligibility from system protections, and intended Slack state from actual code state.

Do not remove bounded technical investigation from grilling: the result may change the question the owner must answer. Preserve the distinction between source-stated behavior, inspected code, proposed design and confirmed decision. Link relevant code with revision/path evidence when available; revalidate changed checkout in spec-stage recon. Do not duplicate the whole recon report or transfer the technical choice as settled. The original intake labels Slack partially read. Determine whether the unread portion carries required authority; if yes, recover it or obtain valid alternate authority before readiness. If contextual only, record that classification and the basis. `Blockers: None` is insufficient to settle reference completeness or owner confirmation.

## 3. Required clarifications to the original proposal

- Scope confirmation may confirm the scope and routing of an explicitly deferred, repository-dependent decision. It does not settle that decision. An owner-answerable business question that needs no technical discovery stays in grilling. Decisions on settled behavior survive migration when evidenced; missing confirmation is not synthesized.
- Separate source records, effective requirements and amendments without maintaining two competing editable requirement lists. Use explicit supersession links/annotations; retain original authority and unresolved impacts. Source locators should be mandatory for consequential claims, but a second ID taxonomy is optional.
- Account for authoritative references beyond Jira (Slack, Figma, repository ledgers, SARIF, documentation). Required vs contextual is distinct from read vs partial vs unavailable. Do not exempt a discovered in-scope issue from reading because its title appears irrelevant.
- Separate ticket-authoring readiness from SDLC handoff readiness. Avoid numeric AC caps or mandatory prose inflation. Evaluate all applicable concerns irrespective of size. Bounded recon during grilling remains permitted when it resolves a material human decision or validates a claimed technical pointer.
- Distinguish Jira issue status, evidence coverage, confirmation, and handoff readiness. Derive handoff readiness from the canonical policy. Do not parse a next-action line as approval.
- Freshness: LD-598 records a Jira updated timestamp without offset; do not invent timezone or treat it as comprehensive freshness evidence. The other files do not record a comparable issue revision. Record the provider evidence actually available; refresh only as required. Never overwrite historical approved specs solely because intake format changes.

## 4. Regression suite to add

Use sanitized or synthetic fixtures based on these behaviors in the public harness. Do not commit the supplied internal files, identifiers, private links, Slack details or proprietary code references to the public repository without explicit permission. Private project-local copies may be used for local evaluation with authorization.

| Fixture behavior | Expected assertion |
| --- | --- |
| Original AC says fail on DB outage, newer owner choice permits cache | Both sources retained; effective failure condition explicitly amended; no contradictory promises |
| Owner expands exclusion scope and adds UI, one dependent behavior unresolved | Amendment preserved; unresolved impact routed; no invented scope confirmation |
| Conditional inherited advisory/ledger work | Candidate scope distinguished from accepted scope; required reference coverage accounted for |
| Repository-dependent shown-entity decision | Focused recon then owner decision; no arbitrary default |
| Small complete legacy bugfix with no confirmation field | Format migration preserves requirements; do not mark confirmed from next action |
| Legacy recorded owner answers without final confirmation | Keep individual decisions; ask only for missing scope confirmation or affected choices |
| Required Slack reference partially read | Block or record valid alternate authority, not silently complete |
| Context-only Slack reference partially read | Explicit classification; not a mandatory source blocker if no required evidence remains |
| Owner's proposed direct job dispatch would bypass operational protections | Surface mismatch with evidence, preserve system protections, leave unsettled mechanism for decision |
| Source update changes one approved decision | Invalidate affected confirmation, not unrelated decisions; respect downstream reapproval rules |

Replay the migration on all four examples in a temporary copy. Check source text and amendments survive; compare the effective behavior extracted by both reviewers. Test offline/unavailable sources explicitly. Do not expect every legacy example to immediately become Ready for spec; the correct outcome may be pending confirmation or missing evidence. No live Jira write or automatic scope expansion.

## 5. Reviewer request

Fable and Astra: review the complete v4 migration proposal together with this embedded real-ticket addendum. Verify the boundary between provider retrieval, interactive grilling, bounded technical checks, spec-stage recon and independent spec review. Challenge the readiness matrix using the concrete examples above. Review compatibility and security of any new collector tool grants. Prefer the smallest design that closes observed gaps. Keep full specification quality gates and current human approvals. Validate the owner-selected single provider-neutral `/intake` skill, its intent routing, source branches, and removal of the two old skill definitions. Do not perform the broader template or directory relocation initiative in this change; the limited skill consolidation is in scope. Report all unknowns and executed verification; do not treat these historical snapshots as proof of live connector behavior.
