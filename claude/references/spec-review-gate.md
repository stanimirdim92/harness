# Independent specification review gate

`/spec` owns this gate. A fresh `spec-reviewer` judges the candidate; the
Approval Check, the shape check and the owner's approval stay as they are.
The gate applies to every candidate, and every applicable quality gate is
evaluated, whatever the ticket's size.

## 1. Candidate

A candidate is a saved draft that has passed intake, owner decisions, any
capability-map review, recon, the shape check and the Approval Check. Finish
that work before the review. An `OPEN QUESTION` block with a recommended
option does not hold the review back.

Review such a draft at once. Tell the reviewer in the packet to read each
block as decided by its recommended option. These come before the review, so
wait for the owner:

- a decision brief;
- a block with no recommended option;
- a question that waits for a prototype or a measurement.

Resolve the spec's actual path first; a project may override the default.
The receipt sits beside that file. For `<name>-SPEC.md` it is
`<name>-definition-review.md`. For any other project-defined spec filename,
append `.definition-review.md`.

Fingerprint the candidate before dispatch:

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-spec-review.py fingerprint <SPEC_PATH>
```

The fingerprint binds the spec's bytes to the checkout HEAD. The other inputs
are yours to track: the intake, recon reports, owner decisions, design and
source evidence. List each input the packet uses; the list goes into the
receipt (§3). An input that changes after dispatch, tracked or untracked,
or that you cannot show unchanged, makes the review stale even when the
fingerprint still matches.

## 2. Dispatch and disposition

While a review remains (the count is below), dispatch a fresh
`spec-reviewer` for the candidate and wait for its report. The packet holds:

- the candidate path and its fingerprint;
- the intake and every requirement-bearing source pointer;
- the accepted owner decisions;
- the recon report paths and their stated limits;
- the design evidence;
- the checkout path;
- for a draft with `OPEN QUESTION` blocks, the instruction of §1.

The reviewer cannot reach Jira or Figma. For each external source, copy the
original requirement-bearing text and the pinned design evidence from your
successful reads into the packet, word for word. Keep the packet to evidence.
Your reasoning and earlier review reports stay out, so the judgment is
independent.

Use `review-scope.md` before dispatch. Include the round and mode in the
packet. For a focused second review, identify the affected requirements, scenarios, decisions and their source locations.
Keep all original evidence accessible.

Act on the result:

- **PASS** counts only when the report is complete: zero BLOCKER, zero
  REQUIRED, and `None` under Not verified. Confirm the fingerprint and the
  inputs are unchanged, then write the receipt (§3).
- **FAIL**: resolve each BLOCKER and REQUIRED finding in the draft, or through
  an owner decision recorded in the spec. Reconcile the affected sections and
  rerun the Approval Check and the shape check. After the first review,
  dispatch the second review of the revised candidate. After the second,
  follow §4.
- **Open questions remain** after the first review, PASS or FAIL: ask them
  and the review's questions as one list (`/spec` §Report). Record the
  answers, then dispatch the second review.
- **BLOCKED**: report the missing evidence, the unavailable agent or the
  incomplete review. Recover it and dispatch again.

A spec gets at most two reviews. A first PASS with no `OPEN QUESTION` left
goes to approval (§3). A review counts when it returns PASS or FAIL;
BLOCKED does not count. The count runs from the spec's first candidate to the
owner's approval, and an owner answer between the reviews does not reset it.
A behavioral revision of an approved spec starts a new count.

A review under recommended options counts. It does not count when the
owner's answer to a `Risk: High` question differs from the recommended
option, by another choice or by an addition that changes behavior. An
addition that only confirms or postpones keeps the count.

The receipt holds the count as `Reviews: 1` or `Reviews: 2` (§3). Read it
before you dispatch, also after `/clear` or a rerun with decisions. A receipt
without the line counts as review 1. A spec that changes after review 2 goes
to §4, whatever that review's result.

The second review's PASS closes the BLOCKER and REQUIRED findings of the
first. The owner closes those of the second (§4). Your own re-read of the
draft is not a review and closes nothing. An ADVISORY finding may stay open.
A change of scope goes through the owner decision process.

## 3. Receipt and approval

Write the latest result to the receipt path in this shape:

```markdown
# Specification review receipt

Candidate: sha256:<digest>@git:<head>
Result: PASS
BLOCKER: 0
REQUIRED: 0
Not verified: None
Reviews: 1

## Independent specification review
[the reviewer's report, copied from this heading to the end of its Not verified section]

## Reviewed inputs
- [one line per packet input: its path, or the source and the date you read it]
```

The header carries the real result and counts of the latest review, PASS or
not, and that review's number in `Reviews:`. Copy the report byte for byte. When a PASS report fails the check on its
shape, dispatch a fresh review; a retyped or repaired report is not the
reviewer's.

Run the check before you request approval, and again immediately before you
record approval:

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-spec-review.py check <SPEC_PATH> <RECEIPT_PATH>
```

Exit 0 means the receipt holds a complete PASS for these exact spec bytes at
this HEAD, or the changes after a second review that the owner accepted (§4). The check
cannot tell whether a reviewer ran or whether the other inputs are current.
Record only real dispatch results, and compare each line under Reviewed
inputs with its source yourself. Any other exit, or a changed input, blocks
approval. While a review remains, review again, then ask the owner to approve
the newly reviewed draft. After the second review, follow §4. An approval
given before a review or before §4 does not carry over.

After the owner approves the reviewed candidate, the approval metadata and
the Jira comment id are the only spec lines that change without a new review.
An editorial edit or an owner amendment under `spec-quality-gates.md` §2
needs none either. Any other behavioral edit follows the normal revision and reapproval process, with this
gate. The receipt keeps the pre-approval fingerprint, because it records what
the reviewer saw. Leave it as written; the check no longer passes on the
approved spec, and that is expected. Commit the receipt with the ticket's
other documents (the **Commits** rule in `ticket-ledger.md`).

A spec approved before this gate existed stays approved; its next behavioral
revision passes the gate. `/plan` keeps its precondition: an approved,
committed spec.

## 4. After the second review, the owner reads the changes

No third review runs. A spec change after the second review is text that no
reviewer reads, so the owner reads it. This covers the fixes for a second
FAIL, and an owner override or any other behavioral change after a second
PASS.

1. After a FAIL, resolve each BLOCKER and REQUIRED finding as §2 says. A
   finding that needs the owner's answer is an `OPEN QUESTION`: ask it before
   you continue.
2. Rerun the Approval Check and the shape check, then fingerprint the revised
   spec.
3. Write the receipt in the §3 shape, with these differences:
   - `Candidate:` in the header is the fingerprint of the revised spec. The
     report keeps the fingerprint the reviewer saw.
   - `Result:`, `BLOCKER:` and `REQUIRED:` are those of the second review.
     `Not verified:` is `None`, or `See report` when the report lists an
     item.
   - `Reviews: 2` is the last header line.
   - Between the report and `## Reviewed inputs`, add `## Dispositions`. Give
     one line for each BLOCKER and REQUIRED finding:
     `- [SR-n] Fixed: <spec location and the change>` or
     `- [SR-n] Owner: DEC-###`. Give one line for each other change since
     the review: `- Changed: <spec location and the change>`.
4. Run the receipt check. Exit 3, `SPEC REVIEW RECEIPT PENDING`, is the
   expected result. Exit 1 names what to repair.
5. Request approval. The request holds:
   - each BLOCKER and REQUIRED finding of the second review with its
     disposition;
   - each other change since the review;
   - each default you took in these changes;
   - each item under Not verified;
   - the sentence "No reviewer has read these changes."
6. On the owner's explicit approval, add `Accepted by: owner, <YYYY-MM-DD>`
   after `Reviews: 2`. The check then exits 0. Record approval as `/spec`
   says.

A spec edit after step 2 changes the fingerprint: repeat from step 2 and show
the owner the new text.
