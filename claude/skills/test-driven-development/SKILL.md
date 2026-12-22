---
name: test-driven-development
description: Drives development with tests. Use when implementing any logic, fixing any bug, or changing any behavior. Use when you need to prove that code works, when a bug report arrives, or when you're about to modify existing functionality.
---

# Test-Driven Development (TDD)

## The Rule

Before changing behavior, observe a test fail for the intended reason.
Re-derive behavioral code written before its test from the failing test.
Validate nonbehavioral changes to documentation, static content or
configuration with the appropriate project check.

## Discover the Stack First

The TDD cycle is universal; the commands are not. Before writing the first test, discover how *this* repository tests, and use its commands for every RED, GREEN, and verification step:

- **Language and build system** — `package.json`, `composer.json`, `pom.xml`/`build.gradle`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `Gemfile`, a `Makefile`
- **Checked-in wrappers** — prefer `./gradlew`, `./mvnw`, `make test`, or a repo script over globally installed tools
- **Test framework and configuration** — and how it runs a single focused test vs the full suite
- **Existing conventions** — where tests live, how files are named, what patterns neighboring tests follow
- **Documented commands** — README, CONTRIBUTING, and CI workflows show the commands that actually gate merges

Run the repository's focused-test command during the loop and its full-suite command before completion. Never assume a default like `npm test` — a Gradle, Cargo, or pytest project has its own equivalent.

The examples below use TypeScript for illustration; the workflow is identical in any language once you've discovered the project's own tooling.

## The TDD Cycle - Red-Green-Refactor

Run the cycle once per distinct behavior.

When changing legacy code, check what callers rely on. If that behavior is
unclear and existing tests leave it exposed, capture it at the nearest public
interface before editing. For a known bug, reproduce the desired outcome in
a failing test.

If a dependency makes the legacy behavior hard to observe, consult the
[legacy-code seam guidance](https://github.com/ciembor/agent-rules-books/blob/main/working-effectively-with-legacy-code/working-effectively-with-legacy-code.md#seam-rules)
to find the smallest place to observe it.

### Step 1: RED — Write a Failing Test

Write the test first. Run it. It must fail. For new behavior, the test must fail for the expected reason before
implementation. If it passes immediately, determine whether the behavior
already exists or the test does not exercise the intended change.

For a calculated result, take the expected value from an independent worked
example, trusted fixture, or requirement. A test that repeats the production
formula can pass with the same mistake on both sides.

```typescript
// RED: This test fails because createTask doesn't exist yet
describe('TaskService', () => {
  it('creates a task with title and default status', async () => {
    const task = await taskService.createTask({ title: 'Buy groceries' });

    expect(task.id).toBeDefined();
    expect(task.title).toBe('Buy groceries');
    expect(task.status).toBe('pending');
    expect(task.createdAt).toBeInstanceOf(Date);
  });
});
```

### Step 2: GREEN — Make It Pass

Write the minimum code to make the test pass. Don't over-engineer:

```typescript
// GREEN: Minimal implementation
export async function createTask(input: { title: string }): Promise<Task> {
  const task = {
    id: generateId(),
    title: input.title,
    status: 'pending' as const,
    createdAt: new Date(),
  };
  await db.tasks.insert(task);
  return task;
}
```

**Test fails?** Inside the TDD loop, fix the code, not the test you just wrote. When an existing test and the code disagree, decide which side is right before you change either. If you cannot tell, leave the test failing and ask the owner. Never change an assertion only because it now matches the code.

**Other tests fail?** Fix those your change broke; report unrelated ones.

### Step 3: REFACTOR — Clean Up

With tests green, improve the code without changing behavior:

- Extract shared logic
- Improve naming
- Remove duplication
- Optimize if necessary

Run tests after every refactor step to confirm nothing broke.

## The Prove-It Pattern (Bug Fixes)

Reproduce the reported failure through its entry point. Record the pre-fix
failure, implement the smallest repair, and show the same check passing.
Run the regression checks required by the project and task. For standalone
bug fixes, run the project’s full regression suite. In `/build`, use
`executor-development-discipline` §Verify at the Right Cadence.

## Choosing the Test Level

Prefer the lowest test level that proves the behavior with sufficient
confidence:

```
Is it pure logic with no side effects?
  → Unit test

Does it cross a boundary (API, database, file system)?
  → Integration test

Is it a critical user flow that must work end-to-end?
  → E2E test — limit these to critical paths
```

When the project has an e2e or smoke suite, write tests in it the same way you
write unit, feature and integration tests. These tests come in addition to the
lower-level tests, never in place of them:

- A change that adds or alters a user-visible flow gets a new or updated e2e test
  for that flow. The "critical paths" limit above does not apply.
- A change that adds or alters an entrypoint (route, page, command, job) gets a
  new or updated smoke test for it.
- Write each one red-green like any other test, and run it with the suite's own
  command.

When the project or its framework guidance sets the test level, follow it. For example, a Laravel project writes feature tests first and unit tests only for logic that does not use the framework. Do the same for naming, assertion style and test data: the project and framework guidance (e.g. a Laravel project's `testing-best-practices` skill) wins over the generic advice here.

**The Beyonce Rule:** If you liked it, you should have put a test on it. Infrastructure changes, refactoring, and migrations are not responsible for catching your bugs — your tests are. If a change breaks your code and you didn't have a test for it, that's on you.

## Good Tests

| Quality | Good | Bad |
|---------|------|-----|
| **Minimal** | One thing. "and" in name? Split it. | `test('validates email and domain and whitespace')` |
| **Clear** | Name describes behavior | `test('test1')` |
| **Shows intent** | Demonstrates desired API | Obscures what code should do |

## Writing Good Tests

Name the expected behavior. Arrange concrete inputs, act through the public
interface, then assert the observable result. Group assertions that describe
one outcome. Prefer explicit setup when sharing it would obscure the case.
Use real dependencies where practical, then fakes, stubs and boundary mocks.
Keep real the boundary whose behavior the test claims to prove.

## Cover distinct behaviors and risks

Search the existing tests first. Use an existing failing test for RED or extend the
nearest behavior test. The same case can cover several requirements and internal
branches. Select distinct outcomes and meaningful risk boundaries from these examples
(see `../../references/testing-patterns.md`):

- each validation rule, with values just inside and just outside the limit (`max 255`: 255 passes, 256 fails; `>` vs `>=`);
- each authorization and tenant rule: an anonymous user, a user without the role, a user of another tenant, and an allowed user as the control;
- not found, empty, null and malformed input;
- each early return, skip and fallback branch;
- each exception path and each failure of an external call (error status, timeout, lock timeout);
- for UI code: loading, empty, error, disabled and stale-response states, and each rule of a multi-rule validator on its own.

### Make Each Case Discriminating

A case must fail when its branch is removed. Check that the input does not satisfy another rule too: ids that are equal by chance, two inputs with the same hash, a row inserted in the order that makes a loop a no-op, or a value that passes two thresholds at once.

### Assert the Effect

A status code, "a redirect happened", "not null", "is an array" or "some job was queued" alone proves almost nothing. Assert what the action changed: the stored row, the response field, the redirect target, the error key, the message and its recipient. A negative assertion ("X was not sent") needs a control that shows the wrong behaviour would produce X.

### Never Encode a Known Defect

A test that asserts a leak, data loss or wrong status as the expected result goes green on the defect and red on the fix. A permanently skipped test is not coverage. Test the correct behaviour; if the owner has not decided what correct is, ask.

### Independent of Order, Date and Time Zone

Each test passes alone and in any order. Freeze time when the code compares with now or a window. Give dates with an explicit offset. A fixed date inside a "last N months" window is a time bomb.

### Prove the Test Can Fail

Break the code the test covers and run the test. It must go red. Use mutation testing where the project has it. For an architecture rule, add a probe that breaks the rule. In a shell test under `set -e`, a command that starts with `!` can never fail the script.

## Test Anti-Patterns to Avoid

| Anti-Pattern | Problem | Fix |
|---|---|---|
| Testing implementation details | Tests break when refactoring even if behavior is unchanged | Test inputs and outputs, not internal structure |
| Flaky tests (timing, order-dependent) | Erode trust in the test suite | Use deterministic assertions, isolate test state |
| Testing framework code | Wastes time testing third-party behavior | Only test YOUR code |
| Snapshot abuse | Large snapshots nobody reviews, break on any change | Use snapshots sparingly and review every change |
| No test isolation | Tests pass individually but fail together | Each test sets up and tears down its own state |
| Mocking everything | Tests pass but production breaks | Prefer real implementations > fakes > stubs > mocks. Mock only at boundaries where real deps are slow or non-deterministic |
| Happy-path-only test file | Passes while every rejection, limit and error branch is broken | Cover distinct observable failure modes |
| Weak assertion (status only, not-null, count only) | Passes on wrong data | Assert the stored or returned values and the side effects |
| Tautology or mirror of the code | Asserts the setup or re-declares the implementation's calls | Assert observable outcomes through the public entry point |
| Test that asserts a known defect | Green on the bug, red on the fix | Test the correct behaviour; ask the owner when unsure |
| Coincidental input | Equal ids or hash collisions hide the branch under test | Choose inputs that only the intended branch satisfies |

## Writing the Reproduction Test Independently

Write and run the reproduction test from the bug report before you read the
code you suspect. The test then encodes the reported behavior, not the fix you
have in mind.

## See Also

For JavaScript/TypeScript testing patterns illustrating these principles — Jest, React Testing Library, Supertest, Playwright — see `../../references/testing-patterns.md`. The principles transfer to any ecosystem; the syntax and tools there are JS/TS-specific.

## Red Flags

Process flags — these mean **delete the untested behavioral production code
and restart with TDD**:

- Writing behavioral code without a prior failing test
- "Keep as reference" or "adapt existing code"
- "Already spent X hours, deleting is wasteful"
- "TDD is dogmatic, I'm being pragmatic"
- "This is different because..."

Quality flags — these mean **fix the named problem in place** (the delete rule
does not apply to them):

- Reaching for a default test command (`npm test`) without checking what this repository actually uses → discover the stack
- Tests that pass on the first run → verify per Step 1: does the behavior already exist, or does the test not exercise the change?
- "All tests pass" but no tests were actually run → run them
- Bug fixes without reproduction tests → write the reproduction test now, confirm it fails on the pre-fix code
- Tests that test framework behavior instead of application behavior → retarget to your code
- Test names that don't describe the expected behavior → rename
- Skipping or disabling tests to make the suite pass → unskip and fix

## Verification

After completing any implementation:

- [ ] Every new behavior has a corresponding test
- [ ] The regression checks required by the project and task passed. Standalone implementations follow the suite rule in AGENTS.md §4; executors follow the build verification cadence.
- [ ] Bug fixes include a reproduction test that failed before the fix
- [ ] Test names describe the behavior being verified
- [ ] No tests were skipped or disabled
- [ ] Coverage hasn't decreased (if tracked)
- [ ] The change introduces no new errors or warnings in test/build output (pre-existing ones unrelated to the change are reported, not silently fixed — that's scope expansion)
- [ ] Test doubles follow the preference order (real > fake > stub > mock); mocks appear only at boundaries that are slow, non-deterministic, or side-effecting
- [ ] Edge cases and errors covered: each affected behavior or material failure has discriminating evidence
- [ ] Each new test was seen failing against broken code

**Note:** Run each test command after a change that could affect the result. After a clean run, don't repeat the same command unless the code has changed since — re-running on unchanged code adds no confidence.
