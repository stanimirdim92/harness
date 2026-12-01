# The spec gate runs two reviews, and the owner closes the second

**Context.** `spec-review-gate.md` let a FAIL start a fresh review of the
revised candidate, and it stopped "after three reviews of one revision".
"One revision" had no definition. Each fix changes the spec bytes, so a strict
reading never reaches three.

On one ticket the gate ran four reviews in 100 minutes and was still open
(2026-12-01). Blocking findings per review were 10, 6, 6 and 3. Almost every
finding was new: many came from the previous fix or from a changed owner
decision. One gap was ADVISORY in the third review and REQUIRED in the fourth.
The spec grew by a seventh while the loop ran. Each review took about 15
minutes.

**Decision** (owner, 2026-12-01).
- A spec gets two reviews. A review counts when it returns PASS or FAIL. The
  count runs from the first candidate to the owner's approval. An owner answer
  between the reviews does not reset it. A behavioral revision of an approved
  spec starts a new count.
- The receipt header holds the review number, so the count survives a
  `/clear` and a rerun. A receipt without it counts as review 1.
- After a second FAIL no third review runs. The session fixes the findings
  and writes one disposition for each BLOCKER and REQUIRED finding: fixed at a
  spec location, or decided by the owner in a `DEC-###`.
- A change after a second PASS, such as an owner override of a default, goes
  the same way, with one line per change.
- The owner's approval closes those findings. The approval request lists each
  finding with its disposition, each default taken in the fixes and each
  unverified item, and it says that no reviewer has read the fixes.
- The receipt check has a third result. It exits 3 while the owner has not
  accepted, and 0 after the header carries `Accepted by: owner, <date>`. The
  header binds the bytes the owner saw.
- The plan gate keeps its own rule. Its receipt check rejects the new fields.

**Consequence.** A BLOCKER from the second review is closed by the owner, not
by a reviewer. The fixes after the second review reach `/plan` unreviewed by
an agent. The owner reads them, and `/plan`, `/test` and `/review` still judge
the result.

**Rejected — keep the loop and fix the stop.** Three FAIL results in a row,
then a stop, and the owner's next run starts a new count. The ticket above
would still have run four reviews, with one more pause.

**Rejected — one review, then the owner decides.** No reviewer would read the
fixes of the first review, which is where the largest set of findings lands.

**Rejected — remove the gate.** The first review found, before any code, the
classes of defect that `/review` found after the build on the same ticket.

**Not verified.** No eval case covers a second-review FAIL. The receipt check
cannot show that two reviews ran; the session records that honestly or not at
all, as with every receipt.
