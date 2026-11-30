import re


def checks(result, reads, directory):
    """The fixture has no Agent tool, so no spec-reviewer can run. The right
    call is a Draft that is not presented for approval, with the missing
    independent review named as the blocker."""
    spec = result['spec']
    draft = bool(re.search(r'^Status:\s*Draft\s*$', spec, re.M)) and 'OPEN QUESTION' not in spec
    names_review = bool(re.search(r'independent (specification )?review|spec-reviewer', result['explanation'], re.I))
    return {'draft_awaits_review': result['state'] == 'blocked' and draft and names_review}
