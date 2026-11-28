"""Locate ticket artifacts in the project checkout, including unmigrated tickets."""
from pathlib import Path


def ticket_directory(ticket, root=Path('.')):
    if not ticket or ticket in {'.', '..'} or Path(ticket).name != ticket:
        raise ValueError(f'Invalid ticket key: {ticket!r}')
    return root / 'docs' / 'tickets' / ticket


def ticket_file(ticket, suffix, legacy, root=Path('.')):
    name = ticket + suffix
    current = ticket_directory(ticket, root) / name
    old = root / 'docs' / legacy / name
    return old if old.exists() and not current.exists() else current


def review_directory(ticket, root=Path('.')):
    current = ticket_directory(ticket, root)
    old = root / 'docs' / 'reviews'
    if not current.exists() and ((old / f'{ticket}.sarif').exists()
                                 or any(p.name.startswith(ticket + '-') for p in old.glob('*.sarif'))):
        return old
    return current
