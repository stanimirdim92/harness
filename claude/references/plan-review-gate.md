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
pinned spec and the recon reports. List each input the packet uses; the list
goes into the receipt (§3). An input that changes after dispatch makes the
review stale even when the fingerprint still matches.

## 2. Dispatch and disposition

Dispatch a fresh `plan-reviewer` for each candidate and wait for its report.
The packet holds:

- the plan and todo paths and their fingerprint;
- the pinned spec path;
- the recon report paths and their stated limits;
- the checkout path.

Keep the packet to evidence. Your reasoning and earlier review reports stay
out, so the judgment is independent.

Act on the result:

- **PASS** counts only when the report is complete: zero BLOCKER, zero
  REQUIRED, and `None` under Not verified. Confirm the fingerprint and the
  inputs are unchanged, then write the receipt (§3).
- **FAIL**: check each BLOCKER and REQUIRED finding against the code it
  cites, then correct the plan and the affected packets. A finding that names
  `SPEC CONFLICT` follows the command's conflict stop. Rerun the Approval
  Check and `check-plan.py`. Then dispatch a fresh review of the revised
  candidate.
- **BLOCKED**: report the missing evidence, the unavailable agent or the
  incomplete review. Recover it and dispatch again.

When the code contradicts a finding, record the claim and its `file:line`
evidence in the plan, so the next reviewer reads it.

Only a fresh reviewer PASS closes a BLOCKER or REQUIRED finding; your own
re-read of the plan is not a review. An ADVISORY finding may stay open.

After three reviews of one plan revision without a PASS, stop. Show the owner
the open findings, their evidence and a proposed repair. The next attempt
starts this gate again.

## 3. Receipt and approval

Write the latest result to the receipt path in this shape:

```markdown
# Plan review receipt

Candidate: sha256:<digest>@git:<head>
Result: PASS
BLOCKER: 0
REQUIRED: 0
Not verified: None

## Independent plan review
[the reviewer's report, copied from this heading to the end of its Not verified section]

## Reviewed inputs
- [one line per packet input: its path and, for the spec, its pinned commit]
```

The header carries the real result and counts of the latest review, PASS or
not. Copy the report byte for byte. When a PASS report fails the check on its
shape, dispatch a fresh review; a retyped or repaired report is not the
reviewer's.

Run the check before you request approval, and again immediately before you
record approval:

```bash
python3 ~/.claude/skills/planning-and-task-breakdown/scripts/check-plan-review.py check <PLAN_PATH> --todo <TODO_PATH> <RECEIPT_PATH>
```

Exit 0 means the receipt holds a complete PASS for these exact plan and todo
bytes at this HEAD. The check cannot tell whether a reviewer ran or whether
the other inputs are current. Record only real dispatch results. Any other
exit, or a changed input, blocks approval: review again, then ask the owner
to approve the newly reviewed plan.

After the owner approves the reviewed candidate, these lines change without a
new review: the approval metadata, the handoff line, and a `TD-###` that
records a Pre-authorization answer equal to the recommended default. An
answer that changes a task, a dependency or a verification command is a
material change: revise the plan and review it again before you record
approval. The receipt keeps the pre-approval fingerprint, because it records
what the reviewer saw. Leave it as written; the check no longer passes on the
approved plan, and that is expected. Commit the receipt with the plan.

A plan approved before this gate existed stays approved; its next approval
request passes the gate. `/build` keeps its precondition: an `Approved` plan.
It does not read the receipt.
