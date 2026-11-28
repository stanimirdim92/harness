# Routing a candidate after BUILD

Classify the actual diff and the source of the finding. Apply the first matching row. For mixed repairs use the union of required checks and the broader review. Report the selected row and the evidence carried forward.

| Event | Verification | Review |
| --- | --- | --- |
| Initial build or materially changed approved design | Initial verification gate | Initial panel |
| Production defect reproduced by VERIFY | BUILD verify fixes, then targeted VERIFY | Initial panel if never reviewed, otherwise review the repair |
| Named production repair changing a protected boundary | BUILD reproduction and targeted VERIFY | Fresh code reviewer plus matching specialists |
| Other named production repair from REVIEW | BUILD reproduction | Fresh code reviewer |
| Repair to shared test setup or runtime isolation | Normal full suite, normal concurrency for isolation | Fresh code reviewer |
| Other named test-only repair | Run affected tests and check assertions | Fresh code reviewer |
| Editorial correction only | Check reference and spec pin directly | Attach evidence |
| Missing runtime observation on reviewed code | Run named observation on exact candidate | Attach evidence |

Protected boundaries include authorization, data integrity, migrations, retries, concurrency and external contracts. Probe the changed boundary through a caller. Use security for trust or access changes and distributed systems for changed coordination or recovery. Include the blind reviewer for an incompatible contract or data migration. A material design change needs approved spec and plan and the initial panel.

On a repair, apply the base project's human-review path rule to the repair diff. A match requires all specialists, independent verification and the person required by release. The owner can request independent verification. Missing or unreliable BUILD evidence goes to targeted VERIFY. A passing full-suite run from BUILD satisfies the shared-runtime row when candidate and worker mode match. Carry unaffected evidence with its revision.

For an attachment, check the original reviewed revision, every intervening diff, the finding ID and the result. Allow only attributable review bookkeeping, the named editorial correction and its pin-only update. Reconcile them against the prior handoff. Record the observation, command or corrected citation, candidate and disposition against the original approach and round in the existing SARIF and review handoff. Check outstanding blockers before release. No new review round or reviewer dispatch is due solely for an attachment. Missing evidence stays open. A failed observation that reproduces a defect returns to BUILD verify fixes. A runtime change requires fresh review of the repair.

For an advisory recorded only in the markdown report, attach the observation there under its original ID. For a SARIF finding, persist an attachment with `review-sarif.py resolve <TICKET> <ID>=<resolution> --approach <a> --round <n> --evidence "<revision> <check> <result>"`. Use the existing finding dispositions and resolution rules. Keep a blocked observation open.
