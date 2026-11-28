# Finding evidence in the repository

Use this guide when a spec or plan relies on an existing convention, command
or implementation. The spec skill defines which sources take precedence.

## 1. Choose the smallest evidence path

1. **Reuse current evidence.** Check whether the relevant code, instructions,
   ADRs or verification commands changed. Refresh the affected conclusion.
2. **Inspect locally** for a bounded change in a familiar area. Read the
   applicable rules, owner, closest sibling and relevant test or command
   definition. Use project docs to find the source.
3. **Dispatch `repo-recon`** for unfamiliar areas, module boundaries, schema,
   public contracts, lifecycle or concurrency changes, or when a needed
   precedent or exact command remains unresolved. Give the agent the calling
   stage, area, questions and output path
   `docs/tickets/[TICKET]/[TICKET]-recon-[area].md`. The
   [recon agent](../agents/repo-recon.md) defines the report. Read the sections
   that answer your questions.

Parallel surveys need disjoint areas with independently answerable questions.
When one survey determines the next question, run them in order. Preserve each
survey’s limits and surface conflicting evidence.

### Verify claimed reuse

Read the implementation and the callees needed to establish the claim. Check
inputs, matching rules, scope, return values and side effects. Record the source
and conclusion in the spec or task. Reuse the implementation when its behavior
matches; identify any intended change. Honor recorded owner decisions.
If the approved spec promises behavior the unchanged implementation cannot
provide, `/plan` returns `SPEC CONFLICT`.

Quote verification commands from repository sources. A command definition
establishes how to run a check; only an executed result establishes its outcome.
Mark a missing command unresolved.

## 2. When no precedent exists

- **Not surveyed** means the area was outside the evidence gathered.
- **No precedent found for** means the survey covered the area and found no
  applicable convention. In the spec justify a new choice against the
  requirement or an explicit decision. In the plan carry the uncertainty as a risk.
- Raise an `OPEN QUESTION` in the spec when evidence conflicts or the choice
  changes an unsettled acceptance criterion, schema, public contract or lifecycle.
  Use an established owner or sibling naming convention where one exists.

For a sample report see [repository precedent example](repository-precedent-example.md).
