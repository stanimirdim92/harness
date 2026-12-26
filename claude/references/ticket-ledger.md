# Open items and the ticket ledger

The register for work the spec, plan and todo do not track, and the check that
keeps the four files in agreement. `/review` and `/release` run the check; every
session writes to the register.

The spec, plan and todo are checked when `/spec` and `/plan` write them. Work
after that can leave them behind without any gate noticing:

- a decision added in conversation;
- a gap deferred "for /review";
- a commit made outside `/build`;
- a failing test or question known only in chat.

LD-365 lost three weeks to this (`../../docs/adr/0088-ticket-ledger-check.md`).

**The register.** `docs/tickets/[TICKET]/[TICKET]-open.md` holds every item the other three
files do not track. Its shape is in `templates/open-items.md`. Create it with
the first item. Write an item there when it appears, not only into the chat or
a compaction summary.

- Each item names the job, class, command or file it is about. A reader who
  has only the row must know what it means.
- A plan or todo line that defers work ("known gap", "deferred", "follow-up",
  "for /review") names the `OPEN-###` id that tracks it.
- A commit made in conversation, outside every stage, that changes more than
  the ticket's docs gets an `unplanned commit` item that names its short sha.
  A behavior change also gets a `DEC-###` in the spec, and the plan goes to
  `Needs replan` unless it is an owner amendment (`spec-quality-gates.md` §2).
- A commit that a stage makes is recorded by that stage and gets no item:
  a task commit, a review fix or verify fix whose `Task:` trailer names the
  finding or `REQ` ids, and the docs commit of a stage (spec, plan, todo,
  open items, receipts, review SARIF).
- A DEC that changes an earlier DEC or a Boundaries `Never:` rule says so in an
  `Amends:` line that names the rule.
- When a ruling replaces an earlier one, find the code, migrations and tests
  written for the earlier ruling. Remove what the new ruling makes unnecessary
  in the same change, or add an item that names it.

**Commits.** A stage commits the ticket's docs once, at its end, before it
reports: the spec, plan, todo, open items and review SARIF it changed, in one
commit (ADR 0155). Do not commit each owner ruling or ledger item on its own.
A ruling recorded between stages waits, uncommitted, for the next stage's
docs commit. An owner amendment is the exception: the plan pins a spec
commit, so commit the amended spec at once. When that stage needs a clean tree before it starts, it first
commits the waiting docs in one commit. Code and test commits stay as `/build`
and `/test` make them.

**The check.** `check-ledger.py` compares the four files, the plan's spec pin
and the branch's commits:

```bash
python3 ~/.claude/skills/spec-driven-development/scripts/check-ledger.py <TICKET>
```

`/review` runs it, and `/release` runs it with `--ship`, which requires
committed records, approved spec and plan, an exact pin, no `Open` items and
a Done packet for each active task. Each approval header and task ID must
be unique within its record. Keep at least one active task. Each superseded
task must lead to an active replacement. For external packets follow `/release` §1.
Run it after any work outside the pipeline, before the session ends.
