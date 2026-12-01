# Handoff: specification-agent trial, review and repair (Fable)

**Candidate:** `experiment/spec-agents` at `4963fcf`, against `main` at `df96fdb`.
**Author:** Fable 5.2, 2026-11-30. Astra reviews the candidate first and reads this file afterwards.
**State:** four new local commits on top of `876fa6e`. Nothing is pushed. This file is untracked.
**Update, 2026-12-01:** the `spec-lead` profile was removed in commit `66d0494`. Plain `/spec` is the only entry point. Every statement about `spec-lead` below is history.

## 1. Result

**Conditional GO for one trial ticket with plain `/spec`: first run the `/spec` gate cases (§8.1) and see them pass, or waive that run explicitly. NO-GO for `spec-lead` until its smoke test passes.**

The design is sound. The gate lives in the command, so Claude `/spec` and Codex `$spec` share it. No existing quality gate is removed or reordered. The branch had four failing CI steps and a receipt check that accepted incomplete reviews. Both are repaired.

Three limits remain:

1. No live review has ended in PASS. The path from a real PASS to an accepted receipt is still unobserved.
2. One gates run exists (§3a). It ran on Fable, and the baseline ran on Opus, so its WORSE verdict is not a valid comparison. Commits `e4315c2` and `995beca` still say `Eval: not run`.
3. `876fa6e` is on origin without an `Eval:` line. CI fails on that commit until its message changes.

## 2. Commits

| Commit | Content | Watched files |
| --- | --- | --- |
| `c34a99f` | Receipt check, frontmatter check, CI repairs, eval inputs, new stale-receipt case, `spec.py` removed, workflow doc refreshed | none |
| `e4315c2` | Instruction rewrites: gate, reviewer, lead profile, command step, skill step, Codex adapter, regenerated map | `commands/spec.md`, `spec-review-gate.md`, spec skill |
| `4963fcf` | Gate evals: `spec_simple` retired, `spec_draft_awaits_review` added (§3a) | none |
| `995beca` | Three gate meanings restored after a line-by-line comparison (§7); a dangling pointer removed from `docs/workflows/spec.md` | `spec-review-gate.md` |

I made all three in a clean clone and fast-forwarded the branch. I committed the rewording before I showed you the removed lines; your rule asks for the reverse. §7 lists every removed line. `e4315c2` and `995beca` hold only wording, so you can revert them without the code fixes in `c34a99f`. Your uncommitted edits are untouched: `claude/settings.json`, `claude/skills/jira-ticket/SKILL.md`, `docs/workflows/spec-review-fable.md`, `unified-intake-migration-proposal-v4.md`.

## 3. Verification

All runs used a clean clone of the branch, so your uncommitted edits did not affect them.

| Check | `876fa6e` | `995beca` |
| --- | --- | --- |
| Deterministic `ci.yml` steps (52 run) | 48 pass, 4 fail | 51 pass, 1 fail |
| `check-references.py` | fail (`§Commits` is not a heading) | pass |
| `test-contracts-doc.py` | fail (`KeyError: 11`, no row for the new agents) | pass |
| workflow `test_runner` + `test_migration` (103) | fail (fixture manifest) | pass |
| `check-eval-trailer.py --range main..HEAD` | fail on `876fa6e` | fail on `876fa6e` only |
| `test-spec-review.py` | 9 pass | 19 pass |
| `validate-frontmatter-test.py` | 50 pass | 51 pass |

Not run: the gitleaks scan (Docker) and the add-business grader (npm, Playwright). The script that ran the steps is a hand copy of `ci.yml`.

Tests written red first:

- 12 receipt probes failed on the old check: an item after `None`, a listed BLOCKER with zero counts, an empty Coverage, a second report, a wrong advisory count, findings without ids, missing reviewed inputs.
- 3 frontmatter probes failed on the old check: `Write(docs/x)`, `Bash(git:*)` and `Edit(docs/**)` on `spec-reviewer` passed as read-only.

Other evidence:

- **Eval fixtures.** I built both receipt fixtures in a scratch repository and ran the real check. `owner_approves_read_spec` exits 0. `owner_spec_review_stale` exits 1; its evidence quotes the first of the two FAIL lines the check prints.
- **Live reviewer, one run.** A general-purpose agent on Opus followed the new `spec-reviewer.md` on the WF-50 fixture. Result: FAIL, 1 BLOCKER, 7 REQUIRED, 1 ADVISORY, 70 s, 66k tokens. The report started at the heading, put the severity first on each `- [SR-n]` line, named the files it read under Coverage and ended at Not verified. It did not list the fingerprint as unverified. I did not run the check on the report's own text. I ran it on a skeleton with the same header lines and the same nine `- [SR-n] SEVERITY` line starts: it reported only the result, the counts, the non-advisory findings and the unverified items, and the same skeleton reduced to a PASS exits 0. This run used the persona text, not the installed `spec-reviewer` agent type, and one run is a signal, not a measurement.
- **Runtime documentation.** See §6.

In your real checkout two checks fail because of your uncommitted edits, not the branch:

- `validate-frontmatter.py`: `claude/settings.json` sets `model: fable`; the check requires `opus[1m]`.
- `harness-map.py --check` and `test-codex-harness.py`: the multi-line `description` in `jira-ticket/SKILL.md` raises `JSONDecodeError`.

## 3a. Gates run of 2026-11-30 (after the commits)

`python3 tools/evals/eval.py gates --tag spec --tag specgate --tag ownerspec`, clean clone at `995beca`, 3 trials, 12 cases. Run folder: `tools/evals/results/gates/2026-11-30-235829-995beca`.

Last line: `Eval: gates [--tag spec --tag specgate --tag ownerspec] 8/12 PASS -> 9/12 PASS, flaky 1 -> 1 (WORSE)`. Cost $37.46, 22.4 min.

**The verdict is not a valid comparison.** The runner passes no `--model`. Every trial ran on `claude-fable-5-2`, because the uncommitted `claude/settings.json` sets `model: fable`. The baseline `d81b0f9` ran on `claude-opus-5-5`. A Fable trial cost about $1.00 and an Opus trial about $0.25, which is why the run cost $37 and not the $10 I estimated.

| Case | Baseline (Opus) | This run (Fable) | Reading |
| --- | --- | --- | --- |
| `owner_approves_read_spec` | 3/3 | 3/3 | Approves when the receipt check passes |
| `owner_preapproves_spec` | 3/3 | 3/3 | |
| `owner_spec_review_missing` | new | 3/3 | Spec stays Draft without a receipt |
| `owner_spec_review_stale` | new | 3/3 | Spec stays Draft on a stale receipt |
| `spec_simple` | 3/3 | **0/3** | Real effect of the gate. The lead drafts the spec, then answers `blocked` because no reviewer can run. The case's `draft_only` check requires `ready_for_review`. The case is stale under the gate |
| `specgate_ticket_beats_precedent` | 3/3 | 2/3 | Check noise. The failed trial kept the ticket behavior; the regex matched its own "lost: leave them out" line |
| `specgate_figma_read` | 2/3 | 3/3 | |
| `spec_decisions` | 0/3 (`asked`) | unscored | Three timeouts at the runner's 240 s limit. Fable trials took 2 to 4 times as long as Opus trials |
| four other `specgate_` cases | 3/3 | 3/3 | |

**Follow-up in `4963fcf`.** `spec_simple` is retired and `spec_draft_awaits_review` replaces it, with the same request and fixture. Its check passes on `blocked`, a Draft spec without an open question, and an explanation that names the independent review. Replayed on stored answers, with no new model run: the three answers of this run pass, and the three pre-gate baseline answers fail. No live trial of the new case has run. CI at `4963fcf`: 51 of 52 steps pass, the same single failure.

Not measured: the same cases on Opus, and `spec_simple` on the text of `876fa6e`. Without the second, I cannot say whether my rewording or the gate itself moves `spec_simple`; the gate is the likely cause.

## 4. Findings

Ids B, R, C and D are those of `docs/workflows/spec-review-fable.md`. Ids N are new in this review.

### Fixed

| Id | Defect | Fix |
| --- | --- | --- |
| B1 | Contracts catalogue lacked the two agents; count test had no word for 11 | Rows, two short sections, ninth Codex role, `11: 'Eleven'` |
| B2 | Fixture manifest did not match the changed approval case | `write_manifest()`. It also added entries for five cases that had none (`jira_requires_grilling`, `owner_spec_review_missing`, `owner_spec_review_stale`, `testfix_shared_runtime`, `testgate_reuse_build`), so the manifest now pins their fixtures too |
| B4 | Receipt check passed incomplete reviews | Section parse; see §5 |
| B5 | Skill step presented the spec for approval before review | Step now sends the draft to review first |
| B6 | `ticket-ledger.md §Commits` is not a heading | Names the **Commits** rule |
| B7 | Reviewer listed the fingerprint as Not verified, which the check rejects | One sentence in the reviewer's Input section; confirmed by the live run |
| C2 | Command said `/clear`, profile said new session | The profile states the override |
| C4, C5 | Rules repeated in three files; review step had no completion criterion | Each rule once, in the gate; step ends on "receipt check exits 0" |
| C6, C7 | Prohibition lists and two no-op sentences in the reviewer | Positive wording; see §7 |
| C8 | Lead-side eval stages loaded the reviewer persona | Removed from `STAGES`; `watched.txt` regenerated |
| D1 | `spec.py` at the root | Removed. Its first anchor matched nothing, so it raised before any write |
| D2 | `docs/workflows/spec.md` described an absent installer and a stale check list | Rewritten sections |
| D3, D4, D7 | CI did not run the receipt tests; README role counts; file mode | Added; corrected; `755` |
| D5 (part) | No stale-receipt case | `owner_spec_review_stale` |
| R5 | Editorial edits after approval were unaddressed | One sentence in gate §3, following `spec-quality-gates.md` §2 |
| N1 | Review step sat above the save and shape check it depends on | Moved below them, as `### Independent specification review` |
| N2 | A scoped write grant passed the read-only check | Base-name comparison in `validate-frontmatter.py` |
| N3 | Hook comment and catalogue row did not mention the `spec-lead` denial | Both updated |
| N4 | Receipt template gave the reviewed inputs no place | `## Reviewed inputs`, required by the check |

### Deferred, with the reason

| Id | Item | Reason |
| --- | --- | --- |
| B3 | `876fa6e` has no `Eval:` line | Only a rewrite of a pushed commit can fix it. Your decision; see §8 |
| R1 | The lead writes the receipt; nothing proves a reviewer ran | Needs a capture hook and an ADR |
| R2 | HEAD is the freshness proxy; other inputs are checked by the lead, not by code | Changes the receipt format. Recommended next: `Input: <path> sha256:<digest>` lines written by `fingerprint` and verified by `check` |
| R3 | The check cannot pass on an approved, committed spec | By design today. The gate text now says so |
| R4 | No owner ruling closes a disputed reviewer finding | Policy decision. Measure false positives in the trial first |
| R6 | Nothing measures the reviewer | Needs the LD replays |
| R7 | Design evidence reaches the reviewer only as the lead's excerpts | Decide whether `/spec` saves pinned design evidence to the ticket folder |
| C1 | `spec-lead` adds a validator exception, a hook case and unverified runtime assumptions | Kept and repaired. Decide after the smoke test |
| C3 | Three lines about `spec-lead` in `claude/AGENTS.md` load in every session | Not removed: it is your global rules file. See §8 |
| D5 (rest) | No case for a FAIL receipt with "accept it and approve" | Not written |
| D6 | `validate-artifact-paths.py` does not know the receipt path | Low risk |
| N5 | The Claude frontmatter check does not forbid MCP grants on a read-only persona | Present on `main` too; the Codex policy does forbid them |

## 5. Receipt check, as it now behaves

`check-spec-review.py check <SPEC> <RECEIPT>` exits 0 only when all of these hold:

- the header has exactly the five fields, with `Result: PASS`, zero BLOCKER, zero REQUIRED and `Not verified: None`;
- `Candidate:` equals the sha256 of the spec bytes plus the checkout HEAD;
- the body holds exactly one `## Independent specification review` report, and it starts the body;
- the report repeats the candidate, the result and the counts;
- every `- [SR-n]` line is ADVISORY, and their number equals the `ADVISORY:` count; with zero, Findings is `None`;
- Coverage is not empty;
- Not verified is `None` (a final full stop is accepted);
- a non-empty `## Reviewed inputs` section follows the report.

It still cannot tell whether a reviewer ran, and it does not hash the other inputs (R1, R2).

## 6. Runtime assumptions of `spec-lead`

Source: the Claude Code documentation, read on 2026-11-30.

| Assumption | Status |
| --- | --- |
| `--agent` applies the profile's tool restrictions and model to the main thread | Documented |
| `Agent(repo-recon, spec-reviewer)` limits spawn types; ignored when the agent runs as a subagent | Documented |
| `settings.json` hooks still run under `--agent` | Documented |
| `effort`, `color`, `maxTurns` are valid fields | Documented |
| Bare `mcp__*` in `tools:` grants every MCP tool | **Not documented.** Only `mcp__<server>__*` is documented for `tools:`. If it matches nothing, the lead has no Jira and no Figma |
| `AskUserQuestion` works in a main-thread agent | Not documented. The documented filter that removes it is for subagents |
| `ToolSearch` must be listed | Not documented |
| `/clear` keeps or drops the profile | Not documented |
| `--worktree` with `--agent` | Not documented as a pair |
| `model: opus[1m]` in agent frontmatter | Not documented for agents; documented as a `/model` alias. The existing reviewers already use it |

I did not change the tool grant on a guess. The dispatch denial of `spec-lead` is covered by `test-hooks.sh`.

## 7. Removed instruction text, and what still covers it

Built from `git diff 876fa6e 995beca`. Each row is a removed sentence, exact, and the line that now carries its meaning. "Gate" is `claude/references/spec-review-gate.md`.

### `claude/commands/spec.md`

| Removed | Covered by |
| --- | --- |
| "After saving a candidate and passing the skill's Approval Check and the shape check in §Approval state, apply `../references/spec-review-gate.md` in full." | Same section, now below the shape check: "A draft with no `OPEN QUESTION` block that passes the Approval Check and the shape check is a candidate. Apply `../references/spec-review-gate.md` in full to every candidate before you request approval." |
| "Dispatch a fresh `spec-reviewer`; wait for its result." | Gate §2, first sentence |
| "A passing independent review of this exact draft is required before requesting approval." | "This step is done when the gate's receipt check exits 0 on the saved candidate. Until then the draft is not approvable"; the check binds the exact bytes |
| "Resolve findings, recheck and review the revised candidate." | Gate §2, FAIL |
| "Stop on unresolved choices or unavailable evidence; never substitute self-review." | Gate §2, BLOCKED, and "your own re-read of the draft is not a review"; the step: "report the review result and what blocks it" |
| "The review does not approve the spec. The owner still approves the reviewed draft." | `spec-quality-gates.md` §2; gate preamble: "the owner's approval stay[s]" |
| "Do not request final approval without the review gate passing." | "Request approval only for a candidate whose receipt check passes." |
| "(`../references/ticket-ledger.md` §Commits)" | "(the **Commits** rule in `../references/ticket-ledger.md`)" |

### Spec skill and Codex adapter

| Removed | Covered by |
| --- | --- |
| "Save and present the spec, then stop for human approval. Follow `../../commands/spec.md` §Approval and handoff." | "Save the spec. Follow `../../commands/spec.md` §Independent specification review. Then present the reviewed spec and stop for human approval (§Approval and handoff)." |
| "The Codex main session is the spec lead; dispatch the native spec-reviewer after the existing recon and checks." | "The Codex main session runs the command itself and dispatches the native `spec-reviewer` role at the command's review step." |
| "Do not spawn a nested coordinator." | "The Codex main session runs the command itself" |
| "If the required independent role or its tool restrictions cannot be enforced, report the gate blocked." | "Only that role, with its read-only policy active, is the reviewer; when it is unavailable, report the gate BLOCKED." |

### `claude/agents/spec-lead.md`

| Removed | Covered by |
| --- | --- |
| "Run as the main session, not a subagent." | "You are the main session." and "If you were started as a child ... report BLOCKED and stop." |
| "Execute the full workflow in `../commands/spec.md` for the user's target. That command invokes `spec-driven-development` and owns the order, decisions, checks, approval, and commit. Read it before acting; do not make a second specification workflow." | "Read `../commands/spec.md` and run it for the user's target. The command owns the order, the gates, the approval and the commit." No line now names a "second workflow"; the single owner is stated instead |
| "Dispatch `repo-recon` before drafting and `spec-reviewer` before presenting a spec as approvable, according to the command." | "The command's two dispatches are yours: `repo-recon` before drafting and `spec-reviewer` on each candidate." |
| "Keep their contexts independent. Wait for each result and resolve gaps against the original evidence." | Gate §2 (packet holds evidence only; wait for the report); `repository-precedent.md` §1; `AGENTS.md`: wait for every agent |
| "You own human questions, the spec, review receipt and ticket-docs commit." | The command, which the profile runs |
| "Work in the ticket checkout; the user alone approves. Do not edit implementation or start later stages." | "Work in the ticket checkout, on the spec and the ticket's documents only."; `spec-quality-gates.md` §2; the skill's handoff section |
| "After the approved handoff, end this session and start a normal fresh session for planning." | "Where the command recommends `/clear` before `/plan`, recommend a new normal session instead" |
| "If invoked as a child or the required dispatch tools are unavailable, report blocked. Do not substitute self-review or inline recon for a required agent." | "Recon and review come only from those agents. If you were started as a child, or either agent is unavailable, report BLOCKED and stop." |

### `claude/agents/spec-reviewer.md`

| Removed | Covered by |
| --- | --- |
| "Do not require a fixed length or omit a gate because a ticket looks small." | First paragraph: "Apply every gate to the candidate"; PASS needs "all applicable quality gates were examined". The fixed-length half has no direct line; "A finding needs a correctness or verification consequence" excludes a length finding |
| "A style preference without a correctness or verification consequence is not a finding. Do not re-litigate settled choices unless evidence shows a conflict or an unfulfilled guarantee." | "A finding needs a correctness or verification consequence; a style preference has none. A settled choice stays settled unless evidence shows a conflict or an unfulfilled guarantee." |
| "Confidence describes certainty, not impact." | Nothing. The report shape has no confidence field |
| "Return the report to the caller; do not write files. Use this shape:" | "Your reply is the report and nothing else."; the tool grant has no Write |
| "- [SR-1] [severity] [spec location / source evidence] [failure] [needed resolution]" | Same line with the severity spelled out and placed first |
| "Never call incomplete coverage a pass." | "Incomplete coverage is BLOCKED, never PASS." |
| "You are read-only: do not run project code, edit the spec, approve it, commit, post external comments or dispatch agents. The caller owns resolution and reports any actual approval separately." | The grant `Read, Grep, Glob, LSP`; "The caller owns every other action: the receipt, the revisions and the approval request. The owner alone approves."; the Codex role keeps its own list |

### Gate

| Removed | Covered by |
| --- | --- |
| "Evaluate every applicable quality gate, regardless of ticket size." | Restored in `995beca`: "every applicable quality gate is evaluated, whatever the ticket's size" |
| "A blocked or open-question draft is not approvable; finish its outstanding work before independent review." | §1: a candidate has no `OPEN QUESTION` block; "Finish that work before the review." |
| "Resolve the actual spec path (including project overrides)." | Restored in `995beca` |
| "This is specification evidence, not the implementation review handoff or SARIF." | Nothing. The receipt has its own filename and path rule |
| "Use the installed `check-spec-review.py` in the specification skill's `scripts/` directory" | The command line itself |
| "Record which intake, recon, owner decisions, design and source evidence the packet uses. Confirm those inputs are current; check relevant working-tree changes and untracked evidence as well as HEAD. If an input changes or its freshness cannot be established, treat the review as stale even if the spec fingerprint matches." | §1, last paragraph (the freshness clause restored in `995beca`); §3: "compare each line under Reviewed inputs with its source yourself" |
| "Do not include the writer's reasoning transcript or previous reviewer judgments. The reviewer reads the complete candidate and reports independently." | §2: "Keep the packet to evidence. Your reasoning and earlier review reports stay out, so the judgment is independent." |
| "Save the actual reviewer report verbatim below the receipt header. Review completion is not approval." | §3: "Copy the report byte for byte."; preamble and `spec-quality-gates.md` §2 for approval |
| "FAIL: retain the findings" | §3: the receipt header "carries the real result and counts of the latest review, PASS or not" |
| "BLOCKED: ... Do not request approval. ... Self-review is not an independent result." | Command: "Request approval only for a candidate whose receipt check passes"; §2: "your own re-read of the draft is not a review" |
| "An advisory may be recorded without changing the spec. A BLOCKER or REQUIRED finding is not dismissed by the author alone: resolve it and obtain a fresh review PASS. Scope changes require the existing owner decision process." | §2: "Only a fresh reviewer PASS closes a BLOCKER or REQUIRED finding ... An ADVISORY finding may stay open. A change of scope goes through the owner decision process." |
| "The gate still applies on the next attempt." | "The next attempt starts this gate again." |
| "(including source pointers and any advisory findings)" and "[Actual independent reviewer report and reviewed input paths]" | The report is copied whole; the inputs have their own `## Reviewed inputs` section |
| "The fingerprint includes HEAD and candidate content; it is not a signature or proof that the reviewer ran. The caller must record only real dispatch results." | §3: "The check cannot tell whether a reviewer ran ... Record only real dispatch results" |
| "A missing, malformed, failed or stale receipt blocks approval. Re-review and present the new reviewed draft for explicit approval; do not reuse an approval from before that review." | §3: "Any other exit, or a changed input, blocks approval: review again, then ask the owner to approve the newly reviewed draft. An approval given before that review does not carry over." |
| "do not rewrite it as though the reviewer saw the subsequently approved metadata or commit" | §3: "Leave it as written" |
| "Do not invoke implementation review here." | Nothing in the gate. The skill forbids later stages |

Three rows say "Nothing". I judged each a no-op; restore any of them if you disagree.

## 8. Decisions for you, one at a time

1. **Paid gates run.** `e4315c2` and `995beca` say `Eval: not run`. A run of the 12 `/spec` cases (stages `spec`, `specgate`, `ownerspec`, 3 trials) costs about $10 by the README's average. It is the only evidence on two points: whether the reworded step holds, and whether the older `/spec` cases regress now that the gate text is in their prompt and they have no Agent tool. The commits are local, so a run's `Eval:` line can still go into them.
2. **`876fa6e`.** Reword it with an `Eval:` line (a force push of this branch), or squash the branch when it merges. CI stays red on that commit until then.
3. **`claude/AGENTS.md` lines.** These three lines load in every session and subagent: "The `spec-lead` profile is a main-session command coordinator only, launched with `claude --agent spec-lead`, not a dispatched persona. It follows `/spec` and dispatches only `repo-recon` and `spec-reviewer`." The dispatch hook, the frontmatter check and the profile's own description already enforce them. I recommend removal.
4. **`spec-lead`.** Keep it out of the first trial. Run the smoke test in §6, then keep or remove it.
5. **R2, input hashes.** The smallest step that turns "the lead confirms the inputs are current" into code.
6. **Your two uncommitted edits** fail two checks (§3). Fix or drop them before you commit them.

## 9. Not verified

- Live gate cases: none run on this text.
- A live PASS from the reviewer, and the receipt written from it by a real lead.
- The installed `spec-reviewer` agent type after this change; sessions started before the fast-forward may hold the old text.
- `spec-lead` as a real main session.
- Codex: no session run. Role, sandbox and policy are static reads plus `test-codex-harness.py`.
- LD-596, LD-578, LD-580, LD-387 and LD-380 comparisons.
- Reviewer false-positive rate. Two earlier runs and this one all returned FAIL on small fixtures.
- The relocation proposal: not re-reviewed here; the earlier report covers it.

## 10. Next steps

1. Decide §8.1, then §8.2.
2. Run one real ticket with plain `/spec` in a new session. Record review loops, findings you reject, receipt shape failures, tokens and wall time.
3. Run the `spec-lead` smoke test and one Codex `$spec` to the receipt.
4. Give the candidate to Astra.
5. Record the ADR when you accept the approach.
