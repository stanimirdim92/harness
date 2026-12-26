# Sessions work directly on small jobs and give fewer progress updates

**Decision.** Three text changes follow Anthropic's prompt audit guide for
Opus 5.6 (owner's approval, 2026-12-26).

- `claude/AGENTS.md` "Agent orchestration" says when to delegate: independent
  pieces that are large enough to repay an agent's start-up reading. A session
  works directly when a few tool calls will do, and checks its own work itself.
  An agent that a command or skill names is still dispatched, so `/build`,
  `/test` and `/review` do not change.
- `claude/AGENTS.md` "Session and context" asks for a progress update in three
  cases: before a long wait, on a failure, and when the approach changes. The
  old rule asked for one at each phase. The Concise output style asks for no
  narration, so the two rules disagreed.
- The bundled `web-design-guidelines` rules no longer say "sacrifice grammar
  for brevity". Opus 5.6 follows that phrase literally, and its text gets hard
  to read.

This reverses the part of
[0066](0066-opus-5-5-effort-and-early-stop-continuations.md) that kept phase
announcements.

**Rejected — *a limit on parallel agents*.**
`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` stays unset (owner, 2026-12-26).

**Rejected — *Anthropic's extra prompt lines for Opus 5.6*.** The guide says
that Claude Code does not need them.

**Not measured.** No gate case or side-by-side comparison ran on this text.

**Revisit if.** A session does large independent work alone, or the owner
cannot tell what a long run is doing.
