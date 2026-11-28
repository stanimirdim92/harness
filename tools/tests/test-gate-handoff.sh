#!/usr/bin/env bash
set -euo pipefail
helper="$(cd "$(dirname "$0")/../.." && pwd)/claude/skills/code-review-and-quality/scripts/gate-handoff.py"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
git init -qb main "$scratch/repo"
cd "$scratch/repo"
git -c user.name=test -c user.email=test@example.org commit -qm baseline --allow-empty
git worktree add -qb other "$scratch/other"
handoff() { python3 "$helper" "$@"; }

for stage in build test review release; do
  printf 'Complete %s report\nEvidence from the candidate\n' "$stage" > "$scratch/expected"
  handoff save LD-598 "$stage" < "$scratch/expected"
  handoff read LD-598 "$stage" > "$scratch/read"
  diff -u "$scratch/expected" "$scratch/read"
done
test -z "$(git status --porcelain)"
if handoff read LD-666 build; then exit 1; fi
if (cd "$scratch/other" && handoff read LD-598 build); then exit 1; fi
git switch -qc alternate
if handoff read LD-598 build; then exit 1; fi
git switch -q main
git -c user.name=test -c user.email=test@example.org commit -qm repair --allow-empty
handoff read LD-598 test >/dev/null 2>"$scratch/warning"
grep -q 'HEAD changed' "$scratch/warning"
echo 'VERIFY BLOCKED' | handoff save LD-598 test
if handoff save LD-598 test </dev/null; then exit 1; fi
test "$(handoff read LD-598 test)" = 'VERIFY BLOCKED'
echo 'Gate handoff checks passed.'
