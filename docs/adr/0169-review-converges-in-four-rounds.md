# Review converges in four rounds

**Context.** ADR 0089 stopped `/review` before the fourth ticket-wide round
and asked the owner to choose a fix or a changed design. With `/chain`
(ADR 0170) the review-fix loop runs without the owner. The owner decided on
2026-12-03 to allow one more round before that stop: "make reviews 4".

**Decision.**
- Four ticket-wide review rounds run without an owner decision.
- `review-sarif.py round <TICKET>` printing `counted=5` or more is the stop:
  `/review` and `/build <TICKET> review fixes` show the open release blockers
  and wait for an owner-selected fix or changed design.
- Everything else in ADR 0089 stays: later rounds review the fix diff, and
  the whole-candidate checks still run.

**Cost.** One more round of reviewer and executor time on a ticket that does
not converge, before the owner sees it.
