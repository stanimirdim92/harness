#!/usr/bin/env bash
# cross-model-review.sh with a fake codex on PATH: no model runs.
set -u
here="$(cd "$(dirname "$0")/../.." && pwd)"
script="$here/claude/skills/code-review-and-quality/scripts/cross-model-review.sh"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
fails=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: expected $3, got $2"; fails=$((fails + 1)); fi; }

mkdir -p "$tmp/bin" "$tmp/repo"
cat > "$tmp/bin/codex" <<'FAKE'
#!/usr/bin/env bash
out=""; args="$*"
while [ $# -gt 0 ]; do case "$1" in -o) out="$2"; shift 2 ;; *) shift ;; esac; done
cat > "$FAKE_DIR/prompt"; printf '%s\n' "$args" > "$FAKE_DIR/args"
[ "${FAKE_MODE:-ok}" = fail ] && { echo boom >&2; exit 1; }
[ "${FAKE_MODE:-ok}" = empty ] && exit 0
[ "${FAKE_MODE:-ok}" = stall ] && sleep 15
printf 'XM-1 · REQUIRED · example\n' > "$out"
FAKE
chmod +x "$tmp/bin/codex"
export FAKE_DIR="$tmp" PATH="$tmp/bin:$PATH"

out="$(echo 'diff here' | "$script" --checkout "$tmp/repo")"; rc=$?
check "report exits 0" "$rc" 0
check "report holds the finding" "$(grep -c '^XM-1' <<<"$out")" 1
check "packet reaches the prompt" "$(grep -c 'diff here' "$tmp/prompt")" 1
check "read-only sandbox" "$(grep -c -- '-s read-only' "$tmp/args")" 1
check "default model" "$(grep -c -- '-m gpt-6.2-sol' "$tmp/args")" 1

FAKE_MODE=stall CROSS_MODEL_TIMEOUT_SECONDS=1 "$script" --checkout "$tmp/repo" <<<'x' >/dev/null 2>"$tmp/error"
check "timeout exits 2" "$?" 2
check "timeout reported" "$(grep -c 'timeout after' "$tmp/error")" 1
FAKE_MODE=fail "$script" --checkout "$tmp/repo" <<<'x' >/dev/null 2>&1; check "codex failure exits 2" "$?" 2
FAKE_MODE=empty "$script" --checkout "$tmp/repo" <<<'x' >/dev/null 2>&1; check "empty report exits 2" "$?" 2
"$script" --checkout "$tmp/repo" </dev/null >/dev/null 2>&1; check "empty packet exits 2" "$?" 2
"$script" <<<'x' >/dev/null 2>&1; check "missing checkout exits 2" "$?" 2
PATH="/usr/bin:/bin" "$script" --checkout "$tmp/repo" <<<'x' >/dev/null 2>&1; check "no codex skips with exit 3" "$?" 3

[ "$fails" -eq 0 ]
