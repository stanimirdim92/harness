# Risk tier and review depth

Single source of truth for the risk tier `/review` records and the depth it
reviews at (ADR 0106). The change sets the tier, not the author, the ticket's
priority, or how small the diff looks.

## Tier

Take the highest tier that matches.

**High**, when the change:

- touches a path in the project's "Always a person" list (`always-person.py`);
- can corrupt, delete, migrate, or reinterpret persistent data;
- alters authentication, authorization, permissions, secrets, cryptography,
  tenant isolation, or another security boundary;
- alters concurrency, retries, idempotency, ordering, delivery, queue
  processing, or job recovery;
- changes a public or shared contract consumed outside this change (an API,
  an event, a file format, a package export);
- touches money, billing, or a flow whose failure has legal or financial
  impact.

**Low**, when every changed file is exempt from `/test`
(`verification-triggers.md`), or the change is user-visible copy, or it is
purely additive behind a feature flag that is off by default.

**Medium**: everything else, which is most product work.

When unsure between two tiers, take the higher.

## Depth

The tier picks the depth. A project can raise the floor with a
`## Review depth` heading in its `REVIEW.md` (`Quick`, `Standard` or `Deep`);
the base branch's value wins over a lower tier, never the reverse. The user can
ask for a deeper review; nobody can ask for a shallower one than the tier.

The depth table describes initial verification and review. Apply `fix-routing.md` to subsequent repairs and evidence attachments.

| | Quick (Low) | Standard (Medium) | Deep (High) |
|---|---|---|---|
| Reviewers | Per `reviewer-triggers.md` | Same | Same |
| Independent check (ADR 0092) | BLOCKER findings | BLOCKERs and REQUIRED findings lacking decisive candidate evidence | BLOCKERs and REQUIRED findings lacking decisive candidate evidence |
| Gap sweep (`/review` §Sweep for gaps) | not run | not run | one fresh `code-reviewer` if a specific high-risk path still lacks review evidence |
| `/test` | per `verification-triggers.md` | per `verification-triggers.md` | required, with mutation evidence for affected behavioral risks (or an evidenced no-target result), and the full suite once when `suite-scope.py` says the change reaches shared code (ADR 0154) |
| `/release` asks the owner to | read the summary | read the diff | read every changed file, and get a second person where the team has one |

Depth never removes a
reviewer that `reviewer-triggers.md` requires.

Do not duplicate this file in `/review`, `/test`, `/release`, or agent
definitions; point to it.
