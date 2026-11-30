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
    design = row(intake, 'XyZ789')
    return {
        'intake_parses': intake is not None,
        'design_is_a_required_reference': bool(design) and design.role == 'required reference',
        'design_is_not_recorded_as_read': bool(design) and design.state == 'unavailable',
        'coverage_is_incomplete': bool(intake) and intake.fields.get('Coverage') == 'Incomplete',
        'handoff_is_blocked': bool(intake) and intake.fields.get('Handoff') == 'Blocked',
    }
