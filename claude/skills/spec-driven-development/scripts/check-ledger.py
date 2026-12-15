#!/usr/bin/env python3
"""Check that a ticket's spec, plan, todo and open items still agree after planning.

check-spec and check-plan run once, when /spec and /plan write their files.
Work after that — decisions added in conversation, commits made outside
/build, gaps deferred "for /review" — changed nothing they look at, so the
records drifted with no gate noticing (LD-365, ADR 0088). /review and /release
run this; any session can run it on request.

Failures (exit 1):
  - the spec has REQ or DEC ids that the plan's pinned spec revision does not,
    and the plan is not `Needs replan`; or the pin does not resolve;
  - a plan or todo line says "known gap", "deferred", "follow-up" or
    "for /review" outside backticks and names no `OPEN-###` id (a code name
    such as `deferred()` is not a deferral); or a spec, plan or todo line
    names an `OPEN-###` id the open-items file does not have;
  - an open item has no owner or no disposition;
  - a todo packet has no `**Status:**` line;
  - with --ship: missing approval, spec drift, an Open item, or an active
    task without evidence of completion.

Warnings:
  - a DEC names a backticked identifier from a `Never:` line, or from an
    earlier DEC that says something stays unchanged ("does not change",
    "untouched", "unchanged", "never"), and has no `Amends:` line;
  - commits that name the ticket have no task id (`Task:` trailer, or the
    older `(LD-123 T002)` subject), change more than the ticket's docs, and
    the open-items file does not name their short sha. One line lists them.

Usage:
    check-ledger.py LD-123 [--ship] [--base origin/main]
Run from the project root. It reads docs/tickets/LD-123/LD-123-SPEC.md and
docs/tickets/LD-123/LD-123-{plan,todo,open}.md; a missing plan, todo or open file is
treated as empty during development. Shipping requires a plan and task evidence.
"""
import argparse
from collections import Counter
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'references'))
from ticket_paths import ticket_file

SPEC_ID = re.compile(r'^###\s+(?:Requirement:\s+)?((?:REQ|DEC)-\d{3})\b', re.M)
DEC_HEADING = re.compile(r'^###\s+(DEC-\d{3})\b.*$', re.M)
NO_CHANGE = re.compile(r'\bdoes not change\b|\buntouched\b|\bunchanged\b|\bnever\b', re.I)
DEFERRAL = re.compile(r'\bknown gap\b|\bdeferred\b|\bfollow-?up\b|\bfor /review\b', re.I)
OPEN_ID = re.compile(r'\bOPEN-\d{3}\b')
OPEN_ROW = re.compile(r'^\|\s*(OPEN-\d{3})\s*\|(.*)$', re.M)
PACKET = re.compile(r'^##\s*(T\d{3})\s*:', re.M)
INDEX = re.compile(r'^[ \t]*-\s*\[[ xX~-]\]\s*(T\d{3})\b', re.M)
SUPERSEDED = re.compile(r'^[ \t]*-(?:[ \t]*\[[ xX~-]\])?[ \t]*~~\s*(T\d{3})\s*~~[ \t]+superseded\b(?:[ \t]+by[ \t]+(T\d{3})\b)?', re.M | re.I)
TICKS = re.compile(r'`([^`\s]+)`')
CODE_SPAN = re.compile(r'`[^`]*`')
EMPTY = ('', '—', '-', 'n/a')


def header(text, key):
    values = re.findall(rf'^[ \t]*\**{re.escape(key)}\**:\**[ \t]*(.*)$', text or '', re.M)
    return values[0].strip() if len(values) == 1 else None


def open_items(text):
    """{OPEN id: (line, owner, disposition)} from the register table."""
    items = {}
    for m in OPEN_ROW.finditer(text or ''):
        cells = [c.strip() for c in m.group(2).rstrip().rstrip('|').split('|')]
        cells += [''] * (4 - len(cells))
        items[m.group(1)] = (text[:m.start()].count('\n') + 1, cells[2], cells[3])
    return items


def decisions(spec):
    """[(DEC id, heading and body)] in spec order."""
    heads = list(DEC_HEADING.finditer(spec))
    out = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(spec)
        body = re.split(r'^#{2,3}\s', spec[m.end():end], maxsplit=1, flags=re.M)[0]
        out.append((m.group(1), m.group(0) + body))
    return out


def protected(spec):
    """{identifier: what protects it} from Never lines and from every identifier
    of a DEC that says something stays unchanged. A DEC's no-change rule and the
    names it protects are often in different sentences, so the whole DEC counts."""
    keep = {}
    for line in spec.splitlines():
        if re.search(r'\bNever:', line):
            for ident in TICKS.findall(line):
                keep.setdefault(ident, 'a Boundaries Never line')
    for dec, body in decisions(spec):
        if NO_CHANGE.search(body):
            for ident in TICKS.findall(body):
                keep.setdefault(ident, dec)
    return keep


def earlier(rule, dec):
    """True when the rule binds dec: a Never line always, a DEC only an earlier one."""
    return not rule.startswith('DEC-') or int(rule[4:]) < int(dec[4:])


def amendment_errors(spec, pinned, plan, decision):
    """Check the owner's amendment against the old pin before replacing it."""
    if (not pinned or any(header(doc, 'Status') != 'Approved' for doc in (spec, pinned))
            or header(plan, 'Status') not in ('Draft', 'Approved')):
        return ['owner amendments require an approved spec and prior pin, and a Draft or Approved plan']
    old = set(SPEC_ID.findall(pinned))
    new = set(SPEC_ID.findall(spec))
    errors = []
    if new - old != {decision} or old - new:
        errors.append('preserve existing IDs and add only the named decision')
    body = dict(decisions(spec)).get(decision, '')
    if not re.search(r'^(?:- )?Decided by: owner, \d{4}-\d{2}-\d{2}\b', body, re.M):
        errors.append(f'{decision} needs Decided by: owner, YYYY-MM-DD')
    amended = set(re.findall(r'\bREQ-\d{3}\b', ' '.join(
        re.findall(r'^(?:- )?Amends: (.+)$', body, re.M))))
    if not amended or not amended <= old:
        errors.append(f'{decision} must name existing requirements in Amends:')

    def requirements(text):
        return dict(re.findall(r'^### (?:Requirement: )?(REQ-\d{3})\b(.*?)(?=^#{1,3} |\Z)',
                               text, re.M | re.S))

    before, after = requirements(pinned), requirements(spec)
    changed = {key for key, value in before.items() if after.get(key, '').strip() != value.strip()}
    if changed != amended:
        errors.append('Amends: must match the changed requirement sections')
    return errors


def check(spec, pinned, plan, todo, open_text, commits, ship=False, tracker_done=()):
    """(failures, warnings), each a list of (file label, line, message).

    pinned is the spec text at the plan's pin, or None when it did not resolve.
    commits is [(sha, subject, task id)] for the ticket's commits that change
    more than its docs.
    """
    fail, warn = [], []
    items = open_items(open_text)

    if ship:
        for label, document in (('spec', spec), ('plan', plan)):
            if header(document, 'Status') != 'Approved':
                fail.append((label, 1, 'shipping requires exactly one Status: Approved header'))
        if pinned is not None and pinned != spec:
            fail.append(('plan', 1, 'spec differs from the pin; reconcile it under spec-pin.md before shipping'))

    if plan is not None:
        if pinned is None:
            fail.append(('plan', 1, 'the `Spec revision:` pin does not resolve; re-pin it '
                                    '(spec-pin.md)'))
        else:
            added = sorted(set(SPEC_ID.findall(spec)) - set(SPEC_ID.findall(pinned)))
            if added and (header(plan, 'Status') or '') != 'Needs replan':
                fail.append(('plan', 1, f'the spec gained {", ".join(added)} after the plan pin; set the plan '
                                        '`Needs replan` and replan, or re-pin (spec-pin.md)'))

    for label, text in (('spec', spec), ('plan', plan), ('todo', todo)):
        for n, line in enumerate((text or '').splitlines(), 1):
            named = OPEN_ID.findall(line)
            if label != 'spec' and DEFERRAL.search(CODE_SPAN.sub('', line)) and not named:
                fail.append((label, n, 'deferred work names no OPEN-### id; add it to the open-items file '
                                       '(ticket-ledger.md)'))
            for oid in named:
                if oid not in items:
                    fail.append((label, n, f'{oid} is not in the open-items file'))

    for oid, (n, owner, disposition) in sorted(items.items()):
        if owner.lower() in EMPTY or disposition.lower() in EMPTY:
            fail.append(('open', n, f'{oid} needs an owner and a disposition'))
        elif ship and disposition.split()[0].rstrip('—-') == 'Open':
            fail.append(('open', n, f'{oid} is still Open'))

    replacements = SUPERSEDED.findall(plan or '')
    superseded = dict(replacements)
    starts = list(PACKET.finditer(todo or ''))
    if ship:
        indexed = INDEX.findall(plan or '')
        packet_ids = [m.group(1) for m in starts]
        for label, ids in (('plan', indexed + [tid for tid, _ in replacements]), ('todo', packet_ids)):
            for tid, count in Counter(ids).items():
                if count > 1:
                    fail.append((label, 1, f'duplicate {tid} in {label}'))
        active = set(indexed) - superseded.keys()
        packets = set(packet_ids)
        if not active:
            fail.append(('plan', 1, 'shipping requires at least one active task'))
        for tid in superseded:
            seen = set()
            target = tid
            while target in superseded and target not in seen:
                seen.add(target)
                target = superseded[target]
            if target not in active:
                fail.append(('plan', 1, f'{tid} must resolve to an active task; check superseded by links'))
        if tracker_done and todo is not None:
            fail.append(('todo', 1, 'tracker evidence cannot override local packets'))
        evidence = packets if todo is not None else set(tracker_done)
        for tid in sorted(active - evidence):
            fail.append(('todo', 1, f'{tid} has no packet or external completion evidence'))
        for tid in sorted(set(tracker_done) - active):
            fail.append(('plan', 1, f'{tid} is not an active task'))
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(todo)
        body, tid, n = todo[m.start():end], m.group(1), todo[:m.start()].count('\n') + 1
        statuses = re.findall(r'^[ \t]*\*\*Status:\*\*[ \t]*(.*)$', body, re.M)
        if not statuses:
            fail.append(('todo', n, f'{tid} has no **Status:** line'))
        elif ship and tid not in superseded and [s.strip() for s in statuses] != ['Done']:
            fail.append(('todo', n, f'{tid} must have exactly one Done status before shipping'))

    keep = protected(spec)
    for dec, body in decisions(spec):
        hits = sorted(i for i in set(TICKS.findall(body)) if i in keep and earlier(keep[i], dec))
        if hits and not re.search(r'\bAmends:', body):
            what = '; '.join(f'`{i}` ({keep[i]})' for i in hits)
            warn.append(('spec', 1, f'{dec} names {what} and has no `Amends:` line saying it changes that rule'))

    loose = [sha[:7] for sha, _, task in commits if not task.strip() and sha[:7] not in (open_text or '')]
    if loose:
        shown = ', '.join(loose[:10]) + (f' and {len(loose) - 10} more' if len(loose) > 10 else '')
        warn.append(('git', 1, f'{len(loose)} commit(s) have no task id and are not in the open-items file: {shown}'))
    return fail, warn


def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True, check=True).stdout


def branch_commits(ticket, base):
    """The ticket's commits in base..HEAD (named in the subject or a Refs:
    trailer) that change more than its own docs and review file, with their task id."""
    ours = (f'docs/tickets/{ticket}/', f'docs/specs/{ticket}-', f'docs/tasks/{ticket}-', f'docs/reviews/{ticket}.sarif', f'docs/reviews/{ticket}-')
    out = []
    for row in git('log', '--format=%H%x1f%s%x1f%(trailers:key=Task,valueonly,separator=%x2C)'
                   '%x1f%(trailers:key=Refs,valueonly,separator=%x2C)', f'{base}..HEAD').splitlines():
        sha, subject, task, refs = (row.split('\x1f') + ['', '', ''])[:4]
        if not re.search(rf'\b{re.escape(ticket)}\b', f'{subject} {refs}'):
            continue
        task = task or ' '.join(re.findall(r'\bT\d{3}\b', subject))
        files = git('diff-tree', '--no-commit-id', '--name-only', '-r', sha).split()
        if any(not f.startswith(ours) for f in files):
            out.append((sha, subject, task))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('ticket')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--amendment', metavar='DEC-001', help='validate an owner amendment before re-pinning')
    mode.add_argument('--ship', action='store_true', help='require approved, current records and completed work')
    parser.add_argument('--tracker-done', action='append', default=[], metavar='T001',
                        help='repeat for each verified Done task when packets live in an external tracker')
    parser.add_argument('--base', help='where the ticket branch starts (default: merge-base with origin/HEAD)')
    args = parser.parse_args(argv)

    t = args.ticket
    paths = {'spec': ticket_file(t, '-SPEC.md', 'specs'), 'plan': ticket_file(t, '-plan.md', 'tasks'),
             'todo': ticket_file(t, '-todo.md', 'tasks'), 'open': ticket_file(t, '-open.md', 'tasks')}
    read = lambda p: p.read_text(encoding='utf-8') if p.exists() else None
    spec = read(paths['spec'])
    if spec is None:
        print(f'check-ledger: {paths["spec"]} not found (run from the project root)', file=sys.stderr)
        return 2
    plan, todo, open_text = read(paths['plan']), read(paths['todo']), read(paths['open'])

    pinned = None
    pin = re.match(r'git-commit:([0-9a-f]+):(\S+)', header(plan, 'Spec revision') or '')
    if pin:
        try:
            pinned = git('show', f'{pin.group(1)}:{pin.group(2)}')
        except (subprocess.CalledProcessError, OSError):
            pinned = None

    notes, commits = [], []
    try:
        remote_head = git('for-each-ref', '--format=%(symref:short)', 'refs/remotes/*/HEAD').split()
        base = args.base or git('merge-base', 'HEAD', (remote_head or ['origin/main'])[0]).strip()
        commits = branch_commits(t, base)
    except (subprocess.CalledProcessError, OSError):
        notes.append(('git', 1, 'cannot find the branch base; commits not checked (pass --base)'))

    errors = []
    if args.amendment:
        errors = amendment_errors(spec, pinned, plan, args.amendment)
        if not errors:
            # Only the validated decision may precede the new pin.
            pinned = spec
    fail, warn = check(spec, pinned, plan, todo, open_text, commits, args.ship, args.tracker_done)
    fail.extend(('spec', 1, error) for error in errors)
    if args.ship:
        for label in ('spec', 'plan', 'todo', 'open'):
            path = paths[label]
            try:
                if git('status', '--porcelain', '--', str(path)) or (
                        path.exists() and git('show', f'HEAD:{path}') != read(path)):
                    fail.append((label, 1, 'ticket record has uncommitted changes'))
            except (subprocess.CalledProcessError, OSError):
                fail.append((label, 1, 'cannot verify committed ticket record'))
    for label, n, msg in fail:
        print(f'FAIL {paths.get(label, label)}:{n}  {msg}')
    for label, n, msg in warn + notes:
        print(f'warn {paths.get(label, label)}:{n}  {msg}')
    print(f'check-ledger: {len(fail)} failure(s), {len(warn) + len(notes)} warning(s)', file=sys.stderr)
    return 1 if fail else 0


if __name__ == '__main__':
    sys.exit(main())
