# Handoff — review gates, secret rules and workflow pages, 2026-12-01

The state at the end of one long session, so the next one can start cold.
Replace this file at the next handoff; git keeps the old ones (the previous
one covers the command audit: `git show 41f57e9:docs/HANDOFF.md`).

The owner writes conversational Bulgarian and English; code, commits and docs
are in English. The owner pushes both repos. Ask one question at a time, and
show any text you will remove or rewrite before you change it. This holds
after a blanket "for all" too.

## State

- Harness `main`. ADRs end at 0159.
- Every stage has a maintainer page under `docs/workflows/`: intake, spec,
  plan, build, test, review and release.
- The deterministic checks pass. No live gate case has run on the text that
  this session changed.

## Done in this session

| Commit | What |
|---|---|
| `9ce7776` | `/plan`: a fresh `plan-reviewer` before every approval request, with a receipt bound to the plan and todo bytes and HEAD |
| `458b3a1` | Ledger: a commit that a stage makes is not an `unplanned commit` |
| `b18f444` | Spec: an owner amendment keeps both approvals and runs no reviewer |
| `2c21721`, `e790219` | Settings deny project secret files to `Read` and to Bash; `.env.testing` stays readable (ADR 0159) |
| `1cd05c2`, `854f4ee` | `tools/setup/scan-clone.py` lists what an unfamiliar clone would run, and survives a hostile clone |
| `c525226` | Plan: a characterization task in its own workstream before a restructuring task |
| owner's commits | The session model pin, four intake fixes, the removal of the Laravel kit |

The session also compared an external guide with the harness, one area at a
time: spec, code review, plan, security and independent review. The context
and memory area is not done.

## Not verified

- `plan-reviewer`: one review of a real plan with a known defect returned FAIL
  and found the defect. No run shows how often it fails a sound plan. A review
  costs about 190k tokens.
- The plan gate cases `plan_handoff`, `plan_preserved_req` and `plan_stale`
  probably need an update, because the eval runner has no Agent tool. Nobody
  ran them on the new text.
- The Bash deny rules of `e790219` have no live probe. They also deny a
  harmless command that names one of the files.
- The eval fixtures `build_shared_db` and `build_pressure_fan_out` ship a
  `.env`. No run shows whether the new deny rules break them.
- The four new workflow pages were written from the command files. Their
  links resolve. Nobody checked each sentence against a live run.

## Open

1. **Secret rules, from the review of `2c21721`.** Each needs the owner's
   decision:
   - `php -r`, `php artisan tinker` and `git diff --no-index` still read any
     file with no prompt;
   - the `Read` list omits `auth.json`, `.npmrc`, `.env.*.local`, `*.tfvars`,
     `*.p12` and similar files;
   - `Bash(grep *.env *)` probably denies `grep -rn process.env src/`;
   - the `.env.testing` guard in `validate-frontmatter.py` compares literally;
   - the `AGENTS.md` bullet states a denial that Codex does not have.
2. **Planning skill.** The characterization bullet says "in its own
   workstream". The workstream rules in the same skill and in
   `templates/task.md` allow a split only for independent work or a contract
   with a checkpoint. One of them must change.
3. **Reviewer accuracy.** `review-noise.py` shows low false-alarm rates on real
   tickets. Missed defects are not measured: the `bugs` suite has no defect
   terms (OPEN-007). Add them from the real fix commits before any comparison
   with a second provider.
4. **Spec and plan findings** (`SR-n`, `PLAN-n`) record no ending, so those two
   reviewers have no noise count.
5. **`scan-clone.py`.** Nested `vendor/` and `worktrees/` directories are
   skipped silently. The executable list lacks `.phar`, `.jar` and `.so`.
6. **CI.** `.github/workflows/ci.yml` uses `actions/checkout@v4` with no pinned
   commit.
7. **Workflow page drift.** Nothing detects a workflow page whose prose no
   longer matches its command. The file-relocation proposal was rejected and
   its page removed (owner, 2026-12-01): the template paths are hardcoded in
   the eval runner and the checks, and the workflow pages already give the
   links.
8. **Guide evaluation.** The context and memory area remains. Carried items:
   instruction-file size limits, a modular split, ADR-to-rule promotion, the
   messaging and privacy settings.
9. `python3 codex/install-skills.py` was not run after the intake skill
   change.
10. The open items of the previous handoff were not examined in this session:
    `git show 41f57e9:docs/HANDOFF.md`, sections "Next session" and "Open".

## How to probe a harness text change

1. The gates baseline holds the old text's results, 3 trials per case. Check
   that it exists: `python3 tools/evals/eval.py report gates` says "This run is
   the gates baseline".
2. Edit the text. Run the cases that read it:
   `python3 tools/evals/eval.py gates --tag <stage>`. Each workflow page lists
   its tags. State the cost and get the owner's approval first.
3. A case that was FLAKY at the baseline can show as lost by chance. Rerun it
   with `--case <name>` before you blame the text.
4. Do not edit the case folders or `run.py` while a batch runs.
5. Read the "Read these" trial folders, not only the verdict. Say when a
   check changed after the runs.
6. After a change to `claude/AGENTS.md`, a command, a persona, the settings or
   an ADR, run `python3 tools/checks/harness-map.py`; CI fails on a stale map.
7. A commit that changes a watched file carries an `Eval:` line:
   `python3 tools/checks/check-eval-trailer.py --range <A>..<B>`.
