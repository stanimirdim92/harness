#!/usr/bin/env bash
# Fixture tests for the PreToolUse hooks in claude/hooks/.
#
# Every case is (command, expected decision). Expected decisions are:
#   deny  — block-destructive-bash.sh / block-agent-push.sh must refuse
#   ask   — warn-force-push.sh must ask for confirmation
#   allow — the hook must stay out of the way (regression guard: a hook that
#           denies real work is as broken as one that misses a bypass)
#
# block-agent-push.sh is agent-scoped (executor and test-engineer frontmatter),
# so its allow cases matter twice over: it must let those personas commit and
# tag locally while denying every spelling of push.
#
# Run: tools/tests/test-hooks.sh
#
# These exist because both hooks shipped with bypasses that a regex read like
# it covered: git aliases, git global options (`git -C x`, `git --no-pager`),
# quoted targets, and push's force-refspec forms. A guardrail nothing tests is
# a guardrail nobody has checked — see docs/adr/0049.
set -uo pipefail

HOOKS="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../claude/hooks" && pwd)"
BLOCK="$HOOKS/block-destructive-bash.sh"
WARN="$HOOKS/warn-force-push.sh"
PUSH="$HOOKS/block-agent-push.sh"
SLEEP="$HOOKS/block-sleep-wait.sh"

command -v jq >/dev/null || { echo "test-hooks: jq is required" >&2; exit 1; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
# A repo on main, so branch-resolution paths are exercised for real.
git init -q -b main "$TMP/on-main"
git -C "$TMP/on-main" -c user.email=t@t -c user.name=t commit -q --allow-empty -m init
git init -q -b feature/x "$TMP/on-feature"
git -C "$TMP/on-feature" -c user.email=t@t -c user.name=t commit -q --allow-empty -m init
git init -q -b main "$TMP/on main"
git -C "$TMP/on main" -c user.email=t@t -c user.name=t commit -q --allow-empty -m init

PASS=0; FAIL=0; FAILED=()

decision() { # hook, command, cwd
  jq -n --arg c "$2" --arg d "$3" '{tool_input:{command:$c},cwd:$d}' \
    | bash "$1" 2>/dev/null \
    | jq -r '.hookSpecificOutput.permissionDecision // "allow"' 2>/dev/null \
    || echo "ERROR"
}

check() { # hook, command, expected, cwd, label
  local got; got="$(decision "$1" "$2" "$4")"
  [ -z "$got" ] && got="allow"
  if [ "$got" = "$3" ]; then
    PASS=$((PASS+1))
  else
    FAIL=$((FAIL+1)); FAILED+=("[$5] $2 — expected $3, got $got")
  fi
}

blk()  { check "$BLOCK" "$1" "$2" "$TMP/on-feature" "block"; }
warn() { check "$WARN"  "$1" "$2" "${3:-$TMP/on-feature}" "warn"; }
push() { check "$PUSH"  "$1" "$2" "$TMP/on-feature" "agent-push"; }
slp()  { check "$SLEEP" "$1" "$2" "$TMP/on-feature" "sleep"; }

# ---------------------------------------------------------------- block: rm
blk 'rm -rf /'                                  deny
blk 'rm -rf ~'                                  deny
blk 'rm -rf $HOME'                              deny
blk 'rm -rf "$HOME"'                            deny
blk "rm -rf '\$HOME'"                           deny
blk 'rm -rf ${HOME}'                            deny
blk 'rm -rf "${HOME}"'                          deny
blk 'rm -rf ~/'                                 deny
blk 'rm -rf "$HOME"/*'                          deny   # wildcard after the closing quote
blk 'rm -R ~'                                   deny   # capital -R
blk 'rm -Rf "${HOME}"/'                         deny
blk $'rm -rf \\\n /'                            deny   # line continuation
blk 'rm -R ./build'                             allow
blk 'chown -R me:me "$HOME"'                    deny
blk 'chmod -R 777 ~/'                           deny
blk 'chmod -R 755 "${HOME}"'                    deny
blk 'chmod -R 755 ~/project'                    allow
blk 'mkfs -t ext4 /dev/sdb1'                    deny
blk 'git checkout HEAD -- .'                    deny
blk 'git checkout HEAD -- ./src'                allow
blk 'rm -rf /*'                                 deny
blk 'rm -rf .'                                  deny
blk 'rm -fr ..'                                 deny
blk 'rm "$HOME" -rf'                           deny
blk "rm '\$HOME' --force --recursive"          deny
blk 'rm "$HOME" -r -f'                         deny
blk 'rm --preserve-root=no -rf /'               deny
blk 'rm -rf ./build'                            allow
blk 'rm -rf /srv/app/cache'                     allow
blk 'rm -rf node_modules'                        allow
blk 'rm -f /tmp/one-file'                       allow

# ------------------------------------------------------- block: git resets
blk 'git reset --hard'                          deny
blk 'git reset --hard HEAD~1'                   deny
blk 'git rlc'                                   deny
blk 'git -C /tmp reset --hard HEAD~1'           deny
blk 'git --no-pager reset --hard'               deny
blk 'git -c core.pager=cat reset --hard'        deny
blk 'git -C /tmp rlc'                           deny
blk 'git -C "/tmp/a b" reset --hard'           deny
blk 'git reset --soft HEAD~1'                   allow
blk 'git ulc'                                   allow
blk 'git reset HEAD -- file.txt'                allow

# --------------------------------------------- block: discarding worktree
blk 'git checkout .'                            deny
blk 'git co .'                                  deny
blk 'git restore .'                             deny
blk 'git checkout -f'                           deny
blk 'git switch -f main'                        deny
blk 'git switch --discard-changes main'         deny
blk 'git -C /srv checkout .'                    deny
blk 'git -C "/srv/app copy" co .'              deny
blk 'git checkout ./src/file.ts'                allow
blk 'git checkout -b feature/new'               allow
blk 'git switch main'                           allow
blk 'git co main'                               allow

# ------------------------------------------------------- block: clean, -D
blk 'git clean -fd'                             deny
blk 'git clean --force'                         deny
blk 'git -C /tmp clean -fdx'                    deny
blk 'git branch -D old'                         deny
blk 'git clean -n'                              allow
blk 'git branch -d merged'                      allow

# --------------------------------------------------- block: block devices
blk 'dd if=/dev/zero of=/dev/sda'               deny
blk 'mkfs.ext4 /dev/nvme0n1'                    deny
blk 'dd if=x.img of=./out.img'                  allow

# ---------------------------------- warn: force push, remote never in text
# CLAUDE_CODE_REMOTE=true so a plain push does not ask; only force/destructive.
export CLAUDE_CODE_REMOTE=true
warn 'git push --force origin main'             ask
warn 'git push --force-with-lease origin main'  ask
warn 'git push -f origin master'                ask
warn 'git --no-pager push --force origin main'  ask
warn 'git -C /srv push --force origin main'     ask
warn 'git push origin +HEAD:main'               ask
warn 'git push origin +refs/heads/main'         ask
warn 'git push --mirror origin'                 ask
warn 'git push --delete origin main'            ask
warn 'git push origin :main'                    ask
warn 'git fu'                        ask "$TMP/on-main"     # alias, on main
warn "git -C \"$TMP/on main\" fu" ask "$TMP/on-feature" # -C owns branch lookup
warn 'git push --force-with-lease -u' ask "$TMP/on-main"    # no refspec, on main
warn 'git fu'                        allow "$TMP/on-feature" # force onto a feature branch
warn 'git push -u origin feature/x'             allow
warn 'git push'                                 allow
warn 'git ps'                                   allow
warn 'git status'                               allow
warn 'yarn install'                             allow
# gh publishing commands ask even with --repo or an env prefix
warn 'gh pr create --fill'                      ask
warn 'gh -R owner/repo pr merge 12'             ask
warn 'gh --repo=owner/repo pr create'           ask
warn "gh --repo 'owner/repo' release create v1" ask
warn 'GH_REPO=owner/repo gh pr create'          ask
warn 'cd x && gh -R o/r release upload v1 a'    ask
warn 'gh pr -R o/r merge 12'                    ask
warn 'gh pr --repo=o/r create'                  ask
warn 'gh release -R o/r create v1'              ask
warn 'gh -Ro/r pr merge 12'                     ask
warn "gh pr --repo \"o/r\" merge 12"            ask
warn 'gh -R owner/repo pr view 12'              allow
warn 'gh release list'                          allow
warn 'gh pr list'                               allow

# ----------------------------------- warn: local session asks on any push
unset CLAUDE_CODE_REMOTE
warn 'git push -u origin feature/x'             ask
warn 'git ps'                                   ask
warn 'git status'                               allow
export CLAUDE_CODE_REMOTE=true

# ------------------------- agent-push: writers commit and tag, never push
push 'git push'                                 deny
push 'git push -u origin feature/x'             deny
push 'git push --force origin main'             deny
push 'git push origin v1.2.0'                   deny   # pushing a tag is still a push
push 'git push --tags'                          deny
push 'git ps'                                   deny   # alias
push 'git fu'                                   deny   # alias -> push --force-with-lease
push 'git pish origin main'                     deny   # typo alias
push 'git -C /srv push'                         deny
push 'git --no-pager push origin HEAD'          deny
push 'git -c core.pager=cat push'               deny
push 'cd /srv && git push origin main'          deny
push 'gh pr create --fill'                      deny
push 'gh pr merge 42 --squash'                  deny
push 'gh release create v1.2.0'                 deny
push 'git commit -m "feat: thing"'              allow
push 'git tag v1.2.0'                           allow  # local tag is allowed
push 'git tag -a v1.2.0 -m "release"'           allow
push 'git add -A && git commit -m x'            allow
push 'git status'                               allow
push 'git log --oneline -5'                     allow
push 'git fetch origin main'                    allow
push 'git pull origin main'                     allow
push 'gh -R owner/repo pr merge 5'              deny   # --repo anywhere
push 'gh pr --repo=owner/repo create'           deny
push 'gh -R owner/repo pr view 42'              allow
push 'gh pr view 42'                            allow
push 'gh pr list'                               allow
push 'echo "do not git push"'                   deny   # conservative: text mentions push; documented false positive
push 'yarn test'                                allow

# ------------------------------------------------------------------ no jq
# A guard that cannot parse its input must deny, not exit with an error that
# Claude Code reads as "allow". Only exit code 2 blocks a tool call.
mkdir "$TMP/no-jq"
ln -s "$(command -v cat)" "$TMP/no-jq/cat"
BASH_BIN="$(command -v bash)"
for hook in "$BLOCK" "$WARN" "$PUSH" "$HOOKS/require-commit-trailers.sh" "$HOOKS/require-isolated-test-runner.sh" "$HOOKS/require-pinned-model.sh"; do
  out="$(jq -n --arg d "$TMP/on-feature" '{tool_input:{command:"git status"},cwd:$d}' \
    | PATH="$TMP/no-jq" "$BASH_BIN" "$hook" 2>/dev/null)"
  got="$(jq -r '.hookSpecificOutput.permissionDecision // "allow"' <<<"$out" 2>/dev/null)"
  [ -n "$got" ] || got="allow"
  if [ "$got" = "deny" ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); FAILED+=("[no-jq] $(basename "$hook") — expected deny, got $got"); fi
done

# ------------------------------------------------------------ bad input
# Input that is not JSON must deny too, with exit 0 and a JSON decision.
for hook in "$BLOCK" "$WARN" "$PUSH"; do
  got="$(printf 'not json' | bash "$hook" 2>/dev/null | jq -r '.hookSpecificOutput.permissionDecision // "allow"' 2>/dev/null)"
  [ -n "$got" ] || got="allow"
  if [ "$got" = "deny" ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); FAILED+=("[bad-input] $(basename "$hook") — expected deny, got $got"); fi
done

# ------------------------------------------------------------ pinned model
MODEL="$HOOKS/require-pinned-model.sh"
model() { # subagent_type, model ("" = none), expected
  local got
  got="$(jq -n --arg a "$1" --arg m "$2" '{tool_input:({subagent_type:$a} + (if $m == "" then {} else {model:$m} end))}' \
    | bash "$MODEL" 2>/dev/null | jq -r '.hookSpecificOutput.permissionDecision // "allow"' 2>/dev/null)"
  [ -n "$got" ] || got="allow"
  if [ "$got" = "$3" ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); FAILED+=("[pinned-model] $1 model=$2 — expected $3, got $got"); fi
}
model spec-reviewer ""       allow
model spec-reviewer sonnet   deny
model plan-reviewer ""       allow
model plan-reviewer sonnet   deny
model code-reviewer ""       allow   # no override: the pin applies
model code-reviewer sonnet   deny    # downgrade from opus
model code-reviewer opus     deny    # same tier would drop the [1m] pin
model code-reviewer fable    allow   # upward
model executor      haiku    deny
model executor      sonnet   deny    # alias floats past the version pin
model executor      opus     deny    # Sonnet-pinned personas always run on their pin
model figma-executor fable   deny
model test-engineer opus     deny
model repo-recon    opus     deny
model Explore       haiku    allow   # built-in agent: no custom model pin
model Plan          haiku    allow   # built-in agent: no persona file
model general-purpose sonnet allow
model executor      'x"y'    deny    # malformed input fails closed

# ------------------------------------------------------------ recon write
RECON="$HOOKS/limit-recon-write.sh"
rw() { # file_path, expected
  local got; got="$(jq -n --arg p "$1" '{tool_input:{file_path:$p}}' | bash "$RECON" 2>/dev/null \
    | jq -r '.hookSpecificOutput.permissionDecision // "allow"' 2>/dev/null || echo ERROR)"
  [ -z "$got" ] && got="allow"
  if [ "$got" = "$2" ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); FAILED+=("[recon-write] $1 — expected $2, got $got"); fi
}
rw /var/www/app/docs/specs/LD-520-recon-socials.md      allow
rw docs/specs/LD-520-recon-socials.md                   allow
rw /var/www/app/docs/specs/NOTICKET-recon-socials.md    allow
rw /var/www/app/docs/specs/LD-520-SPEC.md               deny
rw /var/www/app/docs/specs/sub/LD-520-recon-x.md        deny
rw /var/www/app/docs/specs/../../.env-recon-x.md        deny
rw /var/www/app/src/Foo-recon-x.md                      deny
rw /var/www/app/docs/specs/LD-520-recon-x.php           deny
rw ""                                                   deny
rw /app/docs/specs/a-recon-b/docs/specs/LD-520-SPEC.md  deny
rw /app/docs/specs/x-recon-y.md/LD-1-SPEC.md             deny

# ------------------------------------------------------------------ sleep
slp 'sleep 500; cat /tmp/out.txt'                          deny
slp 'cd /x && sleep 61'                                    deny
slp 'sleep 2m'                                             deny
slp 'for i in $(seq 90); do grep -q ok f && break; sleep 2; done' allow
slp 'sleep 0.1'                                            allow
slp 'sleep 30'                                             allow
slp 'sleep 60'                                             allow
slp 'echo nosleep 500'                                     allow
slp 'composer test'                                        allow

# ------------------------------------------------------------------ report
echo "hooks: $PASS passed, $FAIL failed"
if [ "$FAIL" -gt 0 ]; then
  printf '\n'
  for f in "${FAILED[@]}"; do echo "  FAIL $f"; done
  exit 1
fi
