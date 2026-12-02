# tests — does the harness's own code work?

The harness has real code: hooks that block a dangerous command, scripts that
link files or fetch skills, and the checks in `../checks/`. These are the
tests for that code.

Each test builds a small fake situation, such as a throwaway repository or a
made-up command, and checks that the code reacts correctly. No model runs, and
nothing outside a temporary folder is touched. CI runs all of them on every
push.

The Self-tests section of `docs/harness-map.html` lists every test with its CI
step and what it covers.

Run the one for what you changed, from the repository root:

```bash
bash tools/tests/test-hooks.sh
python3 tools/tests/check-references-test.py
```

To run everything CI runs, see `../README.md`.

The evals in `../evals/` keep their own tests next to their code.
