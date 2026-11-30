# Finding evidence in the repository

Use this guide when a spec or plan relies on an existing convention, command
or implementation. The spec skill defines which sources take precedence.

## 1. Run recon for each spec and plan

Dispatch `repo-recon` before drafting or revising either artifact. Give it
the ticket scope, stage, existing report paths and a stage-specific report path
under the project's ticket artifact directory. Wait for the report. If the
agent returns it inline, save it in the ticket worktree.

- For a spec, follow each requested behavior from its entry points through the
  owning code to affected callers, data, tests and documentation. Link the report
  from the spec and identify any unverified paths.
- For a plan, give the agent the approved spec and its recon report. Check the
  paths against the current checkout and trace any missing dependencies,
  registrations, consumers and verification commands for the planned tasks.
  Link the plan-stage report from the plan. Reconcile its affected callers and
  tests with the task packets, including sibling test files for the same entry
  point. Put each affected test in its task's verification scope. Distinguish
  likely edits from paths used for reading or verification.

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
