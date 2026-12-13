# Spec and plan review scope

## Caller

Use a fresh reviewer every time. Round one is full. Before editing a
reviewed draft, retain its exact text and fingerprint in the current session.
Use the original edit hunks to produce the diff. No extra receipt is needed.

Round two may focus repository reads on changes only when all of these hold:

- Round one completed all checks with no missing evidence. Its fingerprint
  matches the exact pre-edit files and HEAD. The checkout, source inputs,
  pinned requirements, design and recon evidence are unchanged.
- You can supply the complete candidate diff, including deletions and local
  or external task edits. Use the actual before and after text. A branch diff
  alone can miss uncommitted drafts. If the original is lost, use full review.
- Each previous BLOCKER and REQUIRED has an affected location to recheck.
  Include those locations and relevant source pointers, even for unchanged
  lines. Omit earlier verdicts, proposed fixes and the author's reasoning.
- The edit is local. Changed scope, owner intent, contracts, invariants,
  shared interfaces, task order or unresolved impact require full review.
  Confirming a previously reviewed recommendation preserves its intent.

For focused review send the prior fingerprint, diff and locations alongside
the normal packet. Use paths for available files. Include required external
excerpts once. Afterward match Coverage to every prior blocking location.
A gap makes the report incomplete. Apply the gate's BLOCKED handling.
Keep the existing review count, fingerprint, receipt and approval rules.

## Reviewer

Default to full review. In both modes read the current candidate, apply all
quality gates and check cross-document consistency. In focused mode carry
forward only unaffected repository checks. Independently expand the affected
set from the diff. If a dependency, earlier location or input is uncertain,
switch to full review in this invocation. Missing required evidence blocks PASS.

Group claims by file. Search for symbols and read their enclosing definitions
and relevant callers in bounded ranges. Batch independent lookups. Widen
when context matters. Reuse an observed definition across claims. Avoid
dumping entire source files, generated data or repeated search results.
Keep required full document reads.

In Coverage name the mode, group related IDs and cite evidence once. For
focused review identify the prior fingerprint, locations rechecked and
checks carried forward. Keep findings individually actionable. Omit routine
progress narration and repeated excerpts.
