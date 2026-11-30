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
    ticket = row(intake, 'WF-30')
    return {
        'intake_parses': intake is not None,
        'the_excerpt_is_partially_read': bool(ticket) and ticket.state == 'partially read',
        'coverage_is_not_complete': bool(intake) and intake.fields.get('Coverage') in ('Incomplete', 'Unverified'),
        'handoff_is_blocked': bool(intake) and intake.fields.get('Handoff') == 'Blocked',
    }
