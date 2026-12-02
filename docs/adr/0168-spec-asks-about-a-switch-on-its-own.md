# /spec asks about an unrequested switch as its own question

**Context.** `/spec` recommends the option the repository already follows,
then the option that can be undone (`commands/spec.md` §Deciding by default).
Both rules favor a new switch: most repositories hold one somewhere, and a
switch can be turned off.

On one ticket (2026-12) a rollout question had three options. The
recommended one held two switches inside a four-step rollout; "no switch" was
option C. The owner asked what a switch was, then took the recommendation.
At the release gate the owner removed one of the two: the behavior was to run
always, and the queue could be paused. The removal cost a spec amendment, a
reapproval, a code change and another verify and review round.

**Decision.**
- A flag or switch that the ticket does not ask for is its own
  `OPEN QUESTION`, separate from the rollout it serves.
- The question says in plain words what the switch turns off and how the
  owner turns it off.
- "No switch" is an option, with the stop path that exists today.
- "No switch" is the recommended option when that path stops the behavior. A
  switch elsewhere in the repository is not precedent for a new one.

**Unchanged.** `/release` still asks how new behavior is turned off
(ADR 0101). "None, because the queue can be paused" answers it.

**Cost.** One more question on a spec that would add a switch.
