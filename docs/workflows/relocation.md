# Proposed follow-up: make the harness navigable by workflow

**Status:** design proposal; not applied by the spec-agent trial.
**Reviewers:** Fable and Astra, independently against the then-current repository.

## Problem and objective

The harness is not inherently too complex for its agents. It is hard for a person to trace. To understand `/spec`, a maintainer needs to discover the command, personas, skills, templates, shared references, scripts, hooks, adapters, and tests. Preserve every engineering guarantee and avoid a second copy of policy. The goal is discoverability and ownership, not smaller specs or skipped quality gates.

## Recommended organization

Keep runtime-discovered entry points and shared cross-stage policies in their current roots. Move only supporting files owned by one skill after a full reverse-dependency audit. Proposed candidates, not approved moves:

| Current path under `claude/` | Candidate destination | Reason |
| --- | --- | --- |
| `references/templates/spec.md` | `skills/spec-driven-development/templates/spec.md` | Spec-owned output shape, if consumers can be updated |
| `references/templates/bugfix-spec.md` | `skills/spec-driven-development/templates/bugfix-spec.md` | Same ownership |
| `references/templates/plan.md` | `skills/planning-and-task-breakdown/templates/plan.md` | Plan-owned output shape; downstream consumers must follow |
| `references/templates/task.md` | `skills/planning-and-task-breakdown/templates/task.md` | Review ownership: shared task contract may justify keeping it in references |
| `references/templates/ticket.md` | `skills/ticket-grilling/templates/ticket.md` | Evaluate whether Jira intake and other users make it shared |

Do not move `commands/`, `agents/`, `skills/*/SKILL.md`, runtime hook roots or shared cross-stage policy files just to collocate a stage. `spec-quality-gates.md`, `plan-quality-gates.md`, `repository-precedent.md`, `spec-pin.md`, `risk-tiers.md` and `ticket-ledger.md` have multiple owners/consumers and should retain canonical shared locations unless evidence justifies another home. Scripts already beside their owning skills should normally stay there. Historical ADRs should retain provenance, not be rewritten into new decisions.

A possible hybrid structure:

```text
claude/
  commands/                 # runtime entry points
  agents/                   # runtime personas and explicit main profiles
  skills/
    spec-driven-development/
      SKILL.md
      templates/            # only if reverse audit supports moving
      scripts/
    planning-and-task-breakdown/
      SKILL.md
      templates/
      scripts/
  references/               # shared policies, shared artifact contracts
  hooks/
docs/
  workflows/
    spec.md
    intake.md
    plan.md
    build.md
    test.md
    review.md
    release.md
  harness-map.html          # generated, not manually edited
  adr/
```

## Human workflow dependency explorer

Extend the existing generator and map rather than create a competing documentation site. Each stage view should expose an ordered execution flow and a dependency tree with a direct link to each canonical file. Distinguish runtime entry, dispatch, skill preload/invocation, conditional reads, templates, policy ownership, script execution and hook registrations. Show both outgoing and reverse dependencies. Label unknown dynamic edges rather than pretend static scanning can see runtime decisions.

Possible CLI (proposed interface):

```bash
python3 tools/harness/dependencies.py spec
python3 tools/harness/dependencies.py --all
python3 tools/harness/dependencies.py --reverse spec-quality-gates.md
python3 tools/harness/dependencies.py --format mermaid
python3 tools/harness/dependencies.py --check
```

Prefer extending/reusing `tools/checks/check-references.py` and `tools/checks/harness-map.py` parsing rather than duplicating a second reference resolver. The explorer should derive known edges from source, mark stage trigger conditions that require maintained metadata, and never become a runtime instruction file. Generated documentation should have a deterministic freshness check in CI.

## Audit and migration sequence

1. Land and evaluate the spec-agent behavioral trial independently. Do not combine physical moves with review-gate behavior changes.
2. Inventory all source and reverse references: Markdown links, backticked relative paths, named skill/persona pointers, `§` headings, script imports, config and hook commands, shell paths, native Codex roles/adapters, setup symlinks, map generator metadata, tests, eval stages/watch lists, CI workflows, public README examples and documentation. Resolve paths from their physical file directories as the Codex runtime requires. Treat ambiguous references as blockers for moving that file.
3. Establish current behavior and run all existing deterministic checks. Record any pre-existing failures separately. Identify the owner of every relocation candidate and verify whether it is shared before choosing the destination.
4. Use `git mv` for the smallest coherent ownership group. Update every active consumer in the same commit, including relative paths in the moved documents themselves. Update validators/resolvers where path assumptions genuinely change; do not disable their checks to accept drift. Keep only one canonical file. Avoid compatibility copies that could diverge. Historical ADR links need a deliberate policy (retain provenance or redirects), not blind replacement.
5. Regenerate the harness map and the workflow eval watch list from their source generators. Update stage-centric documentation. Ensure old active path spellings are gone and no downstream path now resolves to the wrong file with the same basename. Check installed symlinks, Claude discovery, Codex adapters/native roles and hook/script permissions in an isolated installation, then restart sessions.
6. Run all existing reference, artifact path, frontmatter, writing, generated-map, installer, hook, Codex, workflow-runner and relevant live behavioral checks. The runtime should produce identical artifact contracts, enforcement and gate decisions. Record the real eval/commit trailers as required.
7. If a move makes context pointers harder to resolve or adds duplication, reject that move. Use a workflow map instead. The objective is traceability, not maximal relocation.

## Acceptance criteria

- A maintainer can open one workflow page and identify the canonical owner, inputs, outputs, required and conditional files, checks and handoffs for the stage.
- Both forward and reverse dependency queries expose the moved resources and any unresolved dynamic links.
- Existing entry points, skills, role discovery, artifact paths, reviewer independence, recon, approval and all quality gates retain their behavior.
- All active references resolve, generated artifacts are current and existing validators pass.
- Each moved resource has exactly one canonical maintained copy, and a rollback is one isolated Git commit away.

## Explicit non-goals

No lightweight/standard/complex gate bypass. No specification length targets. No change to requirement IDs, owner approval, review/test/release enforcement, model pins or permissions. No all-at-once rearrangement. No runtime-dependent links invented solely to make the documentation tree look cleaner.
