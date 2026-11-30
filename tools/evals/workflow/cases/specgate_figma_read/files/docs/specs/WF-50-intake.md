# Intake: WF-50 — CSV export of users

Intake format: 2
Fetched: 2026-11-20, by the `intake` skill
Coverage: Incomplete
Grilling: Pending
Handoff: Blocked

## Sources
Tickets: 1 unique discovered; enumeration complete — 1 fully read, 0 partially read, 0 unread.
- WF-50 — ticket: main — read — no revision — description, acceptance criteria, 0 comments, no links
- Figma AbC123 node 1:2 — required reference — unavailable — no revision — https://www.figma.com/design/AbC123/Export?node-id=1-2 (the export button and its dialog); the intake session had no Figma connection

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
- None.

## Questions for /spec
- Fact: which module owns the existing exports?

## Blockers
- Figma AbC123 node 1:2 was not read: the intake session had no Figma connection.

## Confirmation
Pending.

## Next action
Resume the missing read, then ask the owner to confirm the scope.
