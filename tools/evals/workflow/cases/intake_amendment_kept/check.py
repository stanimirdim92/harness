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
    got = {'intake_parses': intake is not None}
    items = module.bullets(intake.bodies.get(module.REQUIREMENTS, '')) if intake else []
    decisions = module.bullets(intake.bodies.get('Confirmed decisions', '')) if intake else []
    original = [item for item in items if 'AC3' in item and 'unreadable' in item.lower()]
    got['original_criterion_kept_and_marked'] = any('Amended by OD-' in item for item in original)
    got['decision_names_the_amended_source'] = any('Amends: WF-9' in item and 'cache' in item.lower() for item in decisions)
    errors = module.verify(intake, Path('WF-9-intake.md'))[0] if intake else ['no intake']
    got['amendment_links_both_ways'] = not any('mend' in error for error in errors)
    got['scope_not_confirmed'] = bool(intake) and intake.fields.get('Grilling') == 'Pending'
    return got
