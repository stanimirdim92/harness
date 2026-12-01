# Compaction window raised to 500k

**Decision.** `CLAUDE_CODE_AUTO_COMPACT_WINDOW` and `autoCompactWindow` are
`500000` in `claude/settings.json` (owner's call, 2026-12-01). This reverses
the window in [0129](0129-compaction-window-400k.md). The main session stays
on `opus[1m]`, and the variable still applies to every subagent.

The two settings disagreed before this decision: the variable held `400000`
and `autoCompactWindow` held `500000`. Nobody checked which one Claude Code
obeyed. The owner chose `500000` for both.

**Rejected — *400k for both (0129).*** The owner chose the higher value.

**Cost.** Each request near the top of the window carries up to 500k tokens.
0129 rejected 500k for that reason. No measurement supports either value.

**Revisit if.** The token cost per request rises more than the compaction
savings, or a session loses earlier context after a compaction.
