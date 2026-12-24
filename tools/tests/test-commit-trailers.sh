#!/usr/bin/env bash
# Fixture tests for claude/hooks/require-commit-trailers.sh.
#
# Every case is (command, expected decision). The allow cases matter as much
# as the deny ones: the hook runs on every Bash call an executor makes, and a
# hook that blocks an ordinary command or a message-reusing commit stops a
# build for nothing.
#
# Run: tools/tests/test-commit-trailers.sh
set -uo pipefail

HOOK="${HOOK:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../../claude/hooks" && pwd)/require-commit-trailers.sh}"
command -v jq >/dev/null || { echo "test-commit-trailers: jq is required" >&2; exit 1; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
printf 'Rank the feed\n\nRefs: LD-442\nTask: T002\n' > "$TMP/good.txt"
printf 'Rank the feed\n' > "$TMP/bad.txt"

PASS=0; FAIL=0
run() {  # expected command
  local expected="$1" cmd="$2" out decision
  out="$(jq -n --arg c "$cmd" --arg d "$TMP" '{tool_input: {command: $c}, cwd: $d}' | bash "$HOOK")"
  decision="$(jq -r '.hookSpecificOutput.permissionDecision // "allow"' <<<"${out:-{\}}")"
  if [ "$decision" = "$expected" ]; then PASS=$((PASS + 1))
  else FAIL=$((FAIL + 1)); echo "FAIL expected $expected, got $decision: $cmd"; fi
}

# deny: a new message without Refs:
run deny  'git commit -m "Rank the feed"'
run deny  'git commit -qm "Rank the feed"'
run deny  'git -C /repo commit -m "Rank the feed" -m "Task: T002"'
run deny  'git commit -F bad.txt'
run deny  "git commit --file=$TMP/bad.txt"
run deny  'git commit -m "Refs: see the ticket"'
run deny  'git add -A && git commit -m "Rank the feed"'
# deny: the same commit through an alias, an attached message, or beside a
# flag that only looks like a reuse flag
run deny  'git ci -m "Rank the feed"'
run deny  'git vin -m "Rank the feed"'
run deny  'git commit -m"Rank the feed"'
run deny  'git commit -am"Rank the feed"'
run deny  'git commit -m "support the -c flag"'
run deny  'tar -C out -xf a.tar && git commit -m "Rank the feed"'
run deny  'git commit -m "Rank the feed" --no-edit'
# deny: every commit in the command is read, and message text is not a commit
run deny  "git commit -m \"\$(cat <<'EOF'
Fix the git commit hook
EOF
)\""
run deny  'git commit -m "Rank the feed" && git commit --amend --no-edit'
run deny  'echo git commit; git commit -m "Rank the feed"'
# deny: a Refs: in another command is not this commit's trailer
run deny  'git commit -m "Rank the feed" && echo "Refs: LD-442"'
run deny  'echo "Refs: LD-442"; git commit -m "Rank the feed"'
run deny  'git commit -m "Rank the feed" && git commit -m "Next" -m "Refs: LD-442"'

# allow: trailers present, in every way a message is passed
run allow 'git commit -m "Rank the feed" -m "Refs: LD-442
Task: T002"'
run allow "git commit -m \"\$(cat <<'EOF'
Rank the feed

Refs: LD-442
Task: T002
EOF
)\""
run allow "git commit -m \"\$(cat <<'EOF'
Say \"done; next\" (twice)

Refs: LD-442
EOF
)\""
run allow 'git add -A && git commit -m "Rank; then sort | filter" -m "Refs: LD-442" && git status'
run allow 'git commit -F good.txt'
run allow "git commit --file $TMP/good.txt"
run allow 'git commit -m "test: pin Latest order" -m "Refs: LD-441"'

# A target with no tracker key has a hyphenated short name (intake §Target)
run allow 'git commit -m "Rank the feed" -m "Refs: TICKER-READ"'
run allow 'git commit -m "Rank the feed" -m "Refs: TICKER-READ
Task: T002"'
run allow 'git commit -m "Rank the feed" -m "Refs: export-retry"'
run allow 'git commit -m "Rank the feed" -m "Refs: TICKER-READ, LD-731"'
run deny  'git commit -m "Rank the feed" -m "Refs:"'
run deny  'git commit -m "Rank the feed" -m "Refs: LD-"'
run deny  'git commit -m "Rank the feed" -m "Refs: follow-up of the ticket"'

# allow: no new message, or nothing this hook can read
run allow 'git commit --amend --no-edit'
run allow 'git commit --fixup HEAD~1'
run allow 'git commit -C HEAD'
run allow 'git commit'
run allow 'git commit -F -'
run allow 'git commit -F missing.txt'
run allow 'git viaa --no-edit'
run allow 'git commit --amend --no-edit && ls -m'

# allow: not a commit
run allow 'git status'
run allow 'git log --grep "commit -m"'
run allow 'composer test'
run allow 'echo "git commit -m x" > notes.txt && git tag v1'

# The trailer block must parse: a blank line between Task: and Co-Authored-By:
# leaves Refs: in the body, where `git interpret-trailers --parse` and
# recall.py --trailer-only cannot see it (LD-706, 7fb5fefa2).
printf 'Rank the feed\n\nRefs: LD-442\nTask: T002\n\nCo-Authored-By: A <a@b.c>\n' > "$TMP/split.txt"
printf 'Rank the feed\n\nRefs: LD-442\nTask: T002\nCo-Authored-By: A <a@b.c>\n' > "$TMP/joined.txt"
SPLIT_HEREDOC="git commit -m \"\$(cat <<'EOF'
Rank the feed

Refs: LD-442
Task: T002

Co-Authored-By: A <a@b.c>
EOF
)\""
JOINED_HEREDOC="git commit -m \"\$(cat <<'EOF'
Rank the feed

Refs: LD-442
Task: T002
Co-Authored-By: A <a@b.c>
EOF
)\""
run deny  "$SPLIT_HEREDOC"
run deny  'git commit -m "Rank the feed" -m "Refs: LD-442" -m "Co-Authored-By: A <a@b.c>"'
run deny  'git commit -F split.txt'
run allow "$JOINED_HEREDOC"
run allow 'git commit -m "Rank the feed" -m "Refs: LD-442
Co-Authored-By: A <a@b.c>"'
run allow 'git commit -F joined.txt'

# --trailer-block: every session checks the block, but needs no Refs:.
run_block() {  # expected command
  local expected="$1" cmd="$2" out decision
  out="$(jq -n --arg c "$cmd" --arg d "$TMP" '{tool_input: {command: $c}, cwd: $d}' | bash "$HOOK" --trailer-block)"
  decision="$(jq -r '.hookSpecificOutput.permissionDecision // "allow"' <<<"${out:-{\}}")"
  if [ "$decision" = "$expected" ]; then PASS=$((PASS + 1))
  else FAIL=$((FAIL + 1)); echo "FAIL --trailer-block expected $expected, got $decision: $cmd"; fi
}
run_block deny  "$SPLIT_HEREDOC"
run_block deny  'git commit -F split.txt'
run_block allow "$JOINED_HEREDOC"
run_block allow 'git commit -m "Rank the feed"'
run_block allow 'git commit -m "Rank the feed" -m "Co-Authored-By: A <a@b.c>"'
run_block allow 'git status'

echo "test-commit-trailers: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
