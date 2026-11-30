# Independent specification review gate

The command owns this gate. `spec-reviewer` supplies independent semantic
judgment; the existing Approval Check, shape check and human approval remain.
Evaluate every applicable quality gate, regardless of ticket size.

## 1. Candidate

Complete intake, owner decisions, applicable capability-map review, recon,
Approval Check and shape check first. A blocked or open-question draft is not
approvable; finish its outstanding work before independent review.

Resolve the actual spec path (including project overrides). Keep the review
receipt beside that file: replace the final `-SPEC.md` with `-definition-review.md`.
For other project-defined spec filenames append `.definition-review.md`.
This is specification evidence, not the implementation review handoff or SARIF.

Use the installed `check-spec-review.py` in the specification skill's `scripts/`
directory to fingerprint the candidate before dispatch:

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-spec-review.py fingerprint <SPEC_PATH>
```

The fingerprint binds the exact file bytes to the current checkout HEAD. Record
which intake, recon, owner decisions, design and source evidence the packet uses.
Confirm those inputs are current; check relevant working-tree changes and
untracked evidence as well as HEAD. If an input changes or its freshness cannot
be established, treat the review as stale even if the spec fingerprint matches.

## 2. Dispatch and disposition

Start a fresh `spec-reviewer` with the candidate path and fingerprint, source
and design pointers, recon paths and owner decisions. Supply original
requirement-bearing excerpts and pinned design evidence from successful reads
when the reviewer cannot access an external source. Do not include the
writer's reasoning transcript or previous reviewer judgments. The reviewer
reads the complete candidate and reports independently. Wait for its result.

- PASS: accept only a complete review with zero BLOCKER and REQUIRED findings
  and no required evidence left unverified. Confirm the fingerprint still
  matches and inputs are unchanged. Save the actual reviewer report verbatim
  below the receipt header. Review completion is not approval.
- FAIL: retain the findings, resolve them in the draft or through an explicit
  owner decision, reconcile affected sections, rerun the Approval Check and
  shape check, and dispatch a fresh review for the revised candidate.
- BLOCKED: report the missing evidence, unavailable agent or incomplete review.
  Do not request approval. Recover the evidence and retry. Self-review is not
  an independent result.

An advisory may be recorded without changing the spec. A BLOCKER or REQUIRED
finding is not dismissed by the author alone: resolve it and obtain a fresh
review PASS. Scope changes require the existing owner decision process.
After three unsuccessful independent reviews in the current revision, stop and
show the unresolved findings, their evidence and a proposed repair to the owner.
The gate still applies on the next attempt.

## 3. Receipt and approval

Save the latest result as a ticket document. Use this exact header followed by
the actual report (including source pointers and any advisory findings):

```markdown
# Specification review receipt

Candidate: sha256:<digest>@git:<head>
Result: PASS
BLOCKER: 0
REQUIRED: 0
Not verified: None

[Actual independent reviewer report and reviewed input paths]
```

Use the real result and counts for unsuccessful attempts, not the PASS example.
The fingerprint includes HEAD and candidate content; it is not a signature or
proof that the reviewer ran. The caller must record only real dispatch results.
Before requesting approval and again immediately before recording approval:

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-spec-review.py check <SPEC_PATH> <RECEIPT_PATH>
```

Check the receipt's referenced inputs are still current. A missing, malformed,
failed or stale receipt blocks approval. Re-review and present the new reviewed
draft for explicit approval; do not reuse an approval from before that review.
Once the owner approves the exact reviewed candidate, only the prescribed
approval metadata and optional Jira comment ID may change without re-review.
Behavioral edits require the normal revision and reapproval process. Commit
this receipt with the ticket's other documents under the ticket ledger policy.
The receipt records the preapproval fingerprint by design; do not rewrite it
as though the reviewer saw the subsequently approved metadata or commit.

Existing approved specs are not retroactively invalidated; any behavioral
revision through the new command must pass this gate. `/plan` keeps its existing
approved-committed-spec precondition. Do not invoke implementation review here.
