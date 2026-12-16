#!/usr/bin/env bash
# PreToolUse hook (matcher: Bash). Denies a `sleep` longer than 60 s. A long
# sleep is a blind wait: a background command already notifies when it exits,
# Monitor waits for a condition, and a finite command runs in the foreground
# with a timeout of up to 600000 ms. Short sleeps inside a retry loop pass.
# Exit 0 always; a deny goes out as JSON on stdout.
set -euo pipefail

command -v jq >/dev/null || exit 0
command="$(jq -r '.tool_input.command // empty' 2>/dev/null)" || exit 0
[ -z "$command" ] && exit 0

longest=0
while read -r value unit; do
  seconds="$(awk -v v="$value" -v u="$unit" 'BEGIN {
    m = (u == "m") ? 60 : (u == "h") ? 3600 : (u == "d") ? 86400 : 1
    printf "%d", v * m }')"
  (( seconds > longest )) && longest="$seconds"
done < <(grep -oE '(^|[;&|({[:space:]])sleep[[:space:]]+[0-9]+(\.[0-9]+)?[smhd]?' <<<"$command" \
  | sed -E 's/.*sleep[[:space:]]+([0-9.]+)([smhd]?)$/\1 \2/')

(( longest <= 60 )) && exit 0

jq -n --arg reason "Do not sleep to wait (sleep of ${longest} s). Run a finite command in the foreground with a timeout of up to 600000 ms. A background command notifies you when it exits, so do nothing until then. To wait for a log line or a file, use Monitor." '{
  hookSpecificOutput: {
    hookEventName: "PreToolUse",
    permissionDecision: "deny",
    permissionDecisionReason: $reason
  }
}'
