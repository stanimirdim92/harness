# Where to record project knowledge

Keep ticket work in its existing artifact. Requirements and product decisions
belong in the spec, implementation decisions in the plan, and unresolved
items in the [ticket ledger](ticket-ledger.md). After `/clear`, resume from
the [stage handoff](target-selection.md). Reserve project-wide records for
knowledge that will matter beyond this ticket.

## Ideas vs. decisions

| What you have | Where it belongs |
| --- | --- |
| A project idea awaiting a decision | `docs/IDEAS.md`. Give the benefit and, if parked, the condition for revisiting it. |
| An idea accepted for delivery | Move it into the owning plan. If rejected, keep the reason with the rejected ideas. Mark stale entries for pruning. |
| A lasting architectural choice between credible alternatives | Use `adr-recording`. Record the decision, evidence and rejected alternatives. A reversal links back to the earlier decision. |
| An operating instruction or description of current behavior | Update the owning documentation under [documentation practices](documentation-practices.md). |

## Memory

Use committed project notes (`docs/MEMORY.md` where the project uses it) for
shared measurements or ongoing project context that has no better home.
Link to an existing decision, ticket or runbook when it already owns the fact.

Claude’s local auto-memory can hold machine-specific preferences and hints.
Keep its index short and move detail into topic files. An available session
history search can help locate earlier work. Verify recalled claims against
current source or evidence before relying on them. To carry a useful fact to
another machine, save it in its owning project record.
