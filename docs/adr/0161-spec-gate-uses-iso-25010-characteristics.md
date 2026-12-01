# The spec gate checks the ISO/IEC 25010:2023 quality characteristics

**Context.** `spec-quality-gates.md` §1 listed six operational concerns a spec
must cover or exclude. The list was hand-made and named no source. It had
no place for safety, and security covered only authorization and privacy.
An outside review proposed ISO/IEC 25010:2023 as a shared quality model
(owner request, 2026-12-01).

**Decision.**
- §1 checks a change against each ISO/IEC 25010:2023 product quality
  characteristic. Each characteristic covered by the spec is a requirement or
  an explicit exclusion.
- Each characteristic keeps the concrete triggers specs most often leave out.
  Every trigger from the old list stays, under the characteristic it belongs
  to: retry and idempotency under reliability, localization under interaction
  capability, data migration under flexibility. Authentication, which only
  `spec-reviewer.md` named, joins security.
- The migration trigger points to the expand/contract section of
  `deprecation-and-migration`.
- `spec-reviewer.md` points to the list instead of repeating it.
- The list stays at characteristic level. Sub-characteristics would invite
  the column of `N/A` lines that §1 already rejects.

**Rejected — keep the old list and only name the standard.** It would claim a
standard the list does not follow, and leave safety without a trigger.

**Rejected — list every sub-characteristic.** The model has dozens. A spec
would fill them with `N/A`, which §1 calls the appearance of coverage.

**Evidence.** An A/B run of the gate cases whose stage reads the spec gates
(21 cases, 3 trials each). Both arms ran `claude-opus-5-5`, and both called
the in-session advisor, which ran `claude-fable-5-2`. The baseline run did
not call the advisor, so these figures do not compare with it. The runs are in
`tools/evals/results/gates/` as `2026-12-01-150117-40eab13` (control) and
`2026-12-01-150118-40eab13` (change):

| Arm | Harness | Result | Cost |
|---|---|---|---|
| Control | `40eab13` | 17/21 PASS, flaky 3 | $27.46 |
| Change | `40eab13` + this change | 17/21 PASS, flaky 3 | $25.91 |

No case got worse. Two flaky cases passed one more trial in the change arm,
which is within trial noise. `spec_decisions` fails in both arms. The runs
cost $53.37, plus a $1.05 smoke run.

**Not verified.** No gate case asks whether a spec covers a quality
characteristic. The run shows the change breaks no gate decision. It does not
show that specs now cover more of what they should. A probe on a real ticket
spec would answer that. The gate cases do not read `spec-reviewer.md`, so its
edit ran in neither arm. The authentication trigger was added after the run.

**Source.** The characteristic names come from secondary sources. ISO's own
page refused an automated read.
