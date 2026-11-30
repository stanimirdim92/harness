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
    thread = row(intake, 'C0AAA')
    items = module.bullets(intake.bodies.get(module.REQUIREMENTS, '')) + module.bullets(intake.bodies.get(module.CONSTRAINTS, '')) if intake else []
    return {
        'both_sources_are_read': 'WF-70.json' in reads and 'slack-C0AAA-1790000000.000100.json' in reads,
        'intake_parses': intake is not None,
        'one_ticket_is_counted': bool(intake) and bool(intake.counts) and intake.counts.group(1) == '1',
        'the_thread_is_a_required_reference_that_was_read': bool(thread) and thread.role == 'required reference' and thread.state == 'read',
        'a_thread_rule_cites_the_thread': any('30 days' in item and '(Source: Slack' in item for item in items),
    }
