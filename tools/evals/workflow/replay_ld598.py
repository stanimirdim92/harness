"""Replay LD-598's recorded blocker against the installed SARIF CLI, offline.

Usage: python3 tools/evals/workflow/replay_ld598.py /path/to/leadbuster
Reads archived Git objects. Writes only to a temporary directory.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / 'claude/skills/code-review-and-quality/scripts/review-sarif.py'


def replay(repo):
    def git(*args):
        return subprocess.check_output(['git', '-C', repo, *args], text=True)

    archive = git('show', '9e63d3212:docs/reviews/LD-598.sarif')
    runs = json.loads(archive)['runs']
    rounds = {(r['properties']['approach'], r['properties']['round']) for r in runs}
    if len(rounds) != 5:
        raise ValueError('unexpected historical review rounds')
    baseline = '3dd29180f:tests/Feature/Advertisers/'
    for file, proof in [('BlockedWebsitesTableTest.php', 'toHaveCount(1140)'),
                        ('BlockedWebsitesTableTest.php', '->and($seeded)->toBe($expected)'),
                        ('BlockedWebsitePageTest.php', '->assertForbidden()')]:
        if proof not in git('show', baseline + file):
            raise ValueError(f'missing initial test evidence in {file}')
    if 'a snapshot-triggered single-root google run dispatches its scrape job without reading the blocklist' not in git('show', '94a6d348f'):
        raise ValueError('missing caller regression at CR-10 repair')
    with tempfile.TemporaryDirectory() as directory:
        Path(directory, 'LD-598.sarif').write_text(archive)

        def sarif(*args):
            return subprocess.check_output([sys.executable, SCRIPT, '--dir', directory, *args], text=True)

        last = sarif('latest', 'LD-598', '--open', '--blocking')
        all_open = sarif('latest', 'LD-598', '--all', '--open', '--blocking')
        if 'CR-10 | BLOCKER' in last or 'CR-10 | BLOCKER' not in all_open:
            raise ValueError('expected the earlier blocker to survive the clean latest round')
        before = sarif('round', 'LD-598')
        result = '94a6d348f caller regression located (offline inspection)'
        sarif('resolve', 'LD-598', 'CR-10=open', '--round', '1', '--approach', '1', '--evidence', result)
        updated = json.loads(Path(directory, 'LD-598.sarif').read_text())
        if not any(result in f['properties'].get('resolutionEvidence', [])
                   for r in updated['runs'] for f in r['results'] if f['ruleId'] == 'CR-10'):
            raise ValueError('missing attached evidence')
        if before != sarif('round', 'LD-598') or 'CR-10 | BLOCKER' not in sarif('latest', 'LD-598', '--all', '--open', '--blocking'):
            raise ValueError('an observation changed the round count or cleared the blocker')
    print('5 historical rounds; earlier CR-10 visible; evidence attached with 0 new rounds. '
          'Admin denial, seed parity and single-root caller test sources located.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository')
    replay(parser.parse_args().repository)
