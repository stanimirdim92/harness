# The plan gate runs two reviews, and the owner closes the second

**Context.** ADR 0163 gave the spec gate two reviews and left the plan gate
with its rule: stop after three reviews without a PASS, and "the next attempt
starts this gate again". That restart has no limit.

On one ticket the plan gate ran three reviews and stopped, 75 minutes after
`/plan` began (2026-12-01). BLOCKER and REQUIRED counts per review were 2 and
6, 2 and 5, then 0 and 5. The repair it proposed needed a new run of the
gate, with up to three more reviews. The owner reports that a plan for the
same ticket, written before the gate existed, took about 20 minutes.

**Decision** (owner, 2026-12-01).
- The plan gate takes the rule of ADR 0163. A plan gets two reviews. The
  count runs from the first candidate to the owner's approval. A plan that
  returns from `Needs replan` starts a new count.
- After a second FAIL no third review runs. The session corrects the findings
  and writes one disposition for each BLOCKER and REQUIRED finding: fixed at
  a plan or task location, or decided by the owner in a `TD-###`.
- A change after a second PASS, such as a material Pre-authorization answer,
  goes the same way, with one line per change.
- The owner's approval closes those findings. The receipt check exits 3
  until the header carries `Accepted by: owner, <date>`, then 0.
- A `SPEC CONFLICT` finding keeps the conflict stop of `/plan`. The owner
  cannot close it with a `TD-###`.
- Both gates share one receipt grammar. Each names its own decision ids:
  `DEC` for the spec, `TD` for the plan.

**Consequence.** A BLOCKER from the second review is closed by the owner, not
by a reviewer. On the ticket above, the owner would have closed 2 BLOCKER and
5 REQUIRED findings of the second review, and the third review still found 5
REQUIRED findings. `/build` runs each task's verification, and
`/test` and `/review` judge the result. They find such a gap later, at a
higher cost than a review does.

This replaces the last decision line of ADR 0163 ("The plan gate keeps its
own rule").

**Rejected — keep three reviews and end the restart.** It saves the unbounded
case only. The ticket above would have run the same 75 minutes.

**Rejected — one rule per gate.** Two counts and two receipt shapes give the
session two procedures to tell apart for the same event.

**Not verified.** No eval case covers a second-review FAIL at either gate.
The receipt check cannot show that two reviews ran.
