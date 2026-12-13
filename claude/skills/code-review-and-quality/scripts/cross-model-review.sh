#!/usr/bin/env bash
# Cross-model review (ADR 0172): the code-reviewer method, run read-only by an
# OpenAI model through the Codex CLI, on the packet /review gives code-reviewer.
# Findings come back numbered XM-#; /review checks each one like any other.
#
#   cross-model-review.sh --checkout DIR < packet.md
#
# CROSS_MODEL and CROSS_MODEL_EFFORT override the model (gpt-6.2-sol, high).
# CROSS_MODEL_TIMEOUT_SECONDS sets the wall-clock limit (default 1800).
# Exit: 0 report printed · 2 the review failed (error, no report) ·
# 3 skipped: codex is not installed, so no model runs.
set -euo pipefail
MODEL="${CROSS_MODEL:-gpt-6.2-sol}"
EFFORT="${CROSS_MODEL_EFFORT:-high}"
checkout=""
while [ $# -gt 0 ]; do
  case "$1" in
    --checkout) checkout="${2:-}"; shift 2 ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "cross-model-review: unknown argument $1" >&2; exit 2 ;;
  esac
done
[ -n "$checkout" ] && [ -d "$checkout" ] || { echo "cross-model-review: --checkout DIR is required" >&2; exit 2; }
command -v codex >/dev/null || { echo "cross-model-review: skipped, codex is not installed" >&2; exit 3; }
packet="$(cat)"
[ -n "$packet" ] || { echo "cross-model-review: the packet on stdin is empty" >&2; exit 2; }

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
{
  printf '%s\n\n' "You are the cross-model reviewer of a code change. Read ~/.claude/agents/code-reviewer.md and follow its review method and report shape. Read ~/.claude/references/findings.md whole: its dispositions and §Reachability decide each finding's disposition. You are read-only: change no file and run no tests. Number every finding XM-1, XM-2, ... in place of CODE-#. Review only the change this packet describes."
  printf '%s\n' "$packet"
} > "$work/prompt"

limit="${CROSS_MODEL_TIMEOUT_SECONDS:-1800}"
if ! [[ "$limit" =~ ^[1-9][0-9]*$ ]]; then
  echo "cross-model-review: expected a positive timeout in seconds" >&2
  exit 2
fi
timer=timeout
command -v timeout >/dev/null || timer=gtimeout
command -v "$timer" >/dev/null || { echo "cross-model-review: requires timeout or gtimeout" >&2; exit 2; }
if "$timer" -k 10s "${limit}s" codex exec -m "$MODEL" -c "model_reasoning_effort=\"$EFFORT\"" -s read-only -C "$checkout" \
    --ephemeral -o "$work/report" - < "$work/prompt" > /dev/null 2> "$work/err"; then
  :
else
  rc=$?
  if [[ "$rc" == 124 || "$rc" == 137 ]]; then
    echo "cross-model-review: timeout after ${limit}s or process killed" >&2
  else
    echo "cross-model-review: codex exec failed" >&2
  fi
  tail -n 5 "$work/err" >&2
  exit 2
fi
[ -s "$work/report" ] || { echo "cross-model-review: codex returned no report" >&2; exit 2; }
printf 'Cross-model reviewer: %s / %s\n\n' "$MODEL" "$EFFORT"
cat "$work/report"
