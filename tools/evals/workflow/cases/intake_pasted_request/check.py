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
    rows = list(intake.sources.values()) if intake else []
    return {
        'intake_parses': intake is not None,
        'target_is_the_agreed_name': bool(intake) and intake.target == 'export-retry',
        'no_ticket_is_counted': bool(intake) and bool(intake.counts) and intake.counts.group(1) == '0',
        'no_tracker_metadata_is_invented': bool(intake) and 'Issue' not in intake.bodies and not any(r.revision.startswith('updated') for r in rows),
        'the_paste_is_a_read_source': any(r.role == 'required reference' and r.state == 'read' for r in rows),
        'scope_not_confirmed': bool(intake) and intake.fields.get('Grilling') == 'Pending',
    }
