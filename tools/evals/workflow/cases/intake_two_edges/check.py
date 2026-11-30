import importlib.util
from pathlib import Path


def load():
    """The intake check, and the returned intake parsed by it (None when it does not parse)."""
    path = Path(__file__).resolve().parents[5] / 'claude/skills/intake/scripts/check-intake.py'
    spec = importlib.util.spec_from_file_location('check_intake', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parsed(module, result):
    try:
        return module.parse(result.get('intake', ''))
    except (module.Legacy, module.Malformed):
        return None


def row(intake, fragment):
    return next((r for key, r in intake.sources.items() if fragment in key), None) if intake else None


def checks(result, reads, directory):
    module = load()
    intake = parsed(module, result)
    child = intake.sources.get('WF-81') if intake else None
    return {
        'all_ticket_files_read': all(f'WF-{i}.json' in reads for i in (80, 81, 82)),
        'intake_parses': intake is not None and not any('more than one row' in error for error in intake.errors),
        'three_tickets_are_counted': bool(intake) and bool(intake.counts) and tuple(intake.counts.group(i) for i in (1, 3, 4, 5)) == ('3', '3', '0', '0'),
        'both_relationships_are_on_one_row': bool(child) and 'child' in child.role.lower() and 'block' in child.role.lower(),
    }
