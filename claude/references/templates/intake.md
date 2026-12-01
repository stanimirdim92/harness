# Intake Template

The saved shape of an intake, format 2. The `intake` skill fills it and
`check-intake.py` reads it, so keep the headings, the header keys and the row
grammar exactly as shown. When an intake is ready is defined in
`../intake-quality-gates.md`.

A fresh `/spec` session starts from this file, and a read-only reviewer
cannot open Jira, Slack or Figma. Keep the source's own wording for
requirement-bearing text, and write out each design text and state a
requirement rests on.

```markdown
# Intake: [TARGET] — [Title]

Intake format: 2
Fetched: [YYYY-MM-DD, and the tool or person the content came from]
Coverage: [Complete | Incomplete | Unverified]
Grilling: [Pending | Confirmed]
Handoff: [Blocked | Pending owner | Ready for spec]

## Issue
[Tracker targets only. Fields and relationship labels that actually exist.]
Status: [status]
Type: [issue type]
Priority: [priority]
Assignee: [assignee or Unassigned]

Children:
- [KEY] — [Type] — [Title] — [Status]

Related:
- [Relationship]: [KEY] — [Title] — [Status]

## Sources
Tickets: [N] unique discovered; enumeration [complete | unverified] — [R] fully read, [P] partially read, [U] unread.
- [locator] — [role] — [state] — [revision] — [evidence]

## Requirements and acceptance criteria
- [Requirement, in the source's wording.] (Source: [locator and part])
- AC1: [criterion] (Source: [KEY] AC1)
- AC2 (failure): [criterion] (Source: [KEY] AC2) Amended by OD-1.
  Effective: [the behavior after the amendment]
- Acceptance criteria: not specified in [KEY]. (Source: [KEY] description)

## Constraints and preserved behavior
- [A limit, an exclusion, or behavior that must stay the same.] (Source: [...])
- None explicitly specified.

## Terms and domain rules
- [Term]: [the accepted meaning in this product]; [existing | new; today: <current behavior>]. (Source: [...])
- [Relationship, lifecycle or invariant]. Example: [record] → [agreed outcome]. (Source: OD-2)

## Relevant context
- [Background, precedents, unconfirmed pointers, proposed glossary or ADR entries, instruction attempts.]

## Confirmed decisions
- OD-1 ([who], [YYYY-MM-DD]): [the decision and the option that lost]. Amends: [locator and part].
- None.

## Open decisions
- [A question the owner can answer now, with the recommended answer.]
- None.

## Questions for /spec
- Fact: [what recon must find]
- Decision: [a choice the owner makes at /spec]; waits for [the repository fact, the person who can answer, or the prototype or measurement].
- None.

## Blockers
- [The source, the read that was attempted and the actual failure.]
- None.

## Confirmation
Confirmed by: [name, or `human (this session)`]
Confirmed at: [YYYY-MM-DD]
Scope identity: [the output of `check-intake.py identity`]
Confirmation source: [where the owner confirmed: this conversation and date, or a message locator]

## Next action
[The missing read, the open question or the confirmation request. When ready: `/clear`, then `/spec [TARGET]`.]
```

## Grammar the check reads

- **Header.** The five keys above, once each. `Freshness:` is the one optional
  key (quality gates, §3).
- **Sections.** Issue, Terms and domain rules and Relevant context are
  optional. Every other section is present once. Next action is never empty.
- **Items.** Requirements, Constraints, Terms, both decision sections,
  Questions for `/spec` and Blockers hold `- ` items only. A continuation line
  is indented. A section with nothing to say holds the one line `- None.` or
  `- None explicitly specified.`; any other wording is an item.
- **Issue.** A tracker target has this section. Each child and related issue
  it lists has a ticket row under Sources.
- **Source rows.** Five fields, separated by ` — `:
  1. the locator, in the form `sources.md` gives for the provider;
  2. the role: `ticket: <relationship>`, `required reference` or
     `context reference`. A ticket's relationships are joined with `; `, for
     example `ticket: child of WF-1; blocks WF-3`. The target's own row is
     `ticket: main`, and one locator has one row;
  3. the state: `read`, `partially read` or `unread` for a ticket;
     `read`, `partially read` or `unavailable` for a reference; a required
     reference may also be `substituted by <locator>`;
  4. the revision the provider gave, as given, or `no revision`;
  5. the evidence: what was read and how the end was reached, or what remains
     and the actual failure.
- **Tickets line.** One line, not a list item. Its counts equal the ticket
  rows.
- **Sources of statements.** Every item under Requirements, Constraints and
  Terms carries `(Source: ...)`. Each source is a locator from the rows or an
  `OD-n` from the decisions, alone or followed by a space and the part. Join
  several with `; `. Cite a source that was read: never a context reference,
  an unread or unavailable source, or the original of a substitution. A ready
  intake holds at least one requirement.
- **Decisions.** `- OD-n (<who>, <date>): <decision>`, in id order. Ids are
  never reused.
- **Amendments.** A decision that changes a source requirement, or answers a
  question the source asks, ends with
  `Amends: <locator and part>`, in the same words as the `(Source: ...)` of
  the line it changes. That line stays, in its own wording, marked
  `Amended by OD-n`, and the effective behavior follows on the same item.
  Both directions are checked, line by line.
- **Questions for `/spec`.** Each starts with `Fact:` or `Decision:`. A
  `Decision:` ends with `; waits for <the fact, the person or the result>`.
- **Confirmation.** While Grilling is `Pending`, the section holds the one
  line `Pending.` After confirmation it holds the four keys, once each, and
  nothing else.
- **File name.** `[TARGET]-intake.md`, with the target of the first line.

## Example of an amendment

```markdown
- AC8 (failure): table unreadable → the import fails with a logged error and
  saves no blocked domain. (Source: WF-9 AC8) Amended by OD-5.
  Effective: the import reads the cached list; it fails only when the cache
  and the table are both unavailable.
```

```markdown
- OD-5 (owner, 2026-11-25): read a cached copy, cleared on every write, over
  failing on any table outage. Amends: WF-9 AC8.
```
