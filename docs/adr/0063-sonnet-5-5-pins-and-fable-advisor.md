# Sonnet 5.5 replaces Sonnet 5; the advisor moves to Fable 5.1

**Decision.** The three Sonnet-tier personas — `repo-recon`, `executor`,
`test-engineer` — move from `claude-sonnet-5` to `claude-sonnet-5-5`, released
2026-09-28 at the same price ($2 / $10 per MTok) with the same 1M context. The
role tiering from [0056](0056-role-tiered-models-blind-review-recon-width-writer-isolation.md)
is unchanged: reviewers and the session stay on `opus[1m]`. Pins stay explicit
version ids, for 0002's reason. `settings.json`'s per-model effort override
follows the id, and `tools/checks/validate-frontmatter.py` now requires the new pin.

**Decision.** `advisorModel` changes from the `opus` alias to `claude-fable-5-1`,
Anthropic's most capable widely released model. The advisor runs only when
consulted, so its higher per-token price ($10 / $50) is paid per consultation,
not per turn. The API requires an advisor at least as capable as the model
consulting it; Fable 5.1 satisfies that for every tier used here.

**Decision — advisor effort `high`.** Consultations are infrequent and are the
harness's hardest judgment calls, so their cost is bounded and depth is what they
are for; `medium` was the alternative considered (approver's choice between the
two). Set through `modelSettings`, keyed by the pinned id.

**Decision — effort `high`.** Sonnet 5.5 recalibrates its effort levels, so
the `xhigh` override carried over from Sonnet 5 is lowered to `high`, the
model's default (approver's call). Anthropic's guidance starts agentic coding at
`medium`; revisit from `docs/observation-log.md` run metrics (cost and turns for
executor and recon runs), not by assumption.

**Rejected — floating aliases (`sonnet`, `fable`).** Same reason 0002 pinned:
delegation should target a deliberately chosen version, not whatever an alias
resolves to after the next release.

**Revised (2026-11-13).** The advisor and its `modelSettings` entry now pin
`claude-fable-5-2` (commit `b78366c`). The decision is unchanged: a pinned Fable
version, never the `fable` alias.

**Revised (2026-12-08) — the advisor runs on Opus.** `advisorModel` is now the
`opus` alias (commit `22e0be4`, owner decision). On three LD-555/LD-671
sessions, the Fable advisor was about 28% of list-price spend. This replaces
the Fable decision above and the 2026-11-13 revision. The advisor follows the
`opus` alias, as the session and the reviewers do (`opus[1m]`). So the
"never an alias" rule no longer covers the advisor. The `claude-fable-5-2`
entry in `modelSettings` was removed (2026-12-09). A session on `fable` still
runs at `high`, the Fable 5.2 default. The persona pins and the Sonnet effort
decision stand.
