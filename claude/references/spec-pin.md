# Spec revision pin

A plan records the committed spec it was approved against. Use a commit and
path so the pin survives cloning and pruning (ADR 0049).

**When planning starts**, after confirming `Status: Approved`, require the spec
to be committed with no uncommitted edits, then pin the commit that last
touched it:

```bash
git diff --quiet HEAD -- docs/tickets/[TICKET]/[TICKET]-SPEC.md \
  || echo "spec has uncommitted edits — commit it before planning"
git log -1 --format=%H -- docs/tickets/[TICKET]/[TICKET]-SPEC.md
```

Record it as `Spec revision: git-commit:<sha>:docs/tickets/[TICKET]/[TICKET]-SPEC.md`.

**When checking the pin**, read `git show <sha>:<recorded-path>` and compare
its content with the spec at the current path. A path-only move preserves the pin.

| Comparison | Action |
| --- | --- |
| Identical content, including a path-only move | Proceed with the pinned revision. |
| Editorial change only | Re-pin the committed correction, report it and proceed. |
| Owner amendment under `spec-quality-gates.md` §2 | Run the §2 amendment check against the old pin. Re-pin the committed amendment, update affected criteria and reopen any task that no longer meets them. Report the result. |
| Any other behavior change, or the Status line changed | Stop. Mark the plan Needs replan and the spec Needs reapproval as applicable. |
| Pinned commit unavailable | Mark the plan Needs replan. Confirm unchanged requirements with the owner before re-pinning. |

Report which branch the comparison established. Behavioral changes include
requirements, scenarios, contracts, invariants, boundaries and Change Impact.
