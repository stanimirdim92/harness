---
name: executor-development-discipline
description: Implements a planned task through thin behavioral slices, test-driven development, focused verification, evidence-driven retries, and atomic commits. Use only when /build explicitly selects it for an executor; do not use it for planning, independent verification, review, or release decisions.
---

# Executor Development Discipline

Apply this methodology to one bounded implementation task. The task packet owns
the outcome, acceptance criteria, scope, dependencies, and verification commands;
this skill owns how the executor changes code safely.

## The Task Packet Is the Contract

Implement the acceptance criteria as written. Do not reinterpret, weaken, or
extend them. If a criterion turns out to be infeasible against the actual
repository, contradicts what you find in the code, or requires a decision the
packet does not contain, stop that task and report the conflict through the
completion evidence (as a blocker) — do not pick an interpretation and build
it. `/build` routes genuine behavior conflicts back through the pipeline.

For claimed reuse, apply `../../references/repository-precedent.md` §1's
"Verify claimed reuse" check before implementing the affected slice. Read the
method/job and relevant callees, including arguments or mode flags that alter
its behavior. Reuse current evidence; report mismatches rather than copying a
similar call whose semantics do not fit this task.

## Search Before You Add

Before you add a function, method, helper, constant or config value, search
the repository for one that already does the job. Search by name, by the
behavior, and by any literal value. Use LSP find-references when a language
server is enabled. When you change user-facing text, search for reworded
variants of it too, not only the exact string. Then:

- reuse what fits, or extend it when the change is small and in scope;
- use the form that sibling code uses for the same job;
- share one implementation when both callers enforce the same rule and must
  change together. Keep independently owned rules separate even if today's
  formulas coincide;
- read a value from its config key; do not copy the number.

Add a new one only when nothing fits, and report what you searched.

Use the owning module's term for a domain concept. When two modules give a
term different meanings, make the translation explicit where data crosses
between them. Name operations so callers can tell when they write or enqueue
work. For quantities that could be confused, include the unit or time window
in the name or type (for example, monthly impressions and lifetime impressions).

## Comments

Write a comment only for a reason the code cannot show, and check that the
reason is true of the code as written. Leave out ticket, review and finding
ids, history ("previously", "now", "changed to"), and text that restates the
code.

## Discover the Local Test Path

Before the first edit, identify the repository-defined focused and broader
verification commands from project rules, build files, test configuration,
neighboring tests, or CI. Prefer checked-in wrappers and repository scripts.
Never guess a generic command when the project defines one.

## Implement Thin Behavioral Slices

Work on the smallest complete observable behavior that advances the current
task. Do not accumulate unrelated production code before testing it.

Find the closest existing assertion. Reuse its failing case or extend it when it exercises the same contract. Build each slice test-first, as `test-driven-development` describes. It is
preloaded beside this skill: red, green, refactor, and for a bug, a failing
reproduction test before the fix.

## Batch Independent Operations

Issue independent read-only operations (file reads, greps, git inspection) in a
single turn; serialize only when one call needs another's output. Mutating
operations stay one per step and follow the TDD loop. Change source and test
files with Edit or Write, never a Bash heredoc, `sed -i` or a script: the
formatter hook below runs only on Edit and Write.

## Verify at the Right Cadence

During a slice, run the smallest test command that can change meaningfully from
the edit. Do not repeatedly run the entire suite after each small change.

Run broader verification early when the task changes shared or risky surfaces
such as migrations, configuration, shared modules, or public contracts.

At task completion:

- run every verification command required by the task packet;
- run the project's own linter and static analyser on the changed files when
  the project defines them (its scripts, CI, or config such as PHPStan,
  ESLint, ruff, clippy). Changed files include new files and new tests. Fix
  what the change introduced, and leave older errors in untouched code alone,
  reported as pre-existing;
- when the packet names a test-baseline JUnit file, write the same suite's
  JUnit output and compare by test identity with
  `~/.claude/skills/executor-development-discipline/scripts/junit-diff.py
  <baseline> <after>`. Report its result. Do not rerun the suite to re-parse
  text output;
- format with the project's formatter, never by hand against it. In Claude
  Code the `format-edited-file.sh` hook formats each edited file; where no
  hook runs (Codex), run the project's formatter on the changed files;
- if this is the last selected task in the workstream, also run the supplied
  workstream-level or full relevant verification;
- record exact commands and outcomes;
- report any required check that could not run and why.

Reconcile affected existing project docs with the implemented result under
`../../references/documentation-practices.md` §Project documentation. Verify
their references and command claims; report a required documentation update
outside the packet's scope to the orchestrator instead of expanding silently.

Match evidence to the promised outcome. A dispatch assertion proves enqueueing,
not job execution or its effect on the intended record. When that effect is in
scope, exercise the relevant job path with repository-supported test boundaries.
For a concurrency invariant, derive conflicting cases from the actual matching
rules, including alternate identities that can match the same entity; the
presence of a lock or one identical-input case is not proof of the whole claim.
Add focused checks for already-required behavior within the task. If adequate
verification needs an unresolved decision or unavailable capability, report the
gap and its limit instead of claiming completion or expanding scope silently.

Do not repeat an unchanged successful command without an intervening change or
new condition that could affect its result.

Before a hand break (a deliberate edit that must turn a test red), copy the
file to a scratch path. Restore it from that copy, never with
`git checkout -- <file>`, which also wipes your uncommitted work. Then confirm
that `git diff` shows only your intended change.

## Retry from Evidence

Never rerun an unchanged failing command merely hoping for a different result.
Every retry must follow at least one of:

- a relevant code or configuration change;
- a changed environmental condition;
- a new hypothesis derived from the failure evidence.

If no new evidence or materially different hypothesis exists — or the same
failure has survived three evidence-driven attempts — stop and report the
blocker instead of looping.

## Commit Atomic Increments

Commit a logical increment only when its intended behavior works, its required
focused verification passes (apply `../../commands/build.md` §Existing static-analysis failures
for a documented baseline), and the tree is in a valid state. Use meaningful
messages that explain the change and follow the repository's commit convention,
and end each message with the `Refs: <TICKET>` trailer, plus `Task: T###` when
the commit belongs to a plan task (§Ticket trailers below).
A review fix or verify fix names its finding or REQ ids there. Any other
unplanned commit has no `Task:`.

Inspect recent commits (`git log -10 --oneline`) before the first message. If
there is no clear convention, use Conventional Commits:
`<type>[scope]: <description>`, with `feat!:` or a `BREAKING CHANGE:` footer
for a breaking change.

### Ticket trailers

When the work belongs to a ticket, end the message with git trailers, whatever
the subject convention is:

```text
Rank the most-relevant feed by score

Refs: LD-442
Task: T002
```

- `Refs:` — the ticket key. One trailer per ticket, or comma-separated keys.
- `Task:` — the plan task id (`T###`), when the commit implements a planned
  task. A review fix or verify fix names the ids from its packet
  (`Task: CODE-2, SEC-1`, `Task: REQ-017`). Omit it for other unplanned
  commits.

Trailers go in the last paragraph, `Key: value`, with no blank line between
them. Git parses them (`git log --format='%(trailers:key=Refs,valueonly)'`),
so tools find a ticket's commits exactly. If the repository already uses a
ticket trailer under another key, use that key alongside `Refs:`. For
`executor` and `test-engineer`, the `require-commit-trailers.sh` hook denies a
commit whose new message has no `Refs:` trailer.

Invocation through `/build` authorizes these scoped local commits for the
approved task unless the user explicitly requests an uncommitted result;
preserve and report that override. Local tags (release or commit tagging) are
allowed. It does not authorize push, deploy, release, protected-branch mutation,
history rewriting, or unrelated changes.

Apply the staged-diff and commit-content checks in `../../AGENTS.md` §3.
Report directly required neighboring changes as scope expansion through the
executor's output contract.

## Check Your Diff Before Handoff

Before the commit that completes the task, read your whole task diff and check
it against:

- the "Important" and "Always check" lists of the project's `REVIEW.md`, when
  the packet has one;
- the project and module rules the packet names;
- §Search Before You Add and §Comments;
- each new or renamed test name: it claims only what its assertions check.
  A name that covers several routes or cases has an exact assertion for each.

Fix what you find, then run the focused verification again.

## Completion Evidence

Before reporting a task complete, provide evidence for:

- behavioral slices implemented;
- tests added or changed;
- each new function, method, constant or config value, with the existing code
  you searched for it;
- the diff check: the lists you checked against, and what you fixed;
- required focused and workstream verification;
- commits created — the commit that completes the task also changes that
  task's `Status:` line in the todo from `Pending` to `Done` (nothing else in
  the todo), so `/build` can resume from committed progress;
- final working-tree state;
- when the packet has a `Change-surface search`: the search rerun on the final
  tree, with every hit either changed by this task or listed as unchanged with
  its reason — a hit nobody accounted for is an unfinished task;
- acceptance criteria that depend on a real browser (rendering, browser APIs,
  navigation, console, network): do not claim them, and do not offer component
  tests in their place. List each as `Needs real-browser check`; `/test` runs it;
- checks not run, scope expansions, untouched observations, and blockers
  (including any task-packet conflict reported under The Task Packet Is the
  Contract).

Evidence is the result of an executed check, not confidence that the change
should work.
