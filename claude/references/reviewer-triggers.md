# Reviewer trigger matrix

Initial panel and specialist responsibilities. For subsequent repairs use `fix-routing.md` and match these responsibilities to the repair diff.

- **`code-reviewer`** — always.
- **cross-model reviewer** (`cross-model-review.sh`, ADR 0172) — a second
  model family reads the change, when the session runs on Claude, `codex` is
  installed, and the diff
  changes CI or workflow files (`.github/**`), infrastructure (deploy,
  containers, server or queue configuration), or the review's Risk is High; or
  when the owner asks for it.
- **`blind-reviewer`** — for incompatible contract changes, data migrations, or an explicitly requested blind pass. Send only the diff, scope and trusted repository rules.
- **`security-auditor`** — when the diff changes a trust boundary:
  authentication/authorization, permissions, tenant isolation,
  secrets/credentials, cryptography, untrusted-input handling, sensitive data
  exposure, dependency/supply-chain trust, or security-sensitive infrastructure
  / third-party integration behavior.
- **`distributed-systems-reviewer`** — only when the diff materially changes
  distributed failure semantics. These are retries, idempotency, ordering,
  delivery guarantees, concurrency, timeout/failover behavior, queue
  processing, multi-step/background-job recovery, or state coordination across
  a process/network boundary.

A change that touches a path in the project's "Always a person" list
(`always-person.py`, ADR 0096) runs every specialist reviewer above,
whatever the diff's content.

A generic config edit, ordinary HTTP call, existing worker touch, or third-party
integration does **not** trigger a specialist merely because that category is
present. The change must alter a failure/trust boundary the specialist owns.

What each reviewer receives is defined once, in `/review` §3.
