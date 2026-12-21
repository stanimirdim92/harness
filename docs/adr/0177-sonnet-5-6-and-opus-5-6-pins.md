# Sonnet 5.6 and Opus 5.6 replace the 5.5 pins

**Context.** Anthropic released Claude Opus 5.6 and Sonnet 5.6 on
2026-12-21. The announcement gives these points:

- Both models cost the same per token as Opus 5.5 and Sonnet 5.5.
- Sonnet 5.6 scores higher than Sonnet 5.5 on most published benchmarks.
  On Terminal-Bench 4.1 it scores 67.9% against 68.8%.
- Sonnet 5.6 costs about 10% more at default settings in Claude Code,
  because it pulls more tools into context.
- Both models always think. A request that turns thinking off returns an
  error. Nothing in `claude/`, `codex/` or `tools/` turns thinking off.

On 2026-12-22, `claude -p --model <id> --output-format json` on Claude Code
2.1.352 showed `claude-sonnet-5-6` and `claude-opus-5-6` in `modelUsage`. The
CLI also printed `[claude-code:unrecognized_model]` for both IDs. The API
runs them, but this Claude Code version does not know them yet.

**Decision.** The owner switched the harness to 5.6 on 2026-12-22:

- Every Sonnet-pinned agent in `claude/agents/` pins `claude-sonnet-5-6`.
  `tools/checks/validate-frontmatter.py` (`SONNET`) enforces the pin.
- The `claude/settings.json` `modelSettings` keys move to `claude-sonnet-5-6`
  (`high`) and `claude-opus-5-6` (`medium`). The executor eval
  (`tools/evals/executor/run.py`) writes the same Sonnet key.
- `model-prices.json` adds 5.6 entries at the 5.5 rates. The 5.5 entries
  stay, so ticket stats can still price older transcripts.

The effort values carry forward from [0175](0175-executor-effort-stays-high.md)
and [0066](0066-opus-5-5-effort-and-early-stop-continuations.md). Nobody
measured them on 5.6. No probe on a real ticket ran before the switch.

Agents and commands on the `opus` or `opus[1m]` alias follow whatever model
Claude Code maps that alias to. This decision does not change them.

**Rejected — *(stay on Sonnet 5.5 until a probe on real tickets).*** The
owner chose to switch at once. The per-token price is the same, and the
published benchmarks favour 5.6 on most coding tasks.

**Revisit if.**
- A Sonnet 5.6 executor run on real tickets passes fewer hidden tests than
  the 0175 baseline (12 of 20 at `high`).
- The `modelSettings` effort for 5.6 does not apply while Claude Code
  reports the ID as unrecognized. Check `/status` or the transcript effort
  field after a Claude Code update.
