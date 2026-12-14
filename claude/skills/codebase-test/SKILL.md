---
name: codebase-test
description: Audit the project's automated tests for whether they catch real regressions, prove it with hand-made breaks and mutation, and rank the fixes. Runs only when the user types /codebase-test.
disable-model-invocation: true
argument-hint: "[optional focus]"
---

Act as a principal test engineer. Find out whether this project's tests catch
a serious regression, and where a defect ships with every test green. A test
that goes red on a real defect is evidence. Test count and line coverage are
not.

Judge cases, assertions and mocks against `../test-driven-development/SKILL.md`
("Cover distinct behaviors and risks" and the anti-pattern table). Run every
break and mutant by the rules of `../../agents/test-engineer.md` §6.

## 1. Inventory

- List the unit, integration, end-to-end and contract suites, the runner
  configuration, and the command and CI job that runs each.
- Map test files to modules and features.
- List skipped, disabled and placeholder tests.
- Confirm the tests load the real implementation, not a copy, a stub or a
  stale build.
- Name the important workflows with no meaningful test.

## 2. Misleading tests

Find tests that:

- assert a value their own mock returned;
- compute the expected value with the implementation's logic;
- assert only a status, not-null, a count, or that the call did not throw;
- pass without reaching the branch they name;
- hold snapshots that were updated without review.

## 3. Mocking and isolation

Find:

- business logic mocked instead of exercised;
- a database stand-in that behaves differently from the real one
  (transactions, constraints, ordering, SQL functions such as `NOW()`);
- external-service mocks that only ever succeed;
- fixtures unlike valid application records;
- tests that depend on order, date, time zone or state another test left.

## 4. Prove regression detection

Work in a disposable worktree with its own test database. Touch only test
data. For each critical workflow, break the code and run the tests that should
catch it:

- make a critical calculation return a wrong result;
- remove a required validation;
- make an external dependency fail or time out;
- return an unexpected value from a data source;
- reverse an important condition;
- feed empty, invalid and boundary input.

Run at least one complete user journey through the real layers. Record each
break as killed, survived or ERROR. Before you call a survivor a gap, confirm
the break took effect. Where the project has a mutation tool, run it on the
critical classes. Restore every file and confirm `git diff --quiet` before you
report.

## 5. Strategy

Recommend:

- the critical behaviours that need stronger assertions;
- the integration tests to add;
- realistic negative and boundary cases;
- targets for mutation testing;
- isolation and repeatability fixes;
- which suites block a merge and which block a release;
- a minimal regression suite for each critical workflow.

## Report

1. Test suite inventory.
2. Test-to-feature coverage map.
3. Weak, misleading and ineffective tests.
4. Mocking and isolation problems.
5. Missing regression scenarios.
6. Break and mutation results. Report only runs whose output you have; mark
   the rest "proposed, not run".
7. Exact test improvements, ranked by business impact.

For each weak test, name the real defect that escapes it and show the stronger
assertion that catches it. A fix makes the assertion match the correct
behaviour. When correct behaviour is unclear, ask the owner.

Leave the repository as you found it: the report proposes the changes.

$ARGUMENTS
