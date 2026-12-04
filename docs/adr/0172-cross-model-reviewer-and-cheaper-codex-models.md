# A cross-model reviewer in `/review`, and cheaper Codex models

**Context.** For two hours on 2026-12-04 the owner pasted the CI workflow into
ChatGPT, pasted its recommendations back into a Claude session, and let
Claude implement the ones that held up. The owner liked the two models
working together and asked for it in the harness, in `/review` only. The
owner also said `gpt-6-astra` at high effort uses far too many tokens.

**Decision.**
- `/review` runs a cross-model reviewer: `cross-model-review.sh` pipes the
  code reviewer's packet to `codex exec`, read-only, with the
  `code-reviewer` method. Its findings are numbered `XM-#`, and
  `code-reviewer` independently checks each one, as it checks BLIND findings.
- It runs on a Claude session when the diff changes CI or workflow files,
  infrastructure, or the Risk is High, or when the owner asks
  (`reviewer-triggers.md`). In a Codex session the reviewers are already the
  other model family, so it does not run.
- Without `codex` installed it is skipped: no model runs, and the report says
  **Cross-model: skipped (no codex)** (owner, 2026-12-04). A failed run
  (exit 2) records **Cross-model: Not verified**; it never reads as clean.
- Codex models: `gpt-6.2-sol` everywhere, at medium for the session,
  executor, test-engineer and repo-recon, and high for every reviewer and
  the cross-model review. `executor-high` is removed: on the same model it
  differed from `executor` only in effort, and the owner chose one role
  ("if its the same as executor use one", 2026-12-04). Codex has no
  high-risk executor escalation.
  This replaces `gpt-6-astra` / high and `gpt-5.6-terra` / xhigh.

The owner named no path that must never be sent to OpenAI.

**Rejected.**
- On every diff: the cost of a second model on every review, before
  `review-noise.py` shows what it catches.
- In `/spec` and `/plan` too: the owner chose `/review` only.

**Cost.** The diff and the files the model reads go to OpenAI. One more
model call per triggered review. The model change is not measured; the
eval baselines ran on the old pins.

**Revisit** after a few tickets: `review-noise.py` counts how XM findings
ended, so drop the reviewer if they end mostly as noise or duplicates.
