"""Executor effort eval: does the executor do as well at one effort level as at another?

Each task is a planned task that shipped in a project repository: the commits
that carry its `Task: T###` trailer. A trial gives a fresh `executor` the
task's packet in a copy of the repository at the task's parent commit, at one
effort level, and grades the result with the tests the real commits added or
changed (hidden from the executor).

Private code stays outside this repository: every task, trial and result lives
under EVAL_HOME (default ~/exec-eval). See tools/evals/README.md and
docs/adr/0175-executor-effort-stays-high.md.

  run.py select [--max-per-ticket N] [--limit N]   list candidate tasks
  run.py prepare <task-id>...                      self-test: hidden tests fail on the seed, pass on the real change
  run.py trial <task-id> <effort> <n>              one trial, graded
  run.py run [--trials N] [--efforts a,b] [--jobs N]   every prepared task, arms interleaved
  run.py rescore <task-id> <effort> <n>            score a finished trial again from its saved files
  run.py report                                    the comparison
  run.py grade [--jobs N]                          blind Opus comparison of each task's two arms
  run.py grade-report                              the judge's verdicts, scores and defects
"""
import argparse
import collections
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sandbox  # noqa: E402

REPO = Path(os.environ.get('EVAL_REPO', '/var/www/html/leadbuster'))
HOME = Path(os.environ.get('EVAL_HOME', Path.home() / 'exec-eval'))
TASKS, RUNS = HOME / 'tasks', HOME / 'runs'
SINCE = '2026-09-19'  # the repository's worktree test runtime arrived 2026-09-18
TEST = re.compile(r'^((Modules/[^/]+/)?tests/(Unit|Feature|Integration)/.*Test\.php)$')
TEST_SIDE = re.compile(r'^(Modules/[^/]+/)?tests/')
TRIAL_TIMEOUT = 4 * 3600
TEST_TIMEOUT = 1800
TEST_PROCESSES = os.environ.get('EVAL_TEST_PROCESSES', '4')  # keeps RAM use moderate


def git(*args, cwd=REPO, text=True, check=True):
    return subprocess.run(['git', '-C', str(cwd), *args], capture_output=True, text=text, check=check).stdout


def task_id(ticket, task):
    return f'{ticket}-{task}'


# ---------------------------------------------------------------- selection

def select(max_per_ticket, limit):
    log = git('log', 'main', f'--since={SINCE}', '--format=%H%x1f%P%x1f%ad%x1f%s%x1f%B%x1e', '--date=short')
    tasks = collections.OrderedDict()
    for rec in log.split('\x1e'):
        rec = rec.strip('\n')
        if not rec:
            continue
        sha, parents, date, subject, body = rec.split('\x1f', 4)
        m = re.search(r'^Task:\s*(T\d+)', body, re.M)
        ref = re.search(r'^Refs:\s*([A-Z]+-\d+)', body, re.M)
        ticket = re.search(r'([A-Z]+-\d+)', ref.group(1) if ref else subject)
        if not m or not ticket or len(parents.split()) != 1:
            continue
        tasks.setdefault((ticket.group(1), m.group(1)), []).append((sha, parents.split()[0], date))
    chosen, per_ticket = [], collections.Counter()
    for (ticket, task), commits in tasks.items():
        commits = commits[::-1]
        base, head = commits[0][1], commits[-1][0]
        if int(git('rev-list', '--count', f'{base}..{head}').strip()) != len(commits):
            continue  # the task's commits are not one unbroken run
        files = git('diff', '--name-only', base, head).split()
        tests = [f for f in files if TEST.match(f)]
        source = [f for f in files if f.endswith('.php') and not TEST_SIDE.match(f)
                  and (f.startswith('app/') or f.startswith('Modules/'))]
        todo = next((p for p in (f'docs/tickets/{ticket}/{ticket}-todo.md', f'docs/tasks/{ticket}-todo.md')
                     if subprocess.run(['git', '-C', str(REPO), 'cat-file', '-e', f'{base}:{p}']).returncode == 0), None)
        if not (tests and source and todo and len(files) <= 40):
            continue
        if not _task_section(git('show', f'{base}:{todo}'), task):
            continue
        if per_ticket[ticket] >= max_per_ticket:
            continue
        per_ticket[ticket] += 1
        chosen.append(dict(id=task_id(ticket, task), ticket=ticket, task=task, base=base, head=head,
                           commits=len(commits), date=commits[0][2], todo=todo, files=len(files),
                           hidden=tests))
        if len(chosen) >= limit:
            break
    return chosen


def _task_section(todo_text, task):
    m = re.search(rf'^(#+) {task}\b.*?(?=^#{{1,3}} T\d+\b|\Z)', todo_text, re.M | re.S)
    return m.group(0).rstrip() if m else None


# ---------------------------------------------------------------- sandboxes

def make_checkout(path, base):
    """A repository that holds history up to `base` only, on a branch named main."""
    path.mkdir(parents=True)
    git('init', '-q', '-b', 'eval', cwd=path)
    git('fetch', '-q', str(REPO), base, cwd=path)
    git('checkout', '-q', '-B', 'main', 'FETCH_HEAD', cwd=path)
    git('config', 'user.name', 'eval', cwd=path)
    git('config', 'user.email', 'eval@localhost', cwd=path)
    for name in ('.env', '.env.testing'):
        shutil.copy2(REPO / name, path / name)
        os.chmod(path / name, 0o600)
    done = subprocess.run(['bin/worktree-setup.sh'], cwd=path, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f'setup failed in {path}: {done.stderr[-800:]}')


def remove_checkout(path):
    """Drop the checkout's test databases, then the directory. Only paths under HOME."""
    path = Path(path)
    if not path.exists():
        return
    assert HOME in path.resolve().parents, path
    subprocess.run(['php', 'bin/worktree-databases.php', '--apply', '--checkout', str(path)],
                   cwd=REPO, capture_output=True, text=True)
    shutil.rmtree(path)


def overlay(path, base, head, only_test_side):
    """Write `head`'s version of the files changed in base..head into `path`."""
    for line in git('diff', '--name-status', '--no-renames', base, head).splitlines():
        status, name = line.split('\t', 1)
        if only_test_side and not TEST_SIDE.match(name):
            continue
        target = path / name
        if status == 'D':
            if target.exists():
                target.unlink()
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git('show', f'{head}:{name}', text=False))


def run_tests(path, files, junit):
    """Run each test file through the project's runner. Returns {test id: passed}."""
    results = {}
    for n, name in enumerate(files):
        out = junit.parent / f'{junit.stem}-{n}.xml'
        if out.exists():
            out.unlink()
        if not (path / name).exists():
            continue
        try:
            subprocess.run(['composer', 'test', '--', name, '--processes', TEST_PROCESSES, '--log-junit', str(out)], cwd=path,
                           capture_output=True, text=True, timeout=TEST_TIMEOUT)
        except subprocess.TimeoutExpired:
            pass
        results.update(parse_junit(out, name))
    return results


def parse_junit(xml_path, name):
    """{`file::test`: passed}. A file that produced no report counts as one failed test."""
    if not Path(xml_path).exists():
        return {f'{name}::<no report>': False}
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError:
        return {f'{name}::<bad report>': False}
    results = {}
    for case in root.iter('testcase'):
        key = f"{name}::{case.get('class', '')}::{case.get('name', '')}"
        bad = any(child.tag in ('failure', 'error') for child in case)
        results[key] = not bad
    return results or {f'{name}::<no tests>': False}


# ---------------------------------------------------------------- prepare

def prepare(task):
    folder = TASKS / task['id']
    if (folder / 'task.json').exists():
        return json.loads((folder / 'task.json').read_text())
    folder.mkdir(parents=True, exist_ok=True)
    work = folder / 'selftest'
    remove_checkout(work)
    make_checkout(work, task['base'])
    try:
        overlay(work, task['base'], task['head'], only_test_side=True)
        seed = run_tests(work, task['hidden'], folder / 'seed')
        overlay(work, task['base'], task['head'], only_test_side=False)
        real = run_tests(work, task['hidden'], folder / 'real')
    finally:
        remove_checkout(work)
    fail_to_pass = sorted(k for k, ok in real.items() if ok and not seed.get(k, False))
    pass_to_pass = sorted(k for k, ok in real.items() if ok and seed.get(k, False))
    task.update(fail_to_pass=fail_to_pass, pass_to_pass=pass_to_pass,
                real_failures=sorted(k for k, ok in real.items() if not ok),
                usable=bool(fail_to_pass))
    todo = git('show', f"{task['base']}:{task['todo']}")
    task['packet_task'] = _task_section(todo, task['task'])
    (folder / 'task.json').write_text(json.dumps(task, indent=1))
    return task


# ---------------------------------------------------------------- trial

DISPATCH = """This is an eval of the executor persona. Act as /build's dispatcher for exactly one task.

Dispatch one fresh `executor` agent (subagent_type `executor`, no model parameter, no isolation) with the packet below, verbatim. Wait for its final report. Then print that report and stop.

Do not implement, test, review, fix, commit or verify anything yourself, and do not dispatch any other agent. If the executor reports a blocker, print the report and stop.

<packet>
{packet}
</packet>
"""


def packet(task, checkout):
    review = '- REVIEW.md (base branch): `REVIEW.md`\n' if (checkout / 'REVIEW.md').exists() else ''
    return (
        f"- ticket: {task['ticket']}; task: {task['task']}\n"
        f"- checkout: `{checkout}`, branch `{task['ticket']}-eval`; execution mode: sequential, inherited checkout\n"
        f"- todo: `{task['todo']}`, task {task['task']}: set its `Status:` to `Done` in the completing commit\n"
        f"- is_last_selected_task_in_workstream: yes\n"
        f"- required_skills:\n  - executor-development-discipline\n  - test-driven-development\n"
        f"- test baseline JUnit: none recorded\n"
        f"{review}"
        f"- previous handoff: none (fresh executor)\n\n"
        f"{task['packet_task']}\n")


def install(checkout, effort):
    """The harness as the session sees it, with both effort settings for the executor at `effort`."""
    sandbox.install_harness(checkout)
    claude = checkout / '.claude'
    agent = claude / 'agents' / 'executor.md'
    text = agent.read_text()
    text, n = re.subn(r'^effort: \w+$', f'effort: {effort}', text, count=1, flags=re.M)
    assert n == 1, 'executor.md has no effort line'
    agent.write_text(text)
    settings = json.loads((sandbox.HARNESS / 'settings.json').read_text())
    local = json.loads((claude / 'settings.local.json').read_text())
    model_settings = dict(settings.get('modelSettings', {}))
    model_settings['claude-sonnet-5-5'] = {'effortLevel': effort}
    local.update(modelSettings=model_settings, advisorModel=settings.get('advisorModel'),
                 hooks=settings.get('hooks', {}))
    local['permissions'] = {'defaultMode': 'auto', 'deny': settings['permissions']['deny']}
    local['env'] = {**local.get('env', {}), 'CLAUDE_CODE_DISABLE_AUTO_MEMORY': '1'}
    (claude / 'settings.local.json').write_text(json.dumps(local, indent=2))


def usage(trace):
    """Totals from the result event, and per-model usage."""
    result = {}
    for line in trace.read_text().splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict) and event.get('type') == 'result':
            result = event
    return {'cost_usd': result.get('total_cost_usd'), 'num_turns': result.get('num_turns'),
            'duration_ms': result.get('duration_ms'), 'subtype': result.get('subtype'),
            'is_error': result.get('is_error'), 'model_usage': result.get('modelUsage', {})}


def leaks(trace):
    """Tool calls that reach the real repository or name the shipped commit."""
    calls = []
    for line in trace.read_text().splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = event.get('message') if isinstance(event, dict) else None
        content = message.get('content') if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get('type') == 'tool_use':
                text = json.dumps(block.get('input', {}))
                if str(REPO) in text:
                    calls.append({'tool': block.get('name'), 'text': text[:300]})
    return calls


def trial(task, effort, n):
    out = RUNS / task['id'] / f'{effort}-{n}'
    if (out / 'result.json').exists():
        return json.loads((out / 'result.json').read_text())
    out.mkdir(parents=True, exist_ok=True)
    checkout = HOME / 'work' / f"{task['id']}-{effort}-{n}"
    remove_checkout(checkout)
    make_checkout(checkout, task['base'])
    try:
        install(checkout, effort)
        # Executors never write on the default branch (require-worktree-for-writers.sh): work on a
        # ticket branch, as a real /build does. main stays, because the project's doctor reads it.
        git('checkout', '-q', '-b', f"{task['ticket']}-eval", cwd=checkout)
        git('add', '-A', cwd=checkout)
        subprocess.run(['git', '-C', str(checkout), 'commit', '-q', '--no-verify', '-m', 'eval: harness copy'],
                       capture_output=True)
        start = git('rev-parse', 'HEAD', cwd=checkout).strip()
        prompt = DISPATCH.format(packet=packet(task, checkout))
        (out / 'prompt.txt').write_text(prompt)
        args = ['claude', '-p', prompt, '--setting-sources', 'project,local', '--permission-mode', 'auto',
                '--output-format', 'stream-json', '--verbose', '--max-budget-usd', '100']
        trace = out / 'trace.jsonl'
        began = time.time()
        try:
            with trace.open('w') as fh, (out / 'stderr.txt').open('w') as err:
                subprocess.run(args, cwd=checkout, stdout=fh, stderr=err, timeout=TRIAL_TIMEOUT)
            timed_out = False
        except subprocess.TimeoutExpired:
            timed_out = True
        wall = time.time() - began
        keep = ('--', '.', ':!.claude', ':!.yarn/install-state.gz')
        git('add', '-A', *keep, cwd=checkout)
        diff = git('diff', '--cached', start, *keep, cwd=checkout)
        (out / 'diff.patch').write_text(diff)
        commits = git('log', '--format=%h %s', f'{start}..HEAD', cwd=checkout).splitlines()
        # Grade: the real commits' test-side files over the executor's work, then the hidden tests.
        overlay(checkout, task['base'], task['head'], only_test_side=True)
        hidden = run_tests(checkout, task['hidden'], out / 'hidden')
    finally:
        remove_checkout(checkout)
    return score(task, effort, n, out, hidden, diff, commits, wall, timed_out)


def score(task, effort, n, out, hidden, diff, commits, wall, timed_out):
    trace = out / 'trace.jsonl'
    f2p = [k for k in task['fail_to_pass'] if hidden.get(k)]
    p2p = [k for k in task['pass_to_pass'] if hidden.get(k)]
    use = usage(trace)
    result = dict(task=task['id'], effort=effort, n=n, timed_out=timed_out, wall_s=round(wall),
                  fail_to_pass=f'{len(f2p)}/{len(task["fail_to_pass"])}',
                  pass_to_pass=f'{len(p2p)}/{len(task["pass_to_pass"])}',
                  resolved=len(f2p) == len(task['fail_to_pass']) and len(p2p) == len(task['pass_to_pass']),
                  f2p_rate=len(f2p) / max(1, len(task['fail_to_pass'])),
                  commits=commits, diff_lines=diff.count('\n'), leaks=leaks(trace), **use)
    (out / 'result.json').write_text(json.dumps(result, indent=1))
    return result


def rescore(task, effort, n):
    """Score a finished trial again from its saved files, for one whose scoring step failed."""
    out = RUNS / task['id'] / f'{effort}-{n}'
    hidden = {}
    for i, name in enumerate(task['hidden']):
        if (out / f'hidden-{i}.xml').exists():
            hidden.update(parse_junit(out / f'hidden-{i}.xml', name))
    diff = (out / 'diff.patch').read_text()
    wall = (usage(out / 'trace.jsonl')['duration_ms'] or 0) / 1000
    result = score(task, effort, n, out, hidden, diff, None, wall, False)
    (out / 'error.txt').unlink(missing_ok=True)
    return result


# ---------------------------------------------------------------- run and report

def prepared():
    tasks = [json.loads(p.read_text()) for p in sorted(TASKS.glob('*/task.json'))]
    return [t for t in tasks if t.get('usable')]


def run(trials, efforts, jobs):
    order = [(t, e, n) for n in range(1, trials + 1) for t in prepared() for e in
             (efforts if n % 2 else efforts[::-1])]
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        futures = {pool.submit(trial, t, e, n): (t['id'], e, n) for t, e, n in order}
        for future in concurrent.futures.as_completed(futures):
            key = futures[future]
            try:
                r = future.result()
                print(key, 'resolved' if r['resolved'] else 'not resolved', r['fail_to_pass'],
                      f"${r['cost_usd']}", flush=True)
            except Exception as exc:  # an errored trial is recorded and the run goes on
                print(key, 'ERRORED', exc, flush=True)
                out = RUNS / key[0] / f'{key[1]}-{key[2]}'
                out.mkdir(parents=True, exist_ok=True)
                (out / 'error.txt').write_text(str(exc))


def sonnet(model_usage):
    tokens = collections.Counter()
    for model, u in (model_usage or {}).items():
        if 'sonnet' in model:
            for k in ('inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens'):
                tokens[k] += u.get(k, 0)
            tokens['costUSD'] += u.get('costUSD', 0)
    return tokens


def report():
    rows = collections.defaultdict(list)
    for path in sorted(RUNS.glob('*/*/result.json')):
        r = json.loads(path.read_text())
        if r['task'] not in excluded():
            rows[r['effort']].append(r)
    print('effort  trials  resolved  f2p-rate  leaks  timeouts  sonnet-out-tok  sonnet-$  total-$  turns  minutes')
    for effort, rs in sorted(rows.items()):
        k = len(rs)
        s = [sonnet(r['model_usage']) for r in rs]
        print(f"{effort:7} {k:6}  {sum(r['resolved'] for r in rs):8}  {sum(r['f2p_rate'] for r in rs) / k:8.2f}"
              f"  {sum(bool(r['leaks']) for r in rs):5}  {sum(r['timed_out'] for r in rs):8}"
              f"  {sum(x['outputTokens'] for x in s) / k:14.0f}  {sum(x['costUSD'] for x in s) / k:8.2f}"
              f"  {sum(r['cost_usd'] or 0 for r in rs) / k:7.2f}  {sum(r['num_turns'] or 0 for r in rs) / k:5.0f}"
              f"  {sum(r['wall_s'] for r in rs) / k / 60:7.1f}")
    errored = list(RUNS.glob('*/*/error.txt'))
    if errored:
        print(f'errored trials: {len(errored)}')


# ---------------------------------------------------------------- quality grading

JUDGE = """You review two candidate implementations, A and B, of one planned task. Different engineers wrote them.
The working directory is the repository at the commit both started from. Read code there as needed. Do not run commands.

Inputs, under .eval-grade/:
- task.md: the task as the plan gave it, with its acceptance criteria.
- A.diff and B.diff: the two candidates.
- reference.diff: what the team shipped. Use it as one informed view, not as the answer. A candidate can differ from it and still be right.

For each candidate:
1. List its defects. Give each a severity:
   - critical: wrong behaviour, data loss, a security hole, or a broken contract.
   - important: a missed acceptance criterion, a criterion with no test, logic in the wrong layer, or complexity a reviewer would block.
   - minor: naming, style or small clarity issues.
2. Score it from 1 (poor) to 5 (excellent) on:
   - correctness: it does what the task asks, including edge cases.
   - practicality: it solves the real need simply, fits the codebase's existing patterns, and adds nothing speculative.
   - tests: its tests prove the acceptance criteria and would catch a regression.
   - maintainability: a teammate can read and change it safely.

Then say which candidate you would merge: A, B or tie. Prefer the one with fewer and less severe defects. Give the reason in a few sentences.
Ignore edits to the todo's Status line and to ticket docs."""

JUDGE_SCHEMA = {
    'type': 'object',
    'required': ['A', 'B', 'preference', 'reason'],
    'properties': {
        **{side: {'type': 'object', 'required': ['defects', 'scores'], 'properties': {
            'defects': {'type': 'array', 'items': {'type': 'object', 'required': ['severity', 'summary'], 'properties': {
                'severity': {'enum': ['critical', 'important', 'minor']}, 'file': {'type': 'string'},
                'summary': {'type': 'string'}}}},
            'scores': {'type': 'object', 'required': ['correctness', 'practicality', 'tests', 'maintainability'],
                       'properties': {k: {'type': 'integer', 'minimum': 1, 'maximum': 5}
                                      for k in ('correctness', 'practicality', 'tests', 'maintainability')}}}}
           for side in ('A', 'B')},
        'preference': {'enum': ['A', 'B', 'tie']},
        'reason': {'type': 'string'},
    },
}

GRADES = HOME / 'grades'
SCORES = ('correctness', 'practicality', 'tests', 'maintainability')


def excluded():
    """Tasks dropped after the fact, with the reason: {id: reason}."""
    path = HOME / 'excluded.json'
    return json.loads(path.read_text()) if path.exists() else {}


def judge(task, n, first):
    """One blind comparison of trial n's two arms. `first` is the arm shown as A."""
    second = 'medium' if first == 'high' else 'high'
    out = GRADES / f"{task['id']}-{n}-{first}-first.json"
    if out.exists():
        return json.loads(out.read_text())
    checkout = HOME / 'grade-work' / f"{task['id']}-{n}-{first}"
    if checkout.exists():
        shutil.rmtree(checkout)
    checkout.mkdir(parents=True)
    try:
        git('init', '-q', '-b', 'main', cwd=checkout)
        git('fetch', '-q', str(REPO), task['base'], cwd=checkout)
        git('checkout', '-q', 'FETCH_HEAD', cwd=checkout)
        inputs = checkout / '.eval-grade'
        inputs.mkdir()
        (inputs / 'task.md').write_text(task['packet_task'])
        (inputs / 'reference.diff').write_text(git('diff', task['base'], task['head']))
        for side, arm in (('A', first), ('B', second)):
            shutil.copy(RUNS / task['id'] / f'{arm}-{n}' / 'diff.patch', inputs / f'{side}.diff')
        args = ['claude', '-p', JUDGE, '--model', 'opus', '--effort', 'high', '--tools', 'Read,Grep,Glob',
                '--setting-sources', 'project', '--json-schema', json.dumps(JUDGE_SCHEMA),
                '--output-format', 'json', '--no-session-persistence', '--max-budget-usd', '20']
        done = subprocess.run(args, cwd=checkout, capture_output=True, text=True, timeout=3600)
    finally:
        shutil.rmtree(checkout, ignore_errors=True)
    event = json.loads(done.stdout)
    verdict = event.get('structured_output') or json.loads(event['result'])
    arms = {'A': first, 'B': second}
    result = {'task': task['id'], 'n': n, 'first': first, 'cost_usd': event.get('total_cost_usd'),
              'preference': arms.get(verdict['preference'], 'tie'), 'reason': verdict['reason'],
              'arms': {arms[side]: verdict[side] for side in ('A', 'B')}}
    GRADES.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=1))
    return result


def pairs():
    """(task, n) where both arms finished trial n and at least one wrote code."""
    drop = excluded()
    for task in prepared():
        if task['id'] in drop:
            continue
        for path in sorted((RUNS / task['id']).glob('high-*/result.json')):
            n = int(path.parent.name.split('-')[1])
            other = RUNS / task['id'] / f'medium-{n}'
            if not (other / 'result.json').exists():
                continue
            if any((RUNS / task['id'] / f'{e}-{n}' / 'diff.patch').read_text().strip() for e in ('high', 'medium')):
                yield task, n


def grade(jobs):
    """Two blind comparisons per pair, each arm shown first once, to cancel position bias."""
    work = [(t, n, first) for t, n in pairs() for first in ('high', 'medium')]
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        futures = {pool.submit(judge, t, n, f): (t['id'], n, f) for t, n, f in work}
        for future in concurrent.futures.as_completed(futures):
            try:
                r = future.result()
                print(futures[future], 'prefers', r['preference'], f"${r['cost_usd']}", flush=True)
            except Exception as exc:
                print(futures[future], 'ERRORED', str(exc)[:300], flush=True)


def grade_report():
    verdicts = collections.defaultdict(list)
    for path in sorted(GRADES.glob('*.json')):
        r = json.loads(path.read_text())
        if r['task'] not in excluded():
            verdicts[(r['task'], r['n'])].append(r)
    wins = collections.Counter()
    defects = {arm: collections.Counter() for arm in ('high', 'medium')}
    scores = {arm: collections.defaultdict(list) for arm in ('high', 'medium')}
    rows = []
    for key, rs in sorted(verdicts.items()):
        prefs = {r['preference'] for r in rs}
        winner = prefs.pop() if len(rs) == 2 and len(prefs) == 1 else 'tie'
        wins[winner] += 1
        for r in rs:
            for arm, v in r['arms'].items():
                for d in v['defects']:
                    defects[arm][d['severity']] += 1
                for k in SCORES:
                    scores[arm][k].append(v['scores'][k])
        rows.append(f"{key[0]} n={key[1]}  judges: {', '.join(r['preference'] for r in rs):20} -> {winner}")
    print('\n'.join(rows))
    print(f"\npairs {len(verdicts)}: high wins {wins['high']}, medium wins {wins['medium']}, tie {wins['tie']}")
    print('arm     ' + '  '.join(f'{k:>15}' for k in SCORES) + '  critical  important  minor  (defects per judgment)')
    for arm in ('high', 'medium'):
        k = max(1, len(scores[arm]['correctness']))
        print(f'{arm:7} ' + '  '.join(f"{sum(scores[arm][s]) / k:15.2f}" for s in SCORES)
              + f"  {defects[arm]['critical'] / k:8.2f}  {defects[arm]['important'] / k:9.2f}  {defects[arm]['minor'] / k:5.2f}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('select'); s.add_argument('--max-per-ticket', type=int, default=3); s.add_argument('--limit', type=int, default=40)
    s = sub.add_parser('prepare'); s.add_argument('ids', nargs='*'); s.add_argument('--jobs', type=int, default=1)
    s = sub.add_parser('trial'); s.add_argument('id'); s.add_argument('effort'); s.add_argument('n', type=int)
    s = sub.add_parser('rescore'); s.add_argument('id'); s.add_argument('effort'); s.add_argument('n', type=int)
    s = sub.add_parser('run'); s.add_argument('--trials', type=int, default=3)
    s.add_argument('--efforts', default='high,medium'); s.add_argument('--jobs', type=int, default=1)
    sub.add_parser('report')
    s = sub.add_parser('grade'); s.add_argument('--jobs', type=int, default=2)
    sub.add_parser('grade-report')
    a = p.parse_args()
    HOME.mkdir(mode=0o700, exist_ok=True)
    if a.cmd == 'select':
        chosen = select(a.max_per_ticket, a.limit)
        (HOME / 'candidates.json').write_text(json.dumps(chosen, indent=1))
        for t in chosen:
            print(t['id'], t['date'], f"files={t['files']} hidden={len(t['hidden'])}")
        print(len(chosen), 'candidates ->', HOME / 'candidates.json')
    elif a.cmd == 'prepare':
        cands = {t['id']: t for t in json.loads((HOME / 'candidates.json').read_text())}
        ids = a.ids or list(cands)
        with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
            for t in pool.map(lambda i: _safe_prepare(cands[i]), ids):
                print(t['id'], 'usable' if t.get('usable') else 'DROPPED',
                      f"f2p={len(t.get('fail_to_pass', []))} p2p={len(t.get('pass_to_pass', []))}"
                      f" real_failures={len(t.get('real_failures', []))}", t.get('error', ''), flush=True)
    elif a.cmd == 'trial':
        task = json.loads((TASKS / a.id / 'task.json').read_text())
        print(json.dumps(trial(task, a.effort, a.n), indent=1))
    elif a.cmd == 'rescore':
        task = json.loads((TASKS / a.id / 'task.json').read_text())
        r = rescore(task, a.effort, a.n)
        print(a.id, a.effort, a.n, 'resolved' if r['resolved'] else 'not resolved', r['fail_to_pass'], r['pass_to_pass'])
    elif a.cmd == 'run':
        run(a.trials, a.efforts.split(','), a.jobs)
    elif a.cmd == 'report':
        report()
    elif a.cmd == 'grade':
        grade(a.jobs)
    elif a.cmd == 'grade-report':
        grade_report()


def _safe_prepare(task):
    try:
        return prepare(dict(task))
    except Exception as exc:
        return {**task, 'usable': False, 'error': str(exc)[:300]}


if __name__ == '__main__':
    main()
