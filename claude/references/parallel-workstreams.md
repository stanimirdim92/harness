# When build workstreams can run together

Build sequentially unless the owner requests parallel workstreams for this run.
For each proposed pair, establish all three conditions before dispatch:

1. **Ready tasks.** Dependencies and checkpoints are satisfied. The plan fixes
   any shared contract, and the planned edits do not overlap.
2. **Separate writers.** Request `isolation: worktree` for each writer and
   verify its returned checkout. Keep implementation state independent.
3. **Isolated verification.** Identify the mutable resources each check uses,
   including databases, queues, caches, indexes and ports. Use separate
   instances or defer the conflicting check to serial integration. A check
   required before another task can start must pass before that task starts.

For example, two Laravel worktrees can point at the same test database.
If both suites migrate or truncate it, queue them or give each its own database.
Separate Git paths alone establish only file isolation.

Queue workstreams whose independence or runtime isolation is unknown. Reduce
concurrency near the session rate limit. Integrate in dependency order and run
the required integrated checks. Report which workstreams ran together, their
count, how their checks were isolated or deferred, and any isolation lapse.
