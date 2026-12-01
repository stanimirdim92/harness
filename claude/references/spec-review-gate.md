# Independent specification review gate

`/spec` owns this gate. A fresh `spec-reviewer` judges the candidate; the
Approval Check, the shape check and the owner's approval stay as they are.
The gate applies to every candidate, and every applicable quality gate is
evaluated, whatever the ticket's size.

## 1. Candidate

A candidate is a saved draft with no `OPEN QUESTION` block that has passed
intake, owner decisions, any capability-map review, recon, the Approval Check
and the shape check. Finish that work before the review.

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

Dispatch a fresh `spec-reviewer` for each candidate and wait for its report.
The packet holds:

- the candidate path and its fingerprint;
- the intake and every requirement-bearing source pointer;
- the accepted owner decisions;
- the recon report paths and their stated limits;
- the design evidence;
- the checkout path.

The reviewer cannot reach Jira or Figma. For each external source, copy the
original requirement-bearing text and the pinned design evidence from your
successful reads into the packet, word for word. Keep the packet to evidence.
Your reasoning and earlier review reports stay out, so the judgment is
independent.

Act on the result:

- **PASS** counts only when the report is complete: zero BLOCKER, zero
  REQUIRED, and `None` under Not verified. Confirm the fingerprint and the
  inputs are unchanged, then write the receipt (§3).
- **FAIL**: resolve each BLOCKER and REQUIRED finding in the draft, or through
  an owner decision recorded in the spec. Reconcile the affected sections and
  rerun the Approval Check and the shape check. Then dispatch a fresh review
  of the revised candidate.
- **BLOCKED**: report the missing evidence, the unavailable agent or the
  incomplete review. Recover it and dispatch again.

Only a fresh reviewer PASS closes a BLOCKER or REQUIRED finding; your own
re-read of the draft is not a review. An ADVISORY finding may stay open. A
change of scope goes through the owner decision process.

After three reviews of one revision without a PASS, stop. Show the owner the
open findings, their evidence and a proposed repair. The next attempt starts
this gate again.

## 3. Receipt and approval

Write the latest result to the receipt path in this shape:

```markdown
# Specification review receipt

Candidate: sha256:<digest>@git:<head>
Result: PASS
BLOCKER: 0
REQUIRED: 0
Not verified: None

## Independent specification review
[the reviewer's report, copied from this heading to the end of its Not verified section]

## Reviewed inputs
- [one line per packet input: its path, or the source and the date you read it]
```

The header carries the real result and counts of the latest review, PASS or
not. Copy the report byte for byte. When a PASS report fails the check on its
shape, dispatch a fresh review; a retyped or repaired report is not the
reviewer's.

Run the check before you request approval, and again immediately before you
record approval:

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-spec-review.py check <SPEC_PATH> <RECEIPT_PATH>
```

Exit 0 means the receipt holds a complete PASS for these exact spec bytes at
this HEAD. The check cannot tell whether a reviewer ran or whether the other
inputs are current. Record only real dispatch results, and compare each line
under Reviewed inputs with its source yourself. Any other exit, or a changed
input, blocks approval: review again, then ask the owner to approve the newly
reviewed draft. An approval given before that review does not carry over.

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
