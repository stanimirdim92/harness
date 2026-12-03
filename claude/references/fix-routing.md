# What to run after a repair or a missing observation

Use the actual diff and the finding that prompted it. For mixed changes combine the required checks and use the broader review. Report the route and the evidence carried forward.

| Event | Verification | Review |
| --- | --- | --- |
| Initial build or materially changed approved design | Initial verification gate | Initial panel |
| Base merged into the candidate (`/build <TICKET> base merge`) | BUILD integrated commands on the merged tree, then targeted VERIFY of the resolved files and fixed checks | Fresh code reviewer on the conflict resolutions and fixes |
| Production defect reproduced by VERIFY | BUILD verify fixes, then targeted VERIFY | Initial panel if never reviewed, otherwise review the repair |
| Named production repair changing a protected boundary | BUILD reproduction and targeted VERIFY | Fresh code reviewer plus matching specialists |
| Other named production repair from REVIEW | BUILD reproduction | Fresh code reviewer |
| Repair to shared test setup or runtime isolation | Normal full suite, normal concurrency for isolation | Fresh code reviewer |
| Other named test-only repair | Run affected tests and check assertions | Fresh code reviewer |
| Editorial correction only | Check reference and spec pin directly | Attach evidence |
| Missing runtime observation on reviewed code | Run named observation on exact candidate | Attach evidence |

## When you offer a choice of routes

Give each route its route line before the owner chooses: the stages it runs
before `/release`, the `/test` depth, whether the review covers the repair or
the whole candidate, and each owner decision it still needs. Take them from
the table above and from [risk tiers](risk-tiers.md). Offer a route only when
you can state its route line.

## When code changed

Probe changed authorization, data integrity, migration, retry, concurrency or
external-contract behavior through its caller. Select specialists using
[reviewer triggers](reviewer-triggers.md) against the repair diff. A match on
the base project's human-review paths requires all specialists, independent
verification and human review before release. Honor owner requests for
independent verification.

Carry unaffected evidence with its revision. Credit a passing shared-runtime
suite only when the candidate and worker mode match. Send missing or unreliable
evidence to targeted VERIFY. A materially changed design requires an approved
spec and plan and the initial panel.

## When only evidence changed

Match the finding ID, reviewed revision and every intervening diff to the prior
handoff. Only attributable review bookkeeping, the named editorial correction
and its pin-only plan update qualify. Attach the command and result or corrected
citation to the existing approach and round. Check open blockers before release.
A blocked check stays open; a reproduced production defect goes to BUILD verify
fixes. Review a runtime change as a repair.

For an advisory recorded only in the markdown report, attach the observation there under its original ID. For a SARIF finding, persist an attachment with `review-sarif.py resolve <TICKET> <ID>=<resolution> --approach <a> --round <n> --evidence "<revision> <check> <result>"`. Use the existing finding dispositions and resolution rules. Keep a blocked observation open.
