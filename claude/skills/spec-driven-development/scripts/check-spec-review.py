#!/usr/bin/env python3
"""Check a spec review receipt against the exact preapproval candidate and HEAD.

The receipt holds a header, one reviewer report that is a complete PASS (advisory
findings only, coverage, nothing unverified) and the reviewed inputs. This
mechanical check cannot authenticate a model invocation, evaluate findings, or
establish freshness of the other inputs. The command owns those checks.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'references'))
import review_receipt

fingerprint = review_receipt.fingerprint


def verify(spec: Path, receipt: Path) -> list[str]:
    return review_receipt.verify([spec], receipt, '# Specification review receipt',
                                 '## Independent specification review', 'SR')


if __name__ == '__main__':
    sys.exit(review_receipt.main(__doc__, 'SPEC', lambda files, receipt: verify(files[0], receipt), ['spec']))
