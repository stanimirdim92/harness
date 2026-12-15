# Review findings

The single definition of a review finding's disposition and of the review
SARIF. Reviewers, `/review` and `/release` read this file. It is short on purpose:
read it whole. The other output contracts are catalogued in
`component-response-contracts.md`, which maintainers read and no stage loads.

## Dispositions

| Disposition | Means | `/release` resolves it by | SARIF level |
|---|---|---|---|
| BLOCKER | Incorrect behavior, data loss, a security exposure, or a broken contract | a fix; a suspected (low-confidence) one also by recorded refuting evidence | `error` |
| REQUIRED | A reachable regression, unmet acceptance criterion, or breach of a mandatory repository rule | a fix, refuting evidence, accepted risk, or a deferral with a reason | `warning` |
| ADVISORY | An optional improvement | nothing; it never blocks | `note` |

`blind-reviewer` also returns intent-dependent findings with no disposition
yet; `/review` gives each one a disposition or closes it. This table is the
only definition: personas, `/review` and `/release` point here.

**Failure scenario.** Every BLOCKER and REQUIRED finding names one: the
input, state or timing, and the wrong result it produces. A claim with no
nameable failure scenario is ADVISORY at most, or goes under Not verified. For a mandatory rule, cite the base-revision rule, offending hunk and violated invariant. Missing tests qualify when a specific required behavior lacks evidence. Preferences and speculative improvements stay optional. The
independent check in `/review` tests this scenario.

### Reachability

Apply the disposition table when either condition holds:

- An existing caller, state or data flow can produce the failure. Cite the path.
- An explicit spec MUST covers this exact case, including a required behavior
  whose implementation is missing. Cite the requirement and its applicable inputs.

Otherwise cap the finding at ADVISORY, including after grouping. A forged or
replayed internal value qualifies only if the contract explicitly requires
handling that value or an existing path can produce it. A general MUST alone
does not establish that obligation.

## Scope

Every review packet states its scope: `Scope: diff` (the default) or
`Scope: wide` (the owner passed `wide` to `/review`).

**`Scope: diff`.** Look for defects the diff introduces, makes reachable, or
makes worse. Do not search code the diff does not touch; read it only as
evidence. Report:

- BLOCKER and REQUIRED findings, in full, with their ids;
- every distinct in-scope ADVISORY finding, including low-priority or uncertain improvements, each on one line: `file:line` and one
  sentence with the recommended action and any material uncertainty. Give each a report-local A-number. They need no SARIF id, confidence field,
  independent check and no SARIF result. Fixing one is optional: `/build`
  fixes it only when the owner names it, and none blocks `/release`;
- no pre-existing finding.

**`Scope: wide`.** Report every finding at every disposition, pre-existing
ones included, in full. Use it when the owner asks for the wider search.

**Pre-existing.** A finding is marked `pre-existing` when the defect already
exists at the candidate base and the change neither introduces it nor makes it
reachable or worse. It keeps its disposition, so its seriousness stays visible.
It does not block `/release`; `/release` records it as a follow-up. A pre-existing
BLOCKER needs a tracked one: without it the verdict is NO-GO (ADR 0090). A
change that
adds a caller of the old defect, copies it, or depends on it makes it new, and
then it is not pre-existing (ADR 0090).

When you ask the owner how to handle a pre-existing defect, recommend a
follow-up ticket. State what a fix inside the ticket costs: one more build,
verify and review cycle at the ticket's depth. Fixing it inside the ticket is
the owner's explicit choice. In LD-705, three neutral "new ticket or fix
here?" questions each added a cycle of 1 to 1.5 hours.

## Review SARIF

`/review` also writes its findings as SARIF 2.1.0 (OASIS), in one file per
ticket: `docs/tickets/<TICKET>/<TICKET>.sarif` (ADR 0145). Each round appends one run
per reviewer; the disposition decides `level` (§Dispositions). Every run
carries `round`, `approach`, `reviewedCommit` and `closing` in its
`properties`. A round counts toward the round-4 stop when it is not a closing
round. Count across all approaches. The approach labels a design revision. The
stats scripts count the non-closing rounds of every approach. Read and write
the file with `review-sarif.py`; never load it whole. `latest --all --open`
lists the open findings of every round. Add `--blocking` to select BLOCKER and REQUIRED. Check pre-existing follow-up status under the release rules. Example SARIF:

```json
{
  "version": "2.1.0",
  "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
  "runs": [{
    "tool": {"driver": {"name": "code-reviewer"}},
    "automationDetails": {"id": "review/LD-1/a1r1/code-reviewer"},
    "properties": {"round": 1, "approach": 1, "reviewedCommit": "abc1234", "closing": false},
    "results": [{
      "ruleId": "CODE-1",
      "level": "error",
      "message": {"text": "problem + recommended fix"},
      "locations": [{"physicalLocation": {
        "artifactLocation": {"uri": "app/Services/Feed.php"},
        "region": {"startLine": 42}}}],
      "baselineState": "new",
      "properties": {"disposition": "BLOCKER", "confidence": "high",
                     "requirement": "REQ-003", "resolution": "open",
                     "verification": "CONFIRMED", "class": "missing-tenant-scope"}
    }]
  }]
}
```

`baselineState` is `unchanged` for a pre-existing finding and `new` otherwise.
Set `verification` to CONFIRMED, REFUTED or UNSURE when an independent
checker evaluated this finding. For a REQUIRED finding settled by existing
candidate evidence, cite that evidence in the report and omit this field.
`resolution` is `open`, `fixed`, `refuted` (the claim is false), `answered`
(the approved spec answers it, or it restates the owner's request; never a
BLOCKER), `accepted`, `deferred`, `follow-up` or `declined`. `/review` sets
`answered`. The stage that reconciles a repair or attaches its evidence sets
`fixed` or `refuted` (`fix-routing.md`); `/release` sets the owner's decisions. `review-noise.py` counts `answered` as
neither a finding fixed nor noise.
`aliases` lists the other ids of a duplicate group (`["BLIND-7"]`). Each id
stays its own result.
`class` is a short kebab-case name for the kind of defect, the same name for
the same kind on every ticket. Reuse a name from `review-noise.py --classes`
when one fits; coin a new one only when none does (ADR 0105).
`uri` is relative to the repository root. A finding without a line keeps the
`artifactLocation` and drops `region`; one without a file drops `locations`.
`properties` keeps what SARIF has no field for, so nothing in the markdown
report is lost.
