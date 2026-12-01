# The first spec review runs before the owner answers the open questions

**Context.** `/spec` reviewed a draft only when no `OPEN QUESTION` block
remained. A draft with questions stopped and waited for the owner, and the
review started after the answers.

On one ticket (2026-12-01) the draft was ready 30 minutes after `/spec`
began, with five questions. The owner answered 2 h 42 min later and took the
recommended option five times. The first review then raised seven more
questions, and the session stopped again. The spec stage stopped seven times
for twenty questions. The sessions waited for the owner for about 240 of 360
minutes.

**Decision** (owner, 2026-12-01).
- An `OPEN QUESTION` block with a recommended option does not hold the first
  review back. The reviewer reads each block as decided by that option.
- The session then reports the draft's questions and the review's questions
  as one list, in one stop.
- A decision brief, a block with no recommended option and a question that
  waits for a prototype or a measurement still come before the review.
- A review under recommended options counts as one of the two (ADR 0163). It
  does not count when the owner's answer to a `Risk: High` question differs
  from the recommended option, by another choice or by an addition that
  changes behavior.
- The approval request still needs a draft with no open question.

**Consequence.** The answers change the spec bytes, so the second review
always runs, also after a first PASS with every recommendation taken. When
the owner rejects a Medium recommendation, the second review is the only
review of that change. When the owner rejects a High one, the ticket runs
three reviews.

**Rejected — recon before the intake grilling.** It would let one batch hold
every question that needs no draft. It moves a paid recon ahead of the
owner's confirmation of the intake, and it is a larger change.

**Rejected — two reviewers in parallel.** Two full reviews take the same 15
minutes. A split by subject may take 8 to 10, which is unmeasured. That saves
about 10 minutes per stage; the first stop above cost 162.

**Not verified.** No run has used this flow. `spec-reviewer.md` does not
mention open questions, and no probe shows how the reviewer reads them from
the packet line. The task eval that answers open questions has not run
against this text.
