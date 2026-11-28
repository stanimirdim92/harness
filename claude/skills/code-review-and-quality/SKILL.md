---
name: code-review-and-quality
description: Conducts multi-axis code review across correctness, readability, architecture, security, and performance. Use before merging any PR or change, after completing a feature or bug fix, or when evaluating code written by yourself, another agent, or a human. Trigger with a PR URL, diff, or file path, on phrases like "review this before I merge", "is this code safe?", or when checking for N+1 queries, injection risks, missing edge cases, error handling gaps, or structural/architectural problems.
argument-hint: "<PR URL, diff, or file path>"
---

# Code Review and Quality

## Overview

Multi-dimensional code review with quality gates. Every change gets reviewed before merge — no exceptions. Review covers five axes: correctness, readability, architecture, security, and performance.

**The approval standard:** Approve a change when it definitely improves overall code health, even if it isn't perfect. Perfect code doesn't exist — the goal is continuous improvement. Don't block a change because it isn't exactly how you would have written it. If it improves the codebase and follows the project's conventions, approve it.

**The finding standard:** Finding and filtering are separate steps. At the finding stage, record every issue you discover, including ones you are uncertain about or consider low-severity — do not pre-filter for importance or confidence. It is better to surface a finding that gets labeled ADVISORY (or declined by the author) than to silently drop a real bug. The only things you may omit entirely are pure style or naming preferences already enforced by a formatter or explicitly covered by the style guide. Severity labels, confidence, and ordering — not omission — are how the review stays readable.

## Usage

Invoke `code-review-and-quality` with a PR URL, diff, or file path. If none is
provided, ask what to review before proceeding.



## If Connectors Are Available

- **Source control connected:** pull the PR diff automatically from the URL; check CI status and test results before reviewing.
- **Project tracker connected:** verify the change addresses the linked ticket's stated requirements; link findings back to tickets.
- **Knowledge base connected:** check the change against team coding standards and style guides before applying generic conventions.

If none of these are connected, work standalone from whatever diff, PR URL, or file path was provided — all five axes below still apply.

## The Five-Axis Review

Every review evaluates code across these dimensions:

### 1. Correctness

Does the code do what it claims to do?

- Does it match the spec or task requirements?
- Are edge cases handled (null, empty, boundary values, overflow)?
- Are error paths handled (not just the happy path)? Is error handling and propagation correct?
- Does it pass all tests? Are the tests actually testing behavior, not implementation details?
- Are there off-by-one errors, race conditions, or state inconsistencies?
- Is type safety maintained, or are gratuitous casts/`any` papering over a real issue?

### 2. Readability & Simplicity

Can another engineer (or agent) understand this code without the author explaining it?

- Are names descriptive and consistent with project conventions? (No `temp`, `data`, `result` without context)
- Is the control flow straightforward (avoid nested ternaries, deep callbacks)?
- Is the code organized logically (related code grouped, clear module/single-responsibility boundaries)?
- Are there any "clever" tricks that should be simplified?
- **Could this be done in fewer lines?** (1000 lines where 100 suffice is a failure)
- **Are abstractions earning their complexity?** (Don't generalize until the third use case)
- Would comments help clarify non-obvious intent? (But don't comment obvious code, and check for missing documentation on genuinely non-obvious logic.)
- Are there dead code artifacts: no-op variables (`_unused`), backwards-compat shims, or `// removed` comments?
- **Is a new conditional bolted onto an unrelated flow?** That's a design smell, not a nit — push the logic into its own helper, state, or policy instead of tangling an existing path.
- **Do repeated conditionals on the same shape appear?** They signal a missing model or dispatcher. A "temporary" branch is usually permanent debt.

### 3. Architecture

Does the change fit the system's design?

- Does it follow existing patterns or introduce a new one? If new, is it justified?
- Does it maintain clean module boundaries? Are dependencies flowing in the right direction (no circular dependencies)?
- Is there code duplication that should be shared?
- Is the abstraction level appropriate (not over-engineered, not too coupled)?
- **Does this refactor reduce complexity or just relocate it?** Count the concepts a reader must hold to follow the change. If a "cleaner" version leaves that count unchanged, it isn't cleaner — prefer the restructuring that makes whole branches, modes, or layers disappear over one that re-centralizes the same logic. Prefer deleting an abstraction to polishing it.
- **Is feature-specific logic leaking into a shared or general-purpose module?** Keep logic in its owning layer, reuse the existing canonical helper instead of a near-duplicate, and don't normalize architectural drift.
- **Are type boundaries explicit?** Question gratuitous `any`/`unknown`/optional/casts and silent fallbacks that paper over an unclear invariant — making the boundary explicit often makes the surrounding control flow simpler.

### 4. Security

Check the changed code for security issues in every review. Consult the relevant
section of [security-and-hardening](../security-and-hardening/SKILL.md) when a
changed boundary needs deeper analysis.

- Injection: are SQL queries parameterized (no string concatenation)? Are outputs encoded to prevent XSS? CSRF protections in place?
- Authentication and authorization: are checks present where needed?
- Secrets: kept out of code, logs, and version control?
- Insecure deserialization, path traversal, SSRF?
- Is user input validated and sanitized?
- Is data from external sources (APIs, logs, user content, config files) treated as untrusted and validated at system boundaries before use in logic or rendering?
- Are dependencies from trusted sources with no known vulnerabilities? (`npm audit` or equivalent)

### 5. Performance

Does the change introduce performance problems?

- Any N+1 query patterns?
- Unnecessary memory allocations or large objects created in hot paths?
- Algorithmic complexity (O(n²) or worse in hot paths)?
- Missing database indexes, missing pagination on list endpoints?
- Unbounded loops, unconstrained data fetching, or resource leaks?
- Any synchronous operations that should be async? Unnecessary re-renders in UI components?

## Structure and change size

Trace a structural concern to its caller and propose the simplest change that
preserves the contract. Look for duplicated dispatch, misplaced ownership,
unnecessary wrappers, and abstractions that move complexity between files.
Consider splitting independently reviewable behaviors or separating a refactor
from a feature. Judge large deletions and mechanical changes by their risk.
Check that the change description explains intent, behavior and rationale.

## Review Process

### Step 1: Understand the Context

Before looking at code, understand the intent:

```
- What is this change trying to accomplish?
- What spec or task does it implement?
- What is the expected behavior change?
```

### Step 2: Review the Tests First

Tests reveal intent and coverage:

```
- Do tests exist for the change?
- Do they test behavior (not implementation details)?
- Are edge cases covered?
- Do tests have descriptive names?
- Would the tests catch a regression if the code changed?
- Did the change make passing easier: a test deleted or skipped, an assertion
  removed, a suppression or checker setting added, a stub left in?
```

`scripts/weakened-tests.py --base <ref>` lists those moves in the diff
(`--worktree` adds uncommitted and untracked files). Exit 1 means it found
some; each one needs a reason or a finding. Exit 2 means it could not run.

For mutation evidence, use the verifier’s recorded result and its observable
consequence. Report a surviving mutation as a test gap when it changes required
behavior that the existing checks miss.

### Step 3: Review the Implementation

Trace each changed behavior through its callers using the five axes above.
Record the file, consequence and smallest repair for each distinct finding.

### Step 4: Label Every Finding

Apply [the shared disposition and scope rules](../../references/findings.md).
State the failure scenario for a required repair and the evidence needed to
settle a suspected defect. Report every distinct in-scope advisory.

### Output Contract

Every finding includes a stable id (`CODE-1`, `CODE-2`, ...), disposition,
confidence (high/medium/low), file/location, evidence, and concrete
recommendation. BLOCKER and REQUIRED findings must explain the required
correction rather than merely naming a problem.

Report:

- review scope and one-line goal;
- **Recommendation: APPROVE | REQUEST CHANGES**;
- BLOCKER findings;
- REQUIRED findings;
- ADVISORY findings;
- specific strengths worth preserving;
- verification story: tests inspected or run, build evidence, manual/runtime
  checks, and anything not verified.

Use **REQUEST CHANGES** while any BLOCKER or REQUIRED finding is unresolved;
otherwise use **APPROVE**. This is a code-review recommendation, not a release
verdict.

For a standalone review, use the output contract above. In `/review`, the
primary reviewer applies the five axes within its assigned packet and uses the
agent's output template. The packet controls scope, including repair checks and
gap sweeps. Use the project's findings rules for disposition.

**Lead with what matters — by ordering, never by omission.** Within each
severity section, order findings by leverage: correctness and security first,
then structural regressions and missed simplifications, then everything else.
The severity sections already keep a real issue from being buried under
ADVISORY findings; a structural problem leads its section, and the ten nits still
appear — as ADVISORY findings, after it.

### Step 5: Verify the Verification

Check the author's verification story:

```
- What tests were run?
- Did the build pass?
- Was the change tested manually?
- Are there screenshots for UI changes?
- Is there a before/after comparison?
```

## Dead code and disagreements

Check references, dynamic entry points and public contracts before proposing
removal. State the evidence and any compatibility uncertainty. Resolve disputed
findings against the code, project rules and observed behavior. Label estimates
as estimates and record the owner’s disposition.

## Dependency Discipline

Part of code review is dependency review:

**Before adding any dependency:**
1. Does the existing stack solve this? (Often it does.)
2. How large is the dependency? (Check bundle impact.)
3. Is it actively maintained? (Check last commit, open issues.)
4. Does it have known vulnerabilities? (`npm audit`)
5. What's the license? (Must be compatible with the project.)

**Rule:** Prefer standard library and existing utilities over new dependencies. Every dependency is a liability.

**Upgrading an existing dependency** is a code change like any other, and the riskiest upgrades are the ones merged in bulk with a message like "bump deps." Review them with the same discipline:

1. **Read the changelog, not just the version number.** Semver is a promise the maintainer may not have kept — a "patch" can carry a behavioral change. For a major bump, read the migration notes and find what breaks.
2. **One dependency per change.** Upgrade and merge them individually (or in small related groups). When a bulk bump breaks the build, you've lost which package did it; a single-package change makes the cause obvious and the revert clean.
3. **Let the tests decide.** The upgrade is verified by a green suite before *and* after, not by "it installed." If coverage around the dependency's behavior is thin, that gap is the real finding — add a test first.
4. **Mind the transitive graph.** Most installed packages are ones nobody chose directly. Review the lockfile diff, not just `package.json`; a single direct bump can pull in dozens of indirect changes.
5. **Keep the lockfile honest.** Commit it, review its diff, and never hand-edit it. The lockfile is the thing that actually pins what ships.

For triaging `npm|yarn audit` findings and supply-chain risk (typosquatting, compromised maintainers), follow the `security-and-hardening` skill — this section covers the upgrade *workflow*, that one covers the security verdict.

## Completion

Return the verdict, actionable findings and verification story using the output
contract above. State which checks ran and which claims remain unverified.
In the pipeline, the reviewer recommends and `/release` resolves the findings.
For security-specific review evidence consult `../../references/security-checklist.md`.
