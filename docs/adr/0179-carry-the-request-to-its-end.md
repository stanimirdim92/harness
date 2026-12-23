# Sessions carry a request to its end

**Decision.** `claude/AGENTS.md` §4 says when a session continues and when it
stops (owner's request, 2026-12-23). The agent starts the next clear step in
the same turn. It asks after the independent work is done. It ends the turn
when the goal is met or only the user can unblock it. The rule to wait for
dispatched agents ([0132](0132-test-before-review.md)) stays.

The owner wants every session to work as the `/build TICKER-READ` session of
that day did. That session had an approved plan, background agents and broad
owner decisions. Permission prompts were not the cause: `defaultMode` was
already `auto`. What was missing was a global rule for the step between two
steps.

This reverses one part of
[0066](0066-opus-5-5-effort-and-early-stop-continuations.md). That decision
kept early-stop text out of sessions with a human. The rest of 0066 stands.

**What does not change.** A push, a deploy, a tracker write, a deletion and
each pipeline gate keep their own approval. The user still starts each stage,
or runs `/chain`. The `ask` and `deny` lists in `settings.json` stay as they
are.

**Rejected — *the long paragraph of the Opus 5.5 guide.*** It is written for
runs with nobody to answer. It stays in `docs/IDEAS.md` for headless runs.

**Rejected — *a Stop hook that sends the agent back to work.*** A hook cannot
tell a real question from an early stop. `/goal` already does this for one
session, when the user wants it.

**Not measured.** No gate case ran on this text.

**Revisit if.** A session goes past a decision that was the user's, or
sessions still stop to ask whether to continue.
