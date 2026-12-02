# Work proven only after the deploy goes to a follow-up ticket

**Context.** `/release` gives GO only with evidence for every requirement.
A plan could still hold tasks and requirements whose only proof is in
production: a deploy step, a waiting period, a measurement on live traffic.
The plan template has a "Post-deployment evidence" line, and no approval
check separated rollout observation from such work.

On one ticket (2026-12) the plan held four of these tasks. `/release`
answered NO-GO twice for missing evidence. The fix was a spec amendment, a
reapproval, a new pin, a new ticket and a third release run.

**Decision.**
- Plan approval check: every task and every requirement can be proven before
  the production deploy.
- Work that cannot moves to a named follow-up ticket before the approval
  request. A task moves by a plan edit. A requirement moves through `/spec`
  as a `SPEC CONFLICT`, and its coverage row stays, marked withdrawn.
- The template's "Post-deployment evidence" line stays for rollout
  observation that proves no task or requirement.

**Rejected.** A release verdict that waits for post-deploy evidence: the
ticket then stays open across the deploy it gates.

**Cost.** A second ticket for the rollout work, opened at plan time.
