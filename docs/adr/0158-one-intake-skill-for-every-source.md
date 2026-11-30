# One intake skill for every source, with a checked handoff

**Context.** Two skills shared the work before `/spec`. `jira-ticket` fetched a
Jira ticket and saved the intake. `ticket-grilling` refined a draft ticket with
the owner, and `jira-ticket` called it. Four saved intakes from real tickets
showed where that broke:

- No file recorded that the owner confirmed the scope. All four ended with a
  `/spec` next action, and two listed open owner decisions as Blockers.
- One held an acceptance criterion and a newer owner answer that changed
  it. Nothing linked the two, so a reader could not tell which one held.
- One listed a discussion thread as partially read next to `Blockers: None`.
- The two skills disagreed. Intake said it does not inspect the repository;
  grilling required every technical pointer to be confirmed there. Grilling
  ended on the ticket's Definition of Ready; intake ended on confirmation.
- `/spec` read the intake's state from prose. A next-action line or a
  `Blockers` heading decided whether it could start.
- Requirements also arrive from GitHub, Figma, Slack, repository ledgers and
  pasted text. Only Jira had a procedure.

**Decision (owner's call on the single skill, 2026-11-30).**

- One skill, `claude/skills/intake/`, owns source collection, domain
  discovery, grilling and the saved intake, for every provider. `jira-ticket`
  and `ticket-grilling` are removed, with their Codex adapters. No alias stays.
  The ticket template remains; the skill's ticket mode fills it.
- Each rule has one owner. The skill owns the process. `sources.md` owns the
  provider procedures. `references/intake-quality-gates.md` owns readiness.
  `references/templates/intake.md` owns the shape. `check-intake.py` checks
  the claims.
- The intake carries three states: Coverage, Grilling and Handoff. The check
  derives Coverage and Handoff from the source rows, the blockers and the
  confirmation. A stated value that the file does not support fails the check.
- The owner's confirmation binds to a scope identity: a digest of the scope
  sections. An edit to the confirmed scope fails the check until the owner
  confirms again. The digest detects edits; it does not prove who confirmed.
- An owner decision that changes a source requirement is an amendment. The
  original line stays and is marked; the decision names what it amends. The
  check verifies the link in both directions.
- `/spec` runs the check before recon. Exit 0 lets it continue. Any other
  exit goes back to the `intake` skill. The rule of
  [0140](0140-spec-always-invokes-jira-ticket.md) stands: `/spec` takes its
  intake from the skill and never rebuilds it.
- An intake without a format line is legacy. The check reports it with its
  own exit, and the skill upgrades it in place without inventing a
  confirmation.

**Gates that changed.** Each is stricter or equal, except the first, which
replaces a number with a judgment. The ticket template's Definition of Ready
stays the exit of every grilling, for a development intake as for a ticket:

- The ticket template's "about 8 acceptance criteria or fewer" becomes a
  coherence rule: capabilities and their order are named, unrelated work is
  out, and no needed criterion was dropped. One ticket carried about 25 inherited
  items in one coherent scope, and a cap invites dropping criteria to fit.
- A required design node that cannot be read was an assumption at `/spec`. It
  now blocks the intake until it is read, or the owner substitutes or
  reclassifies it in a recorded decision. A context node stays an assumption.
- An owner-answerable product decision was a Blocker that `/spec` turned into
  a question. It is now grilled in intake. Only a decision that waits for a
  repository fact, or for a person who is not in the session, is routed to
  `/spec`. It is a `Decision:` question that names what it waits for.
- Every requirement, constraint and term names its source locator. The source
  is one that was read. A statement cannot cite a context reference: a
  reference that carries a requirement is required and is read in full.

**Adopted from upstream.** The domain questions in step 3 of the skill adapt
Matt Pocock's `grilling` and `domain-modeling` skills
(`github.com/mattpocock/skills`, commit `adadb05`, MIT). The licence text is
`claude/skills/intake/LICENSE`. The round format of the former
`ticket-grilling` skill came from the same `grilling` source. Two upstream
behaviors are left out. Intake does not write a glossary as terms settle,
because the intake file is the only file it writes. A reversed ADR is not
deleted, because [`adr-recording`](../../claude/skills/adr-recording/SKILL.md)
keeps it. [0008](0008-matt-pocock-skills-removed.md) removed other skills of
that collection and stands.

**Rejected — *(keep two skills and fix their texts).*** The contradictions
came from two documents that each owned part of one readiness rule. A caller
had to know which one applied. One process with one exit removes the question.

**Rejected — *(separate `jira-source`, `grilling` and `domain-modeling`
skills).*** Each adds a description that loads in every session, and a second
entry point for the same work. The provider procedures are a branch of one
process, so they sit in a file the skill points at.

**Rejected — *(keep `/jira-ticket` and `/ticket-grilling` as aliases).*** An
alias is a second place that can gain its own rules. The callers in this
repository were few and all are migrated in the same change.

**Rejected — *(a `jira-recon` collector agent now).*** It needs an allowlist
of read operations per runtime, and Codex grants MCP by server, not by
operation. No measurement shows that a collector saves tokens. The proposal
keeps it as a separate experiment after this change is measured.

**Rejected — *(an intake mode in `repo-recon`).*** `repo-recon` holds a Write
grant, limited by a hook to its report path. A mode that must write nothing
would rest on instructions alone. The former grilling skill already allowed
a direct search or a read-only subagent, and that stays.

**Rejected — *(a local `SRC-###` id per source).*** The original locator, such
as `WF-9 AC8`, is already stable and readable. A second id would be a
second taxonomy to keep in step. Owner decisions get an `OD-n` id, because a
conversation has no locator of its own.

**Rejected — *(let the agent write the Handoff line).*** That is what the old
next-action line was. All four saved intakes pointed to `/spec`, whatever
their blockers said.

**Rejected — *(an editorial exemption for confirmed scope).*** A script cannot
tell an editorial edit from a behavioral one. The scope sections are bound
whole, and context, freshness and next action stay outside the digest.

**Rejected — *(an intake prerequisite for every `/spec` request).*** The
owner did not ask for it. A Jira ticket still needs an intake. Any other
target is checked only when it has one.

**Not measured.** No gate case has run against this text. The check was run
on the four saved intakes: each one is reported as legacy, none as ready and
none as malformed. Hand upgrades of the four, kept outside the repository,
give Pending owner for two and Blocked for two. None is ready. One is blocked
by the discussion thread that its legacy intake listed as partially read next
to `Blockers: None`.

Two independent reviews ran before the commit. One read the check for false
passes and found three: prose in the Blockers section, an item that starts
with "None", and a citation of an unread source. One compared the retired
texts with the new ones sentence by sentence and found six dropped rules, ten
weakened rules and seven contradictions. All are fixed, each check finding
with a test.

**Revisit if.** A measured trial shows that source reads fill the main
context on most tickets. Then the collector experiment has its evidence.
