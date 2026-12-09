# Executor effort stays high, measured against medium

**Context.** The 2026-12-09 harness audit (finding F1) asked whether the
Sonnet 5.5 personas need effort `high`. The owner had raised it from `medium`
after medium wrote less practical code, and would switch back if medium now
did as well for fewer tokens. `tools/evals/executor/run.py` measured it
(2026-12-09, harness `f58071e`):

- Tasks: planned tasks that shipped in Leadbuster since 2026-09-19. Each runs
  in a fresh copy of the repository at the task's parent commit, with the
  real `executor` and its packet. 29 of 45 candidates passed the self-test,
  which checks that the hidden tests fail before the real change and pass
  after it.
- Correctness: the real commits' tests, hidden from the executor.
- Quality: Opus compares the two diffs blind, twice per pair with the order
  swapped. It sees the task, the shipped change as a reference, and the
  repository. It lists defects by severity and scores four axes from 1 to 5.
- One trial per task and arm. The owner stopped the run after 43 trials,
  once the result was clear. LD-574-T020 is excluded: its packet predated
  later spec amendments, and both arms correctly reported a blocker.

| | high | medium |
|---|---|---|
| Hidden tests all pass | 12 of 20 trials | 8 of 21 trials |
| Same task, only this arm passes | 4 tasks | 0 tasks |
| Broke a test that passed before | 0 | 1 |
| Blind judge prefers (13 pairs) | 10 | 0 (3 ties) |
| Correctness / practicality | 4.67 / 4.42 | 3.96 / 3.67 |
| Tests / maintainability | 4.62 / 4.21 | 3.29 / 3.62 |
| Important defects per judgment | 0.21 | 1.42 |
| Critical defects per judgment | 0.00 | 0.12 |
| Sonnet output tokens per trial | 34.0k | 18.5k |
| Cost per trial (dispatcher included) | $2.18 | $1.14 |
| Minutes per trial | 9.8 | 5.2 |

**Decision.**
- `executor` keeps `effort: high`.
- `modelSettings.claude-sonnet-5-5.effortLevel` stays `high`.

**Rejected.**
- Medium for the executor: it halves tokens and time, but it lost every
  split task and every decided blind pair. Its tests scored lowest of all
  axes. A failed task costs a retry, a review finding or the owner's time,
  which is more than $1 and 5 minutes.

**Cost.** About $1 and 5 minutes more per executor task. The result rests on
one trial per task, so a single pair can be noise. The direction held on
every measure. The test-engineer, figma personas and repo-recon were not
measured; they keep their current effort.
