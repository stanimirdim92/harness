# Ticket worktrees

## Start or resume

Use one checkout per ticket. Before starting a new ticket branch, update the
intended base and confirm its HEAD. Reopening a ticket preserves its branch
tip. Check the branch and its commits before treating a reopened checkout as fresh.

| Client | Ticket checkout |
| --- | --- |
| Claude Code | Run `claude --worktree <ticket>`. This harness sets `worktree.baseRef` to `head`. Keep managed checkouts in the project's gitignored `.claude/worktrees/` for Claude's include and cleanup support. |
| Codex CLI | Run `codex-worktree <ticket>`. It uses `.codex/worktrees/<ticket>` and branch `codex/<ticket>`, reuses an existing ticket branch, and retains the checkout after exit. |
| Codex desktop | Choose Worktree in a new chat and attach a branch before dispatching writers. |

Start another ticket in a new session while an agent you dispatched still runs
here. `EnterWorktree` moves the whole session, and that agent's shell commands
then fail until you switch back.

Sequential executors use the ticket checkout. Concurrent writers need separate
checkouts under [parallel workstreams](parallel-workstreams.md). The verifier
uses its own checkout of the candidate commit. A reviewer needs independent
context; read-only review alone does not require another checkout.

## Prepare the checkout

- Use a project-root `.worktreeinclude` for required ignored files. The Codex
  launcher preserves existing files and skips source symlinks. A Claude
  `WorktreeCreate` hook owns copying when configured.
- Before building, testing or linting, check the dependencies that command
  needs. Keep dependency directories local to each checkout. Spec and plan can
  inspect source without installing runtime dependencies.
- Check the actual branch and checkout before writing. The dispatch guard
  rejects the main checkout's default branch, detached HEAD, unverifiable Git
  state and failed infrastructure checks. Session-start warnings are advisory.
  Follow [build readiness](../commands/build.md) for the project’s
  `bin/worktree-doctor.sh --infrastructure` result and any approved override.

## Share a checkout with another session

Before a merge, a commit or an app start, run `git status --short` as its own
call and read the result before the next command. When it lists changes that
neither this session nor its agents made, another session may be working here:
stop, name the files and ask the owner. Files in `docs/tickets/<TICKET>/` of this checkout's
own ticket are exempt, because rulings wait there uncommitted between stages
([ticket ledger](ticket-ledger.md)). A clean status does not prove that no
other session is running.

## Claude shell commands

Use literal absolute paths for guarded commands. Resolve the home directory
once and expand both `~` and `$HOME` in harness examples. Use Write or Edit
for file changes. Run Git commands separately. For a multiline commit message,
write the message to a file, then run `git commit -F <file>`.

- Write a long payload to a file with Write, then pass the file to the
  script. The guard reads heredoc text too: text that only names `git show`
  is refused.
- Commit in another repository, such as the harness, from a session or
  subagent started in that repository. Git commands aimed at another
  repository are refused here.

## Remove a checkout

Inspect its status and preserve pending work first. Use `git worktree remove`
to release a checkout and its branch registration. Use `git worktree add`
directly for an existing branch or a location outside the managed directory.
