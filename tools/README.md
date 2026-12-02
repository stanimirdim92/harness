# Harness tools

Grouped by what you do with them. Paths below are from the repository root. Each folder has its own README that explains it in plain terms.

| Folder | What it is | When you use it |
| --- | --- | --- |
| `setup/` | `link_dotfiles.sh` — links `claude` and `codex` into `$HOME` | Once per machine, and after adding a synced file; `scan-clone.py` once per unfamiliar clone |
| `run/` | Tools you use during ticket work | When you need them |
| `checks/` | Validators that read the harness files and fail on drift | CI runs them; run one after editing what it guards |
| `tests/` | Self-tests for the hooks, the checks, and the `run/` and `setup/` scripts | CI runs them; run the one for what you changed |
| `evals/` | Scores real tickets against what shipped | After a ticket ships, or after a harness change |

## `run/`

| File | Does | Run |
| --- | --- | --- |
| `run-metrics.sh` | Tokens, batching, large reads and failure signals from a transcript; `--row` prints an observation-log row | `tools/run/run-metrics.sh --help` |

## `checks/` and `tests/`

`checks/README.md` and `tests/README.md` describe the files in each folder.
The Self-tests section of `docs/harness-map.html` lists every CI step; the
page is generated, so it stays current.

Run the checks CI runs from the repository root. The loop skips the steps that
set a `working-directory`; run those from `ci.yml`:

```bash
grep -E '^\s+(run: )?(bash|python3) (tools|codex)' .github/workflows/ci.yml \
  | sed -E 's/^\s+(run: )?//' | while read -r c; do $c >/dev/null 2>&1 && echo "ok   $c" || echo "FAIL $c"; done
```

## `evals/`

`python3 tools/evals/eval.py` is the one entry point. It runs the suites
`gates`, `tasks`, `bugs` and `recall`. Read `evals/README.md` first: it says
when to run each suite and how to read its report.

| Folder | Measures | Costs |
| --- | --- | --- |
| `plan-recall/` | How many of the files a ticket changed its plan named (`eval.py recall`) | Free |
| `review-eval/` | Whether `/review` catches bugs that really shipped (`eval.py bugs`) | One real `/review` per case and trial |
| `workflow/` | The pipeline's decisions on small made-up cases (`eval.py gates`) | Real model runs |
| `archive/spec-eval/` | How close a fresh `/spec` gets to a deployed spec. Frozen: `eval.py` does not run it | One real `/spec` run per ticket |

Their own logic tests (`test_*.py`) run in CI, except those of the archive.

One more eval lives in `../claude/evals/`, because it is public and self-contained:

| Folder | Measures | Costs |
| --- | --- | --- |
| `../claude/evals/add-business/` | The whole pipeline on one full-stack ticket in a sandbox, scored by hidden tests (`eval.py tasks`) | One full pipeline run; its grader self-test runs in CI |
