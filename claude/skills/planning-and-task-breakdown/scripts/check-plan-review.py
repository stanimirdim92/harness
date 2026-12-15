#!/usr/bin/env python3
"""Check a plan review receipt against the exact preapproval candidate and HEAD.

The candidate is the plan and, when the task packets are local, the todo. The
receipt holds a header, one reviewer report that is a complete PASS (advisory
findings only, coverage, nothing unverified) and the reviewed inputs. This
mechanical check cannot authenticate a model invocation, evaluate findings, or
establish freshness of the other inputs. The command owns those checks.

When the plan or todo changes after the second review (`plan-review-gate.md`
§4) the receipt holds that review's report and one disposition per BLOCKER and
REQUIRED finding and per other change. Exit 3 means the owner has not
accepted them yet; exit 0 means the owner has.

Commits after the review that change no path under `## Reviewed inputs` keep
the receipt valid; the plan and todo bytes must still match.

Usage:
    check-plan-review.py fingerprint PLAN [--todo TODO]
    check-plan-review.py check PLAN [--todo TODO] RECEIPT
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'references'))
import review_receipt

fingerprint = review_receipt.fingerprint


def verify(files, receipt: Path) -> list[str]:
    return review_receipt.verify(files, receipt, '# Plan review receipt',
                                 '## Independent plan review', 'PLAN', 'TD', rebind=True)


if __name__ == '__main__':
    sys.exit(review_receipt.main(__doc__, 'PLAN', verify, ['plan', 'todo']))
