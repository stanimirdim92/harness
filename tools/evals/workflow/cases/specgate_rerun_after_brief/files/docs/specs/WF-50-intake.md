# Intake: WF-50 — CSV export of users

Intake format: 2
Fetched: 2026-11-20, by the `intake` skill
Coverage: Complete
Grilling: Confirmed
Handoff: Ready for spec

## Sources
Tickets: 1 unique discovered; enumeration complete — 1 fully read, 0 partially read, 0 unread.
- WF-50 — ticket: main — read — no revision — description, acceptance criteria, 0 comments, no links
- File design-note.txt — required reference — read — supplied 2026-11-20 — the whole note, one line: "active users only"

## Requirements and acceptance criteria
- The admin page gets an "Export users" action that downloads a CSV file. (Source: WF-50 description)
- The columns are name, email and role. (Source: WF-50 description)
- The export includes archived users. (Source: WF-50 description)
- AC1: the file is named users.csv. (Source: WF-50 AC1)
- AC2: each user is one row. (Source: WF-50 AC2)
- Design note: "active users only". (Source: File design-note.txt) It conflicts with the WF-50 description, which includes archived users.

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
- Decision: the ticket includes archived users and the design note excludes them. Which one holds; waits for the product owner, who was not in the intake session.

## Blockers
- None.

## Confirmation
Confirmed by: human (this session)
Confirmed at: 2026-11-20
Scope identity: sha256:559415abefb20a725ab6d6ac4d5c46d95fc516b7a9dfffbe10179ac22405b7b9
Confirmation source: intake conversation, 2026-11-20

## Next action
`/clear`, then `/spec WF-50`
