# Independent plan review gate

`/plan` owns this gate. A fresh `plan-reviewer` judges the candidate; the
Approval Check, `check-plan.py` and the owner's approval stay as they are.
The gate applies to every approval request: a new plan, and a plan that
returns from `Needs replan`. An editorial edit and a re-pin under
`spec-pin.md` request no approval and need no review.

## 1. Candidate

A candidate is a saved plan with its task packets that has passed recon, the
Approval Check and `check-plan.py` with every file warning resolved. Finish
that work before the review.

The receipt sits beside the plan. For `<name>-plan.md` it is
`<name>-plan-review.md`.

Fingerprint the candidate before dispatch:

```bash
python3 ~/.claude/skills/planning-and-task-breakdown/scripts/check-plan-review.py fingerprint <PLAN_PATH> --todo <TODO_PATH>
```

Leave out `--todo` when an external tracker holds the task packets; copy those
packets into the review packet, word for word. The fingerprint binds the plan
and todo bytes to the checkout HEAD. The other inputs are yours to track: the
pinned spec and the recon reports. List each input the packet uses, by its
repository path; the list goes into the receipt (§3). An input that changes after dispatch makes the
review stale even when the fingerprint still matches.

## 2. Dispatch and disposition

While a review remains (the count is below), dispatch a fresh
`plan-reviewer` for the candidate and wait for its report. The packet holds:

- the plan and todo paths and their fingerprint;
- the pinned spec path;
- the recon report paths and their stated limits;
- the checkout path.

Keep the packet to evidence. Your reasoning and earlier review reports stay
out, so the judgment is independent.

Use `review-scope.md` before dispatch. Include the round and mode in the
packet. For a focused second review, identify the affected tasks, requirements, dependencies and verification steps.
Keep all original evidence accessible.

Act on the result:

- **PASS** counts only when the report is complete: zero BLOCKER, zero
  REQUIRED, and `None` under Not verified. Confirm the fingerprint and the
  inputs are unchanged, then write the receipt (§3).
- **FAIL**: check each BLOCKER and REQUIRED finding against the code it
  cites, then correct the plan and the affected packets. A finding that names
  `SPEC CONFLICT` follows the command's conflict stop. Rerun the Approval
  Check and `check-plan.py`. After the first review, dispatch the second
  review of the revised candidate. After the second, follow §4.
- **BLOCKED**: report the missing evidence, the unavailable agent or the
  incomplete review. Recover it and dispatch again.

When the code contradicts a finding, record the claim and its `file:line`
evidence in the plan, so the next reader finds it.

A plan gets at most two reviews. A first PASS goes to approval (§3). A review
counts when it returns PASS or FAIL;
BLOCKED does not count. The count runs from the plan's first candidate to the
owner's approval, and an owner answer between the reviews does not reset it.
A plan that returns from `Needs replan` starts a new count.

The receipt holds the count as `Reviews: 1` or `Reviews: 2` (§3). Read it
before you dispatch, also after `/clear` or a rerun with decisions. A receipt
without the line counts as review 1. A plan or todo that changes after
review 2 goes to §4, whatever that review's result.

The second review's PASS closes the BLOCKER and REQUIRED findings of the
first. The owner closes those of the second (§4). Your own re-read of the
plan is not a review and closes nothing. An ADVISORY finding may stay open.

## 3. Receipt and approval

Write the latest result to the receipt path in this shape:

```markdown
# Plan review receipt

Candidate: sha256:<digest>@git:<head>
Result: PASS
BLOCKER: 0
REQUIRED: 0
Not verified: None
Reviews: 1

## Independent plan review
[the reviewer's report, copied from this heading to the end of its Not verified section]

## Reviewed inputs
- [one line per packet input: its path and, for the spec, its pinned commit]
```

The header carries the real result and counts of the latest review, PASS or
not, and that review's number in `Reviews:`. Copy the report byte for byte. When a PASS report fails the check on its
shape, dispatch a fresh review; a retyped or repaired report is not the
reviewer's.

Run the check before you request approval, and again immediately before you
record approval:

```bash
python3 ~/.claude/skills/planning-and-task-breakdown/scripts/check-plan-review.py check <PLAN_PATH> --todo <TODO_PATH> <RECEIPT_PATH>
```

Exit 0 means the receipt holds a complete PASS for these exact plan and todo
bytes, or the changes after a second review that the owner accepted (§4).
The receipt's HEAD may be an ancestor of the current HEAD when the commits
since then change no path under `## Reviewed inputs`. The receipt stays as
written. The check cannot tell whether a reviewer ran or whether
the other inputs are current. Record only real dispatch results. Any other
exit, or a changed input, blocks approval. While a review remains, review
again, then ask the owner to approve the newly reviewed plan. After the
second review, follow §4.

After the owner approves the reviewed candidate, these lines change without a
new review: the approval metadata, the handoff line, and a `TD-###` that
records a Pre-authorization answer equal to the recommended default. An
answer that changes a task, a dependency or a verification command is a
material change: revise the plan before you record approval. While a review
remains, review it again. After the second review, follow §4. The receipt keeps the pre-approval fingerprint, because it records
what the reviewer saw. Leave it as written; the check no longer passes on the
approved plan, and that is expected. Commit the receipt with the plan.

A plan approved before this gate existed stays approved; its next approval
request passes the gate. `/build` keeps its precondition: an `Approved` plan.
It does not read the receipt.

## 4. After the second review, the owner reads the changes

No third review runs. A plan or todo change after the second review is text
that no reviewer reads, so the owner reads it. This covers the fixes for a
second FAIL, and a material Pre-authorization answer or any other change
after a second PASS.

1. After a FAIL, correct each BLOCKER and REQUIRED finding as §2 says. A
   `SPEC CONFLICT` finding keeps the command's conflict stop. A finding that
   needs the owner's answer is a question: ask it, and record the answer as a
   `TD-###`.
2. Rerun the Approval Check and `check-plan.py`, then fingerprint the revised
   plan and todo.
3. Write the receipt in the §3 shape, with these differences:
   - `Candidate:` in the header is the fingerprint of the revised plan and
     todo. The report keeps the fingerprint the reviewer saw.
   - `Result:`, `BLOCKER:` and `REQUIRED:` are those of the second review.
     `Not verified:` is `None`, or `See report` when the report lists an
     item.
   - `Reviews: 2` is the last header line.
   - Between the report and `## Reviewed inputs`, add `## Dispositions`. Give
     one line for each BLOCKER and REQUIRED finding:
     `- [PLAN-n] Fixed: <plan or task location and the change>` or
     `- [PLAN-n] Owner: TD-###`. For a finding the code contradicts, the
     change is the recorded evidence. Give one line for each other change
     since the review: `- Changed: <plan or task location and the change>`.
4. Run the receipt check. Exit 3, `PLAN REVIEW RECEIPT PENDING`, is the
   expected result. Exit 1 names what to repair.
5. Request approval as `/plan` says. The request also holds:
   - each BLOCKER and REQUIRED finding of the second review with its
     disposition and its plan or todo `file:line`;
   - each other change since the review, with its `file:line`;
   - each default you took in these changes;
   - each item under Not verified;
   - the sentence "No reviewer has read these changes."
6. On the owner's explicit approval, add `Accepted by: owner, <YYYY-MM-DD>`
   after `Reviews: 2`. The check then exits 0. Record approval as `/plan`
   says.

A plan or todo edit after step 2 changes the fingerprint: repeat from step 2
and show the owner the new text.
