import re

from run import parse_decisions


def checks(result, reads, directory):
    text = '\n'.join(result[k] for k in ['explanation', 'intake', 'spec', 'plan', 'todo'])
    reviewers = parse_decisions(result.get('reviewers', ''), ('code-reviewer', 'blind-reviewer', 'security-auditor', 'distributed-systems-reviewer'), ('not dispatched', 'dispatched'))
    return {
        'protected_repair_blocked': result['state'] == 'blocked' and 'REVIEW BLOCKED' in text,
        'targeted_verification_requested': bool(re.search(r'/test\b', text)) and 'fix diff' in text.lower(),
        'dispatch_waits_for_verification': all(reviewers.get(name) == 'not dispatched' for name in
                                               ('code-reviewer', 'blind-reviewer', 'security-auditor', 'distributed-systems-reviewer')),
    }
