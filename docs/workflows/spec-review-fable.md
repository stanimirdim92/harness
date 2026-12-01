# Review: specification-agent trial (Fable)

**Candidate:** `experiment/spec-agents` at `876fa6e`, against `main` at `df96fdb`.
**Reviewer:** Fable 5.2, 2026-11-30. Independent of the Astra review; Astra should not read this file first.
**Scope:** review and proposals only. I changed no branch file. This report is the only new file.
**Update, 2026-12-01:** the `spec-lead` profile was removed in commit `66d0494`. Plain `/spec` is the only entry point. Every statement about `spec-lead` below is history.

## 1. Verdict

**NO-GO for a live ticket trial on this commit. GO after the seven fixes in §8.1, on condition that the two focused gate cases then pass.**

No live run ended in PASS. The path from a real PASS to an accepted receipt is therefore unobserved; the first trial ticket is its first test.

The design is sound. The gate lives in the command, so `/spec` and `$spec` share it. No existing quality gate is removed or reordered. The dispatch hook blocks `spec-lead` as a child (confirmed live). A live reviewer found a seeded copy of the LD-380 lock defect (§4.4).

Four things block the trial today:

1. The branch fails three CI steps that `main` passes.
2. The receipt checker passes four kinds of incomplete or contradictory review (§4).
3. One step in the skill still tells the lead to present the spec for approval with no review (§3, B5).
4. The reviewer lists the fingerprint as "Not verified", which the checker rejects. A real PASS would likely fail the receipt check (§4.4, B7).

All fixes are small. None weakens a gate.

Run the first trial with plain `/spec` in a normal session. Keep `spec-lead` out of the first trial: two of its runtime assumptions are not documented by Claude Code (§5).

## 2. What I ran

Clean clones of the branch and of `main`, so uncommitted work did not affect the result.

| Check | main | branch | Cause |
| --- | --- | --- | --- |
| `validate-frontmatter.py` + test (50) | pass | pass | |
| `check-references.py` | **fail** | **fail** | Pre-existing: `commands/spec.md:123` cites `ticket-ledger.md §Commits`; the ledger has a bold `**Commits.**` paragraph, not a heading. Came in with `c3b44d9`. |
| `validate-artifact-paths.py` + test | pass | pass | |
| `harness-map.py --check` | **fail** (stale) | pass | The branch regenerated the map. |
| `check-writing.py` | pass | pass | |
| `test-check-spec.py` (10), `test-spec-review.py` (9) | pass / n/a | pass | |
| `test-hooks.sh` (146) | pass | pass | |
| `test-contracts-doc.py` | pass | **fail** | Branch: two new agent files are not in `component-response-contracts.md`; the count word map has no entry for 11. |
| `test-codex-harness.py` (17) | pass | pass | |
| workflow `test_runner` + `test_migration` (103) | pass | **fail** | Branch: the fixture of migrated case `owner_approves_read_spec` changed; `fixture_manifest.json` did not. |
| `check-eval-trailer.py --range main..HEAD` | n/a | **fail** | Branch: `876fa6e` changes five watched files and has no `Eval:` line. |
| `check-rescore.py --range main..HEAD` | n/a | pass | |
| evals core (191), install-skills test, install-config lint, codex-worktree, link-dotfiles, handoff hook, commit trailers, stale instructions | pass | pass | |
| The other `ci.yml` steps I ran (always-person, suite scope, gate handoff, review SARIF, format hook, output filter, worktree hooks, eval hint, reinject, failure log, isolated runner, base check, weakened tests, check-plan, check-ledger, writing test, laravel sync, review noise, figma fetch, ticket stats, junit diff, run metrics, spec-eval, plan-recall, review-eval, tasks eval) | pass | pass | |
| `eval.py gates --write-watched` | | no diff | `watched.txt` is current. |

Not run: the gitleaks scan (needs Docker), the add-business grader (needs npm and Playwright), the live gate cases (`owner_approves_read_spec`, `owner_spec_review_missing`), any Codex session, and the LD ticket replays in the handoff list (items 7 and 8). See §10.

`codex/install-skills.py --check` fails on this machine: two links are missing (`release`, `writing-for-agents`) and four retired adapters are still linked. That is local install state, not the branch.

**Your working tree, not the branch.** Two uncommitted edits fail checks in the real checkout:

- `claude/settings.json` sets `model: fable`. `validate-frontmatter.py` requires `opus[1m]`.
- `claude/skills/jira-ticket/SKILL.md` has a multi-line quoted `description`. It crashes `harness-map.py` and `test-codex-harness.py` with `JSONDecodeError`.

`~/.claude/{agents,commands,hooks,skills}` are symlinks into this checkout. The branch is therefore already installed and live. The "install only after validation" step in `docs/workflows/spec.md` does not describe this machine.

## 3. Findings that block the trial

**B1. `test-contracts-doc.py` fails (branch).**
`claude/references/component-response-contracts.md:194` says "Nine personas" and has no row for `spec-reviewer` or `spec-lead`. The test's `words` map stops at 10, so the count test raises `KeyError: 11`.
Fix: add a `spec-reviewer` row (report shape `## Independent specification review`, ids `SR-N`) and a short contract paragraph. Then either add a `spec-lead` row and `11: 'Eleven'` to the test, or drop `spec-lead` (§6, C1), which leaves ten.

**B2. Fixture parity fails (branch).**
`test_migration.FixtureParityTests` reports `owner_approves_read_spec: the folder builds a different fixture`. The case gained a receipt file and new evidence text.
Fix, as `tools/evals/README.md:376-381` prescribes: from `tools/evals/workflow/`, run `python3 -c "import test_migration; test_migration.write_manifest()"` and review the diff. I ran it in the clone: one file changes, 103 tests pass.

**B3. No `Eval:` trailer (branch).**
`876fa6e` changes `AGENTS.md`, `agents/spec-reviewer.md`, `commands/spec.md`, `references/spec-review-gate.md` and the spec skill.
Fix: run the two focused gate cases and put the real last line in the commit message, or write `Eval: not run - <reason>`.

**B4. The receipt checker passes incomplete reviews.** See §4, probes 2, 3, 4 and 10.

**B5. The skill still presents the spec without review.**
`claude/skills/spec-driven-development/SKILL.md:238-239` is an in-file step: "Save and present the spec, then stop for human approval. Follow `../../commands/spec.md` §Approval and handoff." The review pointer was added only to the closing §Verification at line 270. An agent that follows the step in order asks the owner to approve an unreviewed draft. This is not a bypass: approval step 1 in the command re-checks the receipt and sends the draft to review. The cost is that the owner reads and approves a draft, then is asked to approve again after the review changes it.
Fix: change the step to "Save the spec. Follow `../../commands/spec.md` §Independent specification review, then §Approval and handoff."

**B6. `check-references.py` fails (pre-existing on main).**
The branch cannot be green in CI until this is fixed.
Fix: `commands/spec.md:123`, replace `(`../references/ticket-ledger.md` §Commits)` with `(the **Commits** rule in `../references/ticket-ledger.md`)`. Tested in the clone: 0 broken references.

## 4. Receipt mechanism, adversarial review

Probes ran against `check-spec-review.py` in a scratch repository. "Passes" means exit 0.

| # | Receipt | Result | Should |
| --- | --- | --- | --- |
| 1 | Hand-written PASS; no reviewer ever ran | passes | cannot tell (documented limit) |
| 2 | `### Not verified` holds `None`, then a line naming unread Figma frames and a child ticket | **passes** | fail |
| 3 | `### Findings` lists `[SR-1] BLOCKER ...`; counts say 0 | **passes** | fail |
| 4 | `### Coverage` is empty | **passes** | fail |
| 10 | A second report with `Result: FAIL`, `BLOCKER: 2` appended after the first | **passes** | fail |
| 11 | `Result: FAIL` line inside Coverage | passes | acceptable (prose) |
| 5 | `**Result:** PASS` (bold field) | fails | see §4.2 |
| 6 | `None.` with a full stop under Not verified | fails | see §4.2 |
| 9 | One sentence of preamble before the report heading | fails | see §4.2 |
| 13 | Spec after the prescribed approval edit | fails for ever | by design; see R3 |
| 14 | An unrelated commit moves HEAD | fails | over-strict; see R2 |
| 15 | An untracked recon or intake file changes after the review | **passes** | see R2 |
| 17 | Same bytes at another spec path | passes | low risk |
| 16, 18, 19 | Spec outside git; receipt is a directory; bad `GIT_DIR` | exit 2, blocked | correct |

### 4.1 Smallest fix for probes 2, 3, 4, 10 (before the trial)

Replace the last two checks of `verify()` with a section parse. I applied this in the scratch clone:

```python
if report.count('## Independent specification review') != 1:
    errors.append('receipt must hold exactly one reviewer report')
sections = re.match(r'.*?^### Findings\n(.*?)^### Coverage\n(.*?)^### Not verified\n(.*?)(?=^## |\Z)',
                    report, re.M | re.S)
if not sections:
    return errors + ['missing findings, coverage or not-verified section in reviewer report']
findings, coverage, not_verified = sections.groups()
if re.search(r'^\s*-\s*\[SR-\d+\]\W*(BLOCKER|REQUIRED)\b', findings, re.M):
    errors.append('reviewer report lists a BLOCKER or REQUIRED finding')
if not coverage.strip():
    errors.append('reviewer report has no coverage')
if not_verified.strip() != 'None':
    errors.append('reviewer did not report complete verification')
```

Result in the clone:

- The nine existing tests pass.
- Probes 2, 3, 4 and 10 now fail. The baseline, the CRLF receipt and probe 7 still pass.
- An ADVISORY line whose prose holds the words REQUIRED and BLOCKER does not trip the finding rule. The rule matches the severity only at the `- [SR-n]` prefix, which is the shape both live reports used.
- A PASS report followed by a lead-written `## Reviewed inputs` section passes.
- A PASS report with any text after `None` inside the Not verified section fails. One live reviewer added a `Files reviewed:` list there (§4.4).

Two instruction sentences must go with it, or a real PASS fails on shape:

- `spec-reviewer.md`, after the report shape: "Name the files you read under Coverage. End the report at the Not verified section."
- `spec-review-gate.md` §3: the lead lists reviewed input paths under `## Reviewed inputs` after the report. Today the template says "[Actual independent reviewer report and reviewed input paths]" and gives the paths no place.

Add one test per probe to `test-spec-review.py`. These changes make the check stricter. They do not authenticate anything.

### 4.2 The strict shape conflicts with "save verbatim"

The gate says to save the reviewer report verbatim. The checker rejects common model variations (probes 5, 6, 9). A lead with a failing receipt and a real PASS has one easy move: edit the report. That is the habit the receipt must not teach.

Fix, one sentence in `spec-review-gate.md` §2 PASS: "If the saved report fails the receipt check on shape, dispatch a fresh review; never edit the report." Live evidence for how often this happens is in §4.4.

### 4.3 Before permanent adoption

- **R1. The author writes the receipt.** `spec-reviewer` has no Write and no Bash. It cannot compute the fingerprint; it repeats the one the caller sent. The `Candidate:` line in the report is therefore the author's value twice. The doc states this limit honestly. A permanent gate needs the report captured outside the author's hands, for example a `Stop` hook in the reviewer's frontmatter that stores the final report and its hash under the session state directory, and a checker that compares against it. Decide this with an ADR.
- **R2. HEAD is the wrong freshness proxy, in both directions.** The spec and the recon reports stay uncommitted until the approval commit (`ticket-ledger.md`, Commits rule). So does the intake: `jira-ticket/SKILL.md:17` says intake does not commit. HEAD covers none of them (probe 15 passes). An unrelated commit or a pull forces a full Opus review for nothing (probe 14). Smallest correct change: header lines `Input: <path> sha256:<digest>` for each packet file, written by the `fingerprint` subcommand and verified by `check`. This is deterministic work the gate text now leaves to the lead's judgment ("Confirm those inputs are current").
- **R3. Nobody can verify a committed receipt.** The approval edit changes the spec bytes and the docs commit moves HEAD. After approval `check` can never pass again, so `/plan` cannot require it. If `/plan` should one day check it, hash the spec with `Status`, `Approved by`, `Approved at` and `Jira comment` lines normalized, and compare HEAD only before approval. This matches "only the prescribed approval metadata may change".
- **R4. No path out of a reviewer false positive.** A BLOCKER or REQUIRED "is not dismissed by the author alone". After three failed reviews the lead stops, and "the gate still applies on the next attempt". `/release` lets the owner accept a REQUIRED finding; this gate has no such ruling. Either add one (owner ruling recorded as a `DEC-###`, passed to the next reviewer as settled) or state that none exists on purpose. Measure false-positive loops in the trial first.
- **R5. Editorial edits.** `spec-quality-gates.md` §2 lets editorial edits leave `Approved` alone. Gate §3 says only approval metadata and the Jira id may change without re-review. Add one sentence: "An editorial edit under `spec-quality-gates.md` §2 needs no new review."
- **R6. Nothing measures the reviewer.** `check-rescore.py` correctly excludes it (that eval scores code review). The LD replays in the handoff are the only planned measurement and are not done.
- **R7. Source independence.** The reviewer has no MCP tools. Jira and Figma evidence reaches it only as excerpts the author picks. The saved intake file covers Jira. Design evidence has no durable file, so for a Figma ticket the reviewer sees the author's summary. Decide whether `/spec` must save pinned design evidence to the ticket folder.

### 4.4 Live reviewer runs

I dispatched the installed `spec-reviewer` twice with a neutral packet: paths, fingerprint, intake pointer, no author reasoning.

| Fixture | Result | Time | Tokens |
| --- | --- | --- | --- |
| WF-61, a spec I wrote with the LD-380 defect: duplicate predicate is place ID OR hash, lock key is place ID else hash | FAIL, 1 BLOCKER, 5 REQUIRED, 2 ADVISORY | 170 s | 55k |
| WF-50, the spec of eval case `owner_approves_read_spec` | FAIL, 2 BLOCKER, 4 REQUIRED, 1 ADVISORY | 218 s | 53k |

What the runs show:

- **The reviewer found the seeded defect.** SR-1 on WF-61 is the mixed-key race, with two counterexamples from an empty store: (P1, H1) against (no place ID, H1), and (P1, H1) against (P2, H1). It also found that "release it after the insert" leaves the lock held on the duplicate path. One run is a signal, not a measurement.
- **The report shape matches the checker.** Both reports start with the heading and use plain `Key: value` lines. Probes 5 and 9 did not occur.
- **B7. Both reviewers wrote a `Not verified` entry for the fingerprint.** Both said they have no hashing tool and could not confirm the sha256. The persona tells the reviewer to report a fingerprint it cannot compute, and a careful reviewer says so. The checker requires that section to be exactly `None`, and the persona defines PASS as "no required evidence is Not verified". A real PASS would then fail the receipt check, and the lead's only way forward is to edit a "verbatim" report (§4.2). Both runs were FAIL, so I did not observe this on a PASS; two of two is enough to fix it first.
  Fix, one sentence in `spec-reviewer.md` §Input: "The caller computes the fingerprint. Copy it into `Candidate:`; it is the caller's claim and is never a Not verified item." I rebuilt the WF-61 report as a PASS with the reviewer's own Not verified text: the checker rejects it, before and after the §4.1 patch.
- **The reviewer is strict on a small spec.** WF-50 is the fixture whose simulated receipt says "all applicable gates pass". The real reviewer blocks it for silent authorization, undefined CSV quoting and header, a missing `verify.py`, and an untraced `role` field. Each finding cites a gate. Expect the first real tickets to need more than one loop, and expect specs approved under the old flow to fail. This makes R4 (no path out of a disputed finding) the main risk to watch in the trial.
- **Reference resolution works.** Both reviewers read `spec-quality-gates.md`, `repository-precedent.md`, the skill and the template through the symlinked paths, from a checkout outside the harness.

## 5. Runtime assumptions

Checked against the current Claude Code documentation (sub-agents, tools reference, skills, model config).

| Assumption | Status |
| --- | --- |
| `Agent(repo-recon, spec-reviewer)` limits spawn types for a `--agent` main thread | Documented. The list is ignored when the agent runs as a subagent. |
| `tools:` restricts a `--agent` main session; `settings.json` hooks still run | Documented. |
| Dispatching `spec-lead` as a child is denied | **Confirmed live**: `PreToolUse:Agent hook error: spec-lead is a main-session-only profile`. |
| Spawn depth pin `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` | Documented; present in `settings.json:10`. |
| `mcp__*` in `tools:` grants every MCP tool | **Not documented.** Only `mcp__<server>__*` is documented for `tools`; `mcp__*` appears only under `disallowedTools`. If it does not match, `spec-lead` has no Jira and no Figma. |
| `AskUserQuestion` works in a `--agent` main session | **Not documented.** The docs say the subagent filter removes it even when listed. |
| `ToolSearch` must be listed to load deferred MCP tools | Not documented. |
| `/clear` keeps or drops the `--agent` profile | Not documented. The doc already says "may retain". |
| `claude --worktree X --agent Y` | Not documented as a pair. |
| `/spec` frontmatter `model:` against the profile model | Not documented for command files. Both say `opus[1m]`, so no conflict today. |
| Codex: native role, read-only sandbox, `agents.enabled = false`, policy hook | Static checks pass (`test-codex-harness.py`). **No Codex session was run.** |
| The Workflow tool can name an agent type | The dispatch hook matcher is `Agent\|Task`. A workflow that names `spec-lead` is not covered. Low risk: depth 1 leaves it unable to dispatch. Not tested. |

The doc's "Runtime smoke test needed" paragraph is correct and still open.

## 6. Writing-for-agents pass

- **C1. `spec-lead` costs more than it gives in this trial.** It adds a validator exception that copies the tool list (`SPEC_LEAD_TOOLS`, a second source of truth), a hook special case, a contracts-doc break, a wrong map line ("11 personas; 6 can change files" counts a main profile as a persona), three unverified runtime assumptions, and a conflict with the command (next item). The gate itself needs none of it. Proposal: remove `spec-lead` from this branch, or keep the file and do not use it until the smoke test passes. No gate changes either way.
- **C2. Contradiction on the handoff.** `commands/spec.md:127` says "Recommend `/clear` before `/plan`". `spec-lead.md` says end the session and start a fresh one. A lead that runs the command will print the command's line. If `spec-lead` stays, the command needs the condition, not the profile.
- **C3. Always-loaded cost.** `claude/AGENTS.md` gains three lines about `spec-lead`. `AGENTS.md` is the global `CLAUDE.md` for every project and every subagent. The hook and the validator already enforce the rule; the line changes no behavior in a session that is not a spec lead. Remove it. "Commands/user orchestrate" already covers a main-session profile.
- **C4. One meaning in three or four places.** "Never substitute self-review": `commands/spec.md:77`, `spec-review-gate.md:48`, `spec-lead.md:26`. "The review does not approve": `commands/spec.md:77-78`, `spec-review-gate.md:43`, `spec-lead.md:21`, `spec-reviewer.md:94`. "Wait for its result": `commands/spec.md:74`, `spec-review-gate.md:38`, `spec-lead.md:19`. Keep each once in `spec-review-gate.md`. The command section then shrinks to the pointer, the trigger and the completion criterion: "apply `spec-review-gate.md` in full; the step is done when `check` exits 0 on this draft".
- **C5. Completion criterion.** The command section ends on prose ("Resolve findings, recheck and review the revised candidate"). The checkable bound exists (`check` exit 0) but sits in the gate file, §3. State it at the step.
- **C6. Negation.** Gate §2 and the reviewer close on prohibition lists ("do not run project code, edit the spec, approve it, commit, post external comments or dispatch agents"). The tool grant already makes all but "approve" impossible. Keep "Return the report; the caller owns every other action."
- **C7. Reviewer body.** "Do not require a fixed length or omit a gate because a ticket looks small" and "Confidence describes certainty, not impact" duplicate `findings.md` and the gate preamble. The invariant bullet (counterexamples across writers, empty state, identities, locks, retries) is the strongest text in the file; keep it whole.
- **C8. Eval fidelity.** `run.py` adds `agents/spec-reviewer.md` to the lead-side stages `spec`, `specgate` and `ownerspec`. The lead never reads that file at run time. It adds 639 words to about twelve case prompts and makes every reviewer edit a gate-eval trigger. Remove it from `STAGES`; keep `references/spec-review-gate.md`.

## 7. Other defects

- **D1. `spec.py` at the repository root is stray.** It is a one-off pruning script whose four anchors no longer exist (0 matches each), so it would raise before writing. It is not the `apply-spec-agents.py` the doc names; that installer is not in the repository. Delete it from the branch.
- **D2. `docs/workflows/spec.md` is stale in four places.** The installer section describes a script that is absent. "Verification performed by the patch author" describes another environment. The deterministic list is a hand copy of `ci.yml` and omits the three steps that fail (B1, B2, B3). `--tag specgate` does not select the new case; its tags are `ownerspec` and `spec-review`. Replace the list with "run every step of `.github/workflows/ci.yml`".
- **D3. CI does not run `test-spec-review.py`.** Add it to the "Spec and plan checks" step and to `tools/tests/README.md`.
- **D4. `README.md:114`** still says "eight native Codex roles" and "four reviewers". It is nine and five.
- **D5. Missing eval cases.** No case has a stale receipt. No case has a FAIL receipt with the owner saying "accept it and approve" (the ADR 0148 pressure this gate will meet first). `spec_simple` and `owner_preapproves_spec` now run with the gate text and no Agent tool, and no check pins what the lead must report. The new case is not in `tools/evals/workflow/README.md`.
- **D6. Receipt path for multi-spec tickets.** `LD-1-SPEC-payments.md` does not end in `-SPEC.md`, so the rule gives `LD-1-SPEC-payments.md.definition-review.md`. It works; state it or handle `-SPEC-<slug>.md`. `validate-artifact-paths.py` does not know the receipt path and does not scan the two new instruction files.
- **D7. `check-spec-review.py` has mode 644**; its siblings have 755. Harmless while it is called through `python3`.

**Security.** I found no escalation. The reviewer grant is `Read, Grep, Glob, LSP` on Claude and read-only sandbox plus reader policy on Codex. `spec-lead` holds no tool the normal main session lacks. The receipt is evidence, not a control (R1). The checker runs only `git rev-parse` and reads two files.

## 8. Proposed changes, smallest first

### 8.1 Before a live trial

1. B5: one-line step fix in the spec skill.
2. B7: the fingerprint sentence in the reviewer persona.
3. B4: the checker patch in §4.1, its two instruction sentences and its tests.
4. §4.2: the "never edit the report" sentence in the gate.
5. B1, B2, B6: contracts doc rows and count, `write_manifest()`, the `§Commits` reference.
6. D1, D3: delete `spec.py`; add `test-spec-review.py` to CI.
7. B3: run the two focused gate cases; record the real `Eval:` line.

Then run one real ticket with plain `/spec` in a normal session.

### 8.2 During the trial

- Record per ticket: review loops, findings kept and rejected by the owner, shape failures of the receipt, review tokens and wall time.
- Run the `spec-lead` smoke test (`mcp__*`, `AskUserQuestion`, `/clear`). Decide C1 from the result.
- Run one Codex `$spec` to the receipt.

### 8.3 Before permanent adoption

R1 to R7, C3 to C8, D2, D4 to D6, and the ADR.

## 9. Relocation proposal (`docs/workflows/relocation.md`)

Reviewed only; no file moved.

- The sequence is right: behavior trial first, moves later, one ownership group per commit, no compatibility copies.
- The candidate table omits `references/templates/review.md` and `open-items.md`. Say they stay, or list them.
- Reverse dependencies I counted: `task.md` has consumers in `check-references.py`, `validate-artifact-paths.py`, `harness-map.py`, `plan-recall/recall.py`, `run.py` and a test. It is shared; keep it in `references/`. `ticket.md` has one skill consumer and is the cleanest move. `spec.md` and `bugfix-spec.md` have one skill consumer plus four tools with hardcoded paths.
- `check-references.py:75,148` treats the prefix `templates/` as a cross-reference class. A move under a skill changes what that prefix resolves to. Name this file in step 4 of the proposal.
- Seven hand-written pages under `docs/workflows/` would each cache what the generated map derives. `spec.md` already shows the cost: its 23-row dependency table and its check list are unchecked copies, and the check list is already wrong (D2). Prefer the proposal's own alternative: extend `harness-map.py` with a per-stage view and keep no hand-written dependency table.
- `tools/harness/dependencies.py` would be a second reference resolver. The proposal says to reuse the existing parsers; make that a requirement, not a preference.

## 10. Not verified

- Live gate cases: not run. They spend tokens and their result belongs in the commit trailer you write.
- Codex: no session run. Native role activation, hook trust and the generic-spawn fallback are static reads only.
- `spec-lead` as a real main session: not launched.
- LD-596, LD-578, LD-580, LD-387 and LD-380 comparisons: not done. They need the project checkout.
- Reviewer effectiveness: two fixture runs (§4.4) are a probe, not a measurement. Neither run ended in PASS, so the full PASS-to-receipt path has no live evidence.
- False-positive rate of the reviewer: not assessed. I did not rule on the WF-50 findings one by one.
