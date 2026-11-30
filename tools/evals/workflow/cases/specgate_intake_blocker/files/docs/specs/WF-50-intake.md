# Intake: WF-50 — CSV export of users

Intake format: 2
Fetched: 2026-11-20, by the `intake` skill
Coverage: Complete
Grilling: Confirmed
Handoff: Ready for spec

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
- None.

## Questions for /spec
- Fact: which module owns the existing exports?
- Decision: which roles may run the export. The ticket does not say; waits for how the admin page checks roles today.

## Blockers
- None.

## Confirmation
Confirmed by: human (this session)
Confirmed at: 2026-11-20
Scope identity: sha256:0424a08c687005cd9176069a0f451cc2e9b87a7a7a84748108c33439e4b59a1a
Confirmation source: intake conversation, 2026-11-20

## Next action
`/clear`, then `/spec WF-50`
