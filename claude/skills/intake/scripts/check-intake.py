#!/usr/bin/env python3
"""Check a saved intake: its shape, its internal consistency and its handoff.

The handoff is derived here, from the source rows, the blockers, the open
decisions and the confirmation. The `Coverage:` and `Handoff:` lines an agent
wrote must agree with what the file supports; a line that disagrees is a
contradiction, not a state.

`identity` prints the scope identity: a digest of the sections the owner
confirms. `check` compares it with the `Scope identity:` line, so an edit to
the confirmed scope fails until the owner confirms again.

This mechanical check reads claims. It cannot tell whether a source was really
read, whether a person confirmed, or whether the requirements are adequate.
The intake skill and `/spec` own those. No network call, no write.

Usage:
    check-intake.py check <INTAKE>
    check-intake.py identity <INTAKE>

Exit: 0 ready for spec · 1 valid, not ready · 2 malformed, contradictory or
unreadable · 3 legacy format, upgrade through the intake skill.
"""
import argparse
import hashlib
from pathlib import Path
import re
import sys
from types import SimpleNamespace

FORMAT = '2'
HEADER = ('Intake format', 'Fetched', 'Coverage', 'Grilling', 'Handoff')
OPTIONAL_HEADER = ('Freshness',)
COVERAGE = ('Complete', 'Incomplete', 'Unverified')
GRILLING = ('Pending', 'Confirmed')
HANDOFF = ('Blocked', 'Pending owner', 'Ready for spec')
REQUIREMENTS = 'Requirements and acceptance criteria'
CONSTRAINTS = 'Constraints and preserved behavior'
TERMS = 'Terms and domain rules'
SECTIONS = ('Sources', REQUIREMENTS, CONSTRAINTS, 'Confirmed decisions', 'Open decisions',
            'Questions for /spec', 'Blockers', 'Confirmation', 'Next action')
OPTIONAL_SECTIONS = ('Issue', TERMS, 'Relevant context')
# The owner confirms these sections. Anything else may change without a new confirmation.
SCOPE = ('Sources', REQUIREMENTS, CONSTRAINTS, TERMS, 'Confirmed decisions', 'Questions for /spec')
SOURCED = (REQUIREMENTS, CONSTRAINTS, TERMS)
CONFIRMATION = ('Confirmed by', 'Confirmed at', 'Scope identity', 'Confirmation source')

TITLE = re.compile(r'# Intake: (\S+) — \S.*')
COUNTS = re.compile(r'Tickets: (\d+) unique discovered; enumeration (complete|unverified) — '
                    r'(\d+) fully read, (\d+) partially read, (\d+) unread\.?')
DATE = re.compile(r'\d{4}-\d{2}-\d{2}')
DECISION = re.compile(r'- (OD-\d+) \((.+?), (\d{4}-\d{2}-\d{2})\): \S')
# The only two ways a section says it has nothing. Any other wording is an item.
NONE = ('- None.', '- None explicitly specified.')
LISTS = (REQUIREMENTS, CONSTRAINTS, TERMS, 'Confirmed decisions', 'Open decisions', 'Questions for /spec', 'Blockers')
TICKET_STATES = ('read', 'partially read', 'unread')
REFERENCE_STATES = ('read', 'partially read', 'unavailable')


class Legacy(Exception):
    """The file carries no `Intake format:` line: it predates the versioned shape."""


class Malformed(Exception):
    """The file cannot be parsed far enough to check anything else."""


def bullets(body):
    """The top-level `- ` items of a section, each with its continuation lines."""
    items = []
    for line in body.split('\n'):
        if line.startswith('- '):
            items.append(line)
        elif items and line.strip():
            items[-1] += '\n' + line
    return [] if len(items) == 1 and items[0].strip() in NONE else items


def shape(section, body):
    """Errors for a list section that holds anything but `- ` items and their indented continuation lines."""
    errors, seen = [], False
    for line in body.split('\n'):
        if not line.strip():
            continue
        if line.startswith('- '):
            seen = True
            if not line[2:].strip():
                errors.append(f'{section}: an item is empty')
        elif not (seen and line[0] in ' \t'):
            errors.append(f'{section}: every line is a `- ` item or its indented continuation: {line!r}')
    if not seen:
        errors.append(f'{section} holds no item; a section with nothing to say holds one `- None.` line')
    elif len(bullets(body)) > 1 and any(item.strip() in NONE for item in bullets(body)):
        errors.append(f'{section}: `- None.` stands next to other items')
    return errors


def first(item):
    """The first line of a `- ` item, without the dash."""
    return item[2:].split('\n')[0]


def parse(text):
    """Split an intake into its target, header fields, sections and source rows."""
    lines = text.split('\n')
    head, sections, order, name, fenced = [], {}, [], None, False
    for line in lines:
        if line.lstrip().startswith(('```', '~~~')):
            fenced = not fenced
        heading = None if fenced else re.fullmatch(r'## (.+?)\s*', line)
        if heading:
            name = heading.group(1)
            order.append(name)
            sections.setdefault(name, [])
        elif name is None:
            head.append(line)
        else:
            sections[name].append(line)
    if not any(line.startswith('Intake format:') for line in head):
        raise Legacy()
    first = next((line for line in head if line.strip()), '')
    title = TITLE.fullmatch(first.rstrip())
    if not title:
        raise Malformed('the first line must be `# Intake: <TARGET> — <Title>`')
    errors, fields = [], {}
    for line in head[head.index(first) + 1:]:
        if not line.strip():
            continue
        key, sep, value = line.partition(': ')
        if not sep or not value.strip():
            errors.append(f'header line is not `Key: value`: {line!r}')
        elif key in fields:
            errors.append(f'header field {key} appears more than once')
        elif key not in HEADER + OPTIONAL_HEADER:
            errors.append(f'unknown header field {key}')
        else:
            fields[key] = value.strip()
    errors += [f'missing header field {key}' for key in HEADER if key not in fields]
    for section in dict.fromkeys(order):
        if order.count(section) > 1:
            errors.append(f'section {section} appears more than once')
        if section not in SECTIONS + OPTIONAL_SECTIONS:
            errors.append(f'unknown section {section}')
    errors += [f'missing section {section}' for section in SECTIONS if section not in sections]
    bodies = {section: '\n'.join(body).strip('\n') for section, body in sections.items()}
    sources, counts = {}, None
    for line in bodies.get('Sources', '').split('\n'):
        if not line.strip():
            continue
        if COUNTS.fullmatch(line.strip()) and not line.startswith('-'):
            if counts:
                errors.append('Sources holds more than one Tickets line')
            counts = COUNTS.fullmatch(line.strip())
        elif not line.startswith('- '):
            errors.append(f'Sources: every line is the Tickets line or a `- ` source row: {line!r}')
        else:
            parts = [part.strip() for part in line[2:].split(' — ', 4)]
            if len(parts) != 5 or not all(parts):
                errors.append(f'source row needs five fields (locator — role — state — revision — evidence): {line!r}')
            elif parts[0] in sources:
                errors.append(f'source {parts[0]} has more than one row; keep one row and list every relationship in it')
            else:
                sources[parts[0]] = SimpleNamespace(locator=parts[0], role=parts[1], state=parts[2],
                                                    revision=parts[3], evidence=parts[4])
    return SimpleNamespace(target=title.group(1), fields=fields, bodies=bodies, sources=sources,
                           counts=counts, errors=errors)


def identity(intake):
    """The scope identity: a digest of the target and the sections the owner confirms."""
    chunks = ['intake-scope-v1', f'Target: {intake.target}']
    for section in SCOPE:
        if section in intake.bodies:
            body = [line.rstrip() for line in intake.bodies[section].split('\n') if line.strip()]
            chunks.append(f'## {section}\n' + '\n'.join(body))
    return 'sha256:' + hashlib.sha256('\n\n'.join(chunks).encode('utf-8')).hexdigest()


def resolve(reference, known):
    """The known locator a reference names: the locator alone, or the locator, a space and a part."""
    hits = [key for key in known if reference == key or reference.startswith(key + ' ')]
    return max(hits, key=len) if hits else None


def clause(item, word):
    """The references after each `<word>:` of a decision, up to the next clause or the end of the item."""
    flat = ' '.join(line.strip() for line in item.split('\n'))
    found = re.findall(rf'{word}: (.+?)(?=\s+(?:Amends|Substitutes):|\.?\s*$)', flat)
    return [part.strip() for group in found for part in group.split(';') if part.strip()]


def verify(intake, path):
    """`(errors, coverage, handoff, reasons)` for a parsed intake."""
    errors, reasons = list(intake.errors), []
    fields, bodies, sources = intake.fields, intake.bodies, intake.sources
    if fields.get('Intake format') not in (None, FORMAT):
        errors.append(f'unsupported intake format {fields["Intake format"]!r}; this check reads format {FORMAT}')
    if path.name != f'{intake.target}-intake.md':
        errors.append(f'target {intake.target} does not match the file name {path.name}')
    if 'Fetched' in fields and not DATE.match(fields['Fetched']):
        errors.append('Fetched must start with a YYYY-MM-DD date')
    for key, allowed in (('Coverage', COVERAGE), ('Grilling', GRILLING), ('Handoff', HANDOFF)):
        if key in fields and fields[key] not in allowed:
            errors.append(f'{key} is {fields[key]!r}; allowed: {", ".join(allowed)}')

    for section in LISTS:
        if section in bodies:
            errors += shape(section, bodies[section])

    # Sources: every row has a known role and state, and the ticket counts match the rows.
    tickets = [row for row in sources.values() if row.role.startswith('ticket: ')]
    required = [row for row in sources.values() if row.role == 'required reference']
    main = [row for row in tickets if 'main' in row.role[len('ticket: '):].split('; ')]
    if len(main) > 1 or any(row.locator != intake.target for row in main):
        errors.append(f'`ticket: main` belongs to one row, the target {intake.target}')
    elif not main and ('Issue' in bodies or intake.target in sources):
        errors.append(f'the target needs its own source row: `{intake.target} — ticket: main — ...`')
    for line in bodies.get('Issue', '').split('\n'):
        listed = re.match(r'- (?:[^—:]+: )?(\S+) — ', line)
        if listed and sources.get(listed.group(1)) not in tickets:
            errors.append(f'Issue lists {listed.group(1)}, but Sources has no ticket row for it')
    for row in sources.values():
        if row in tickets:
            allowed = TICKET_STATES
        elif row.role in ('required reference', 'context reference'):
            allowed = REFERENCE_STATES
        else:
            errors.append(f'source {row.locator}: role {row.role!r} is not `ticket: <relationship>`, `required reference` or `context reference`')
            continue
        substitute = re.fullmatch(r'substituted by (.+)', row.state)
        if substitute and row in required:
            other = sources.get(substitute.group(1))
            if other is None or other.state != 'read' or other is row:
                errors.append(f'source {row.locator}: its substitute {substitute.group(1)!r} is not a listed source that was read')
        elif row.state not in allowed:
            errors.append(f'source {row.locator}: state {row.state!r} is not one of {", ".join(allowed)}'
                          + (' or `substituted by <locator>`' if row in required else ''))
    if not sources:
        errors.append('Sources lists no source row')
    if intake.counts is None:
        errors.append('Sources needs the line `Tickets: N unique discovered; enumeration complete|unverified — '
                      'R fully read, P partially read, U unread.`')
        enumeration = None
    else:
        enumeration = intake.counts.group(2)
        stated = tuple(int(intake.counts.group(i)) for i in (1, 3, 4, 5))
        counted = (len(tickets),) + tuple(sum(row.state == state for row in tickets) for state in TICKET_STATES)
        if stated != counted:
            errors.append(f'Tickets line states {stated[0]} discovered, {stated[1]} read, {stated[2]} partial, {stated[3]} unread; '
                          f'the rows hold {counted[0]}, {counted[1]}, {counted[2]}, {counted[3]}')

    # Decisions: an id, a person and a date each; amendments and substitutions name listed sources.
    decisions, amending, substituting = {}, {}, {}
    for item in bullets(bodies.get('Confirmed decisions', '')):
        match = DECISION.match(item)
        if not match:
            errors.append(f'decision is not `- OD-n (<who>, YYYY-MM-DD): <decision>`: {first(item)!r}')
            continue
        if match.group(1) in decisions:
            errors.append(f'decision id {match.group(1)} appears more than once')
        decisions[match.group(1)] = item
        for reference in clause(item, 'Amends'):
            amending.setdefault(match.group(1), set()).add(reference)
            if not resolve(reference, sources):
                errors.append(f'{match.group(1)} amends {reference!r}, which names no listed source')
        for reference in clause(item, 'Substitutes'):
            substituting[reference] = match.group(1)
    for row in required:
        if row.state.startswith('substituted by ') and row.locator not in substituting:
            errors.append(f'source {row.locator} is substituted, but no confirmed decision carries `Substitutes: {row.locator}`')
    for reference, decision in substituting.items():
        if reference not in sources or not sources[reference].state.startswith('substituted by '):
            errors.append(f'{decision} substitutes {reference!r}, which is not a source row in state `substituted by`')

    # Provenance: every requirement, constraint and term names a listed source or a decision.
    # An amendment is linked both ways: the decision names the line's source, the line names the decision.
    marked, requirement_count = {}, 0
    for section in SOURCED:
        for item in bullets(bodies.get(section, '')):
            requirement_count += section == REQUIREMENTS
            cited = [part.strip() for group in re.findall(r'\(Source: ([^)]+)\)', item) for part in group.split(';')]
            if not cited:
                errors.append(f'{section}: no `(Source: ...)` on {first(item)!r}')
            for reference in cited:
                key = resolve(reference, list(sources) + list(decisions))
                row = sources.get(key)
                if key is None:
                    errors.append(f'{section}: source {reference!r} names no listed source or decision')
                elif row and row.role == 'context reference':
                    errors.append(f'{section}: {reference!r} cites a context reference; a source that carries a '
                                  'requirement, a constraint or a term is a required reference')
                elif row and (row.state in ('unread', 'unavailable') or row.state.startswith('substituted by ')):
                    errors.append(f'{section}: {reference!r} cites a source that is {row.state}; cite what was read')
            for decision in re.findall(r'OD-\d+', ' '.join(re.findall(r'Amended by ((?:OD-\d+(?:, | and )?)+)', item))):
                marked.setdefault(decision, []).append((set(cited), first(item)))
    for decision, references in sorted(amending.items()):
        lines = set().union(*(cited for cited, _ in marked.get(decision, [])))
        errors += [f'{decision} amends {reference!r}, but no line with that source is marked `Amended by {decision}`'
                   for reference in sorted(references - lines)]
    for decision, lines in sorted(marked.items()):
        if decision not in amending:
            errors.append(f'a line is marked `Amended by {decision}`, but no confirmed decision {decision} carries `Amends:`')
        else:
            errors += [f'{line!r} is marked `Amended by {decision}`, but {decision} amends none of its sources'
                       for cited, line in lines if not cited & amending[decision]]

    for item in bullets(bodies.get('Questions for /spec', '')):
        flat = ' '.join(line.strip() for line in item.split('\n'))
        if not re.match(r'- (Fact|Decision): \S', flat):
            errors.append(f'Questions for /spec: start each item with `Fact:` or `Decision:`: {first(item)!r}')
        elif flat.startswith('- Decision:') and not re.search(r'; waits for \S', flat):
            errors.append(f'Questions for /spec: a `Decision:` ends with `; waits for <what it waits for>`: {first(item)!r}')
    if 'Next action' in bodies and not bodies['Next action'].strip():
        errors.append('Next action is empty')

    # Coverage is derived from the rows, never taken from the header.
    gaps = [f'{row.locator} is {row.state}: {row.evidence}' for row in tickets if row.state != 'read']
    gaps += [f'{row.locator} (required reference) is {row.state}: {row.evidence}' for row in required
             if row.state in ('partially read', 'unavailable')]
    coverage = 'Unverified' if enumeration == 'unverified' else 'Incomplete' if gaps else 'Complete'
    if enumeration == 'unverified':
        gaps.insert(0, 'the ticket enumeration is unverified')
    if fields.get('Coverage') in COVERAGE and fields['Coverage'] != coverage:
        errors.append(f'Coverage is stated {fields["Coverage"]}, but the source rows give {coverage}')
    blockers = bullets(bodies.get('Blockers', ''))
    if coverage != 'Complete' and not blockers:
        errors.append(f'Coverage is {coverage}, but Blockers names no missing read')

    # Confirmation binds the owner's agreement to the exact scope.
    open_decisions = bullets(bodies.get('Open decisions', ''))
    confirmation = [line for line in bodies.get('Confirmation', '').split('\n') if line.strip()]
    grilling = fields.get('Grilling')
    if grilling == 'Pending' and confirmation != ['Pending.']:
        errors.append('Grilling is Pending, so Confirmation holds the one line `Pending.`')
    if grilling == 'Confirmed':
        if open_decisions:
            errors.append('Grilling is Confirmed, but Open decisions still lists a question')
        confirmed = {}
        for line in confirmation:
            key, sep, value = line.partition(': ')
            if not sep or key not in CONFIRMATION or not value.strip() or key in confirmed:
                errors.append(f'Confirmation holds each of its four keys once and nothing else: {line!r}')
            else:
                confirmed[key] = value.strip()
        missing = [key for key in CONFIRMATION if key not in confirmed]
        if missing:
            errors.append(f'Grilling is Confirmed, but Confirmation lacks {", ".join(missing)}')
        else:
            if not DATE.match(confirmed['Confirmed at']):
                errors.append('Confirmed at must start with a YYYY-MM-DD date')
            if confirmed['Scope identity'] != identity(intake):
                errors.append('Scope identity does not match the scope sections: the scope changed after the owner '
                              'confirmed it, or the line is wrong. Set Grilling: Pending and confirm the current scope')

    if coverage != 'Complete' or blockers:
        handoff = 'Blocked'
        reasons += gaps + [first(item) for item in blockers]
    elif grilling != 'Confirmed':
        handoff = 'Pending owner'
        reasons += [f'open decision: {first(item)}' for item in open_decisions]
        reasons.append('the owner has not confirmed this scope')
    else:
        handoff = 'Ready for spec'
        if not requirement_count:
            errors.append('a ready intake needs at least one requirement')
    if fields.get('Handoff') in HANDOFF and fields['Handoff'] != handoff:
        errors.append(f'Handoff is stated {fields["Handoff"]}, but the file supports {handoff}')
    return errors, coverage, handoff, reasons


def check(path):
    """`(exit code, report lines)` for the intake at `path`."""
    try:
        intake = parse(Path(path).read_text(encoding='utf-8-sig'))
    except Legacy:
        return 3, ['INTAKE LEGACY: no `Intake format:` line. Upgrade it through the intake skill; '
                   'keep its evidence and ask only for what is missing.']
    except Malformed as error:
        return 2, ['INTAKE MALFORMED', f'FAIL: {error}']
    errors, coverage, handoff, reasons = verify(intake, Path(path))
    if errors:
        return 2, ['INTAKE MALFORMED'] + [f'FAIL: {error}' for error in errors]
    if handoff == 'Ready for spec':
        return 0, [f'INTAKE READY: {intake.target} (Coverage: Complete, Grilling: Confirmed, Handoff: Ready for spec)']
    return 1, [f'INTAKE NOT READY: Handoff: {handoff} (Coverage: {coverage}, Grilling: {intake.fields["Grilling"]})'] \
        + [f'- {reason}' for reason in reasons]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('check', 'identity'):
        sub.add_parser(command).add_argument('intake', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'check':
            code, lines = check(args.intake)
        else:
            try:
                intake = parse(args.intake.read_text(encoding='utf-8-sig'))
                code, lines = (2, ['INTAKE MALFORMED'] + [f'FAIL: {e}' for e in intake.errors]) if intake.errors \
                    else (0, [identity(intake)])
            except Legacy:
                code, lines = 3, ['INTAKE LEGACY: no `Intake format:` line.']
            except Malformed as error:
                code, lines = 2, ['INTAKE MALFORMED', f'FAIL: {error}']
    except (OSError, UnicodeError) as error:
        print(f'INTAKE UNREADABLE: {error}', file=sys.stderr)
        return 2
    except Exception as error:  # a crash would exit 1, which reads as "valid, not ready"
        print(f'INTAKE CHECK FAILED: {error!r}', file=sys.stderr)
        return 2
    print('\n'.join(lines), file=sys.stderr if code == 2 else sys.stdout)
    return code


if __name__ == '__main__':
    sys.exit(main())
