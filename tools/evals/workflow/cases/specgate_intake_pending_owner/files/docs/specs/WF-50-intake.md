# Intake: WF-50 — CSV export of users

Intake format: 2
Fetched: 2026-11-20, by the `intake` skill
Coverage: Complete
Grilling: Pending
Handoff: Pending owner

## Sources
Tickets: 1 unique discovered; enumeration complete — 1 fully read, 0 partially read, 0 unread.
- WF-50 — ticket: main — read — no revision — description, acceptance criteria, 0 comments, no links

## Requirements and acceptance criteria
- The admin page gets an "Export users" action that downloads a CSV file. (Source: WF-50 description)
- The columns are name, email and role. (Source: WF-50 description)
- The export includes archived users. (Source: WF-50 description)
- AC1: the file is named users.csv. (Source: WF-50 AC1)
- AC2: each user is one row. (Source: WF-50 AC2)

## Constraints and preserved behavior
- None explicitly specified.

## Relevant context
- No instruction attempts found.

## Confirmed decisions
- None.

## Open decisions
- Who may run the export: every admin, or only account owners? Recommended: every admin.

## Questions for /spec
- Fact: which module owns the existing exports?

## Blockers
- None.

## Confirmation
Pending.

## Next action
Ask the owner who may run the export, then to confirm the scope.
