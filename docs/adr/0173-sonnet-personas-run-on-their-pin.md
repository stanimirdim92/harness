# Sonnet-pinned personas always run on their pin

**Context.** On LD-671 the session dispatched two `executor` tasks, T004 and
T005 (lock invariants), with `model: opus`. `/build` §Model allowed an upward
override for "concurrency/consistency invariants", and
`require-pinned-model.sh` allowed any higher tier. The two Opus executors
cost $19.27 at list price; the same replies on Sonnet would cost $14.82.
The owner wants every executor on Sonnet (2026-12-08).

**Decision.**
- A persona pinned to Sonnet always runs on its pin: `executor`,
  `figma-executor`, `test-engineer`, `figma-test-engineer` and `repo-recon`.
- `require-pinned-model.sh` refuses any per-call `model` for those personas.
- Personas pinned above Sonnet (the reviewers) keep the old rule: a per-call
  model may only raise the tier.
- `/build` §Model and the global Models rule say the same.

**Rejected.**
- Keep the high-risk override for executors: the main session judged the risk
  itself, and the override added about 30% to the price of the two tasks.

**Cost.** A high-risk task runs on Sonnet. The review stage, on Opus, is
where depth pays.
