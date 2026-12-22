# Compaction window lowered to 400k

**Decision.** `CLAUDE_CODE_AUTO_COMPACT_WINDOW` and `autoCompactWindow` are
`400000` in `claude/settings.json` (owner's call, 2026-12-22). This reverses
0160 (deleted, text in git at `77ac561`). The variable applies to every
subagent, and the setting covers the main session. Both hold one value, so
the two cannot disagree.

The models allow this window. On 2026-12-22, `claude -p` on Claude Code
2.1.352 reported a context window of 1,000,000 tokens for `claude-opus-5-6`,
`claude-sonnet-5-6` and the `opus` alias.

**Rejected — *500k for both (0160).*** The owner chose the lower value.
Each request near the top of a 500k window carries up to 100k more tokens.
No measurement supports either value.

**Revisit if.** A session loses context it still needs after a compaction, or
a measurement on real tickets favours another value.
