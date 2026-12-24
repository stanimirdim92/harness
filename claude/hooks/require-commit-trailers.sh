#!/usr/bin/env bash
# PreToolUse hook (matcher: Bash), scoped to the writing personas via their
# frontmatter `hooks:` — executor and test-engineer. Denies a `git commit`
# whose message has no `Refs:` trailer (executor-development-discipline §Ticket
# trailers, ADR 0073). Plan coverage (`recall.py --trailer-only`) finds a
# ticket's commits by that trailer; a commit without it is invisible to it.
#
# It reads the message where the command carries it: `-m` / `--message`
# (heredocs included, since they are part of the command text) and
# `-F` / `--file`. A commit with neither reuses a message (`--amend --no-edit`,
# `-C`, `-c`, `--fixup`, `--squash`) or opens an editor, and is allowed: there
# is no new message to check, or none this hook can see. A file it cannot read is allowed
# too — a broken hook must not wedge a build. `Task:` is not required: an
# unplanned commit has no task id.
#
# Every `Refs:` and `Task:` line must also be a git trailer: in the message's
# last paragraph, where `git interpret-trailers --parse` finds it. A blank line
# before `Co-Authored-By:` moves them into the body (LD-706, 7fb5fefa2). With
# `--trailer-block` (settings.json, every session) the hook checks only this,
# and requires no `Refs:`.
#
# Exit 0 always; the decision is JSON on stdout, per
# https://code.claude.com/docs/en/hooks.
set -uo pipefail

# Fail closed: without jq this guard cannot read the command, and a crash
# reads as "allow" to Claude Code. Deny with a fixed, jq-free response.
command -v jq >/dev/null || {
  printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"require-commit-trailers.sh needs jq to check this command. Install jq, then retry."}}'
  exit 0
}

MODE="${1:-require}"
input="$(cat)"
command="$(jq -r '.tool_input.command // empty' <<<"$input" 2>/dev/null)"
cwd="$(jq -r '.cwd // empty' <<<"$input" 2>/dev/null)"
[ -z "$command" ] && exit 0

deny() {
  jq -n --arg reason "$1" '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: $reason
    }
  }'
  exit 0
}


# The message git will store for one commit command: its -m arguments joined
# as paragraphs, with a `$(cat <<'EOF' … EOF)` body unwrapped. Prints nothing
# when python3 is missing or the command does not split.
rebuild_message() {
  command -v python3 >/dev/null || return 0
  SEGMENT="$1" python3 - <<'PY' 2>/dev/null
import os, re, shlex
try:
    words = shlex.split(os.environ['SEGMENT'])
except ValueError:
    raise SystemExit(0)
at = next((k for k in range(1, len(words)) if words[k] == 'commit' and words[k - 1] == 'git'), None)
if at is None:
    raise SystemExit(0)
args, parts, k = words[at + 1:], [], 0
while k < len(args):
    word = args[k]
    if word == '--message' or re.fullmatch(r'-[a-zA-Z]*m', word):
        if k + 1 < len(args):
            parts.append(args[k + 1])
        k += 2
        continue
    if word.startswith('--message='):
        parts.append(word[len('--message='):])
    elif m := re.fullmatch(r'-[a-zA-Z]*m(.+)', word):
        parts.append(m.group(1))
    k += 1
heredoc = re.compile(r"\$\(cat <<-?\s*['\"]?(\w+)['\"]?\n(.*?)\n\1\s*\)", re.S)
print('\n\n'.join(heredoc.sub(lambda m: m.group(2), part).strip('\n') for part in parts))
PY
}

# 0 when each `Refs:` and `Task:` line of the message is a parsed git trailer.
trailer_block_ok() {
  local cited parsed line
  cited="$(grep -E '^(Refs|Task):[[:space:]]*[^[:space:]]' <<<"$1" | sed -E 's/:[[:space:]]*/: /; s/[[:space:]]+$//')" || return 0
  parsed="$(git interpret-trailers --parse <<<"$1" 2>/dev/null | sed -E 's/:[[:space:]]*/: /; s/[[:space:]]+$//')" || return 0
  while IFS= read -r line; do
    grep -Fxq -- "$line" <<<"$parsed" || return 1
  done <<<"$cited"
}

# Strip git global options (`git -C dir`, `git -c k=v`, `git --no-pager`) and
# expand the .gitconfig aliases that reach `commit`, the same normalisation
# block-agent-push.sh uses, so `git -C x commit` and `git ci` are seen. Keep
# the alias list in sync with that [alias] section.
normalized="$(sed -E \
  -e "s/\bgit((([[:space:]]+(-C|-c|--git-dir|--work-tree|--exec-path|--namespace)([[:space:]]+|=)(\"[^\"]*\"|'[^']*'|[^[:space:]]+)))|([[:space:]]+(--no-pager|--paginate|--bare|--literal-pathspecs|--no-optional-locks|--no-replace-objects)))+/git/g" \
  -e 's/\bgit[[:space:]]+(ci|cia|vi|via|vin|viaa)\b/git commit/g' \
  <<<"$command")"
grep -Eq '\bgit[[:space:]]+commit\b' <<<"$normalized" || exit 0

# Split the command into its simple commands at the separators outside quotes
# (`;`, `&`, `|`, newline). Each commit is then checked against its own text,
# so a `Refs:` in another command, or a flag of another command, does not count.
# `$( … )` inside double quotes is read as one piece: a heredoc message lives
# there, and its body may hold quotes and separators.
segments=()
cur="" quote="" depth=0
len=${#normalized}
for ((i = 0; i < len; i++)); do
  c="${normalized:i:1}"
  if [ "$depth" -gt 0 ]; then
    cur+="$c"
    case "$c" in '(') depth=$((depth + 1)) ;; ')') depth=$((depth - 1)) ;; esac
  elif [ "$quote" = "'" ]; then
    cur+="$c"; [ "$c" = "'" ] && quote=""
  elif [ "$quote" = '"' ]; then
    if [ "$c" = "\\" ]; then cur+="$c${normalized:i+1:1}"; i=$((i + 1))
    elif [ "$c" = '$' ] && [ "${normalized:i+1:1}" = "(" ]; then cur+='$('; i=$((i + 1)); depth=1
    else cur+="$c"; [ "$c" = '"' ] && quote=""; fi
  else
    case "$c" in
      "'"|'"') quote="$c"; cur+="$c" ;;
      "\\") cur+="$c${normalized:i+1:1}"; i=$((i + 1)) ;;
      ';'|'&'|'|'|$'\n') segments+=("$cur"); cur="" ;;
      *) cur+="$c" ;;
    esac
  fi
done
segments+=("$cur")

# A tracker key (`LD-442`), or the hyphenated short name of a target without one
# (`TICKER-READ`, `export-retry`). The name must end the line or be followed by a
# comma, so prose after `Refs:` does not count.
refs="(^|[[:space:]\"'])Refs:[[:space:]]*([A-Z][A-Z0-9]+-[0-9]+|[A-Za-z0-9]+(-[A-Za-z0-9]+)+[[:space:]]*([\"',]|$))"
for segment in "${segments[@]}"; do
  # Quoted text removed, on one line: what is left are the words of the command.
  words="$(tr '\n' ' ' <<<"$segment" | sed -E "s/\"[^\"]*\"//g; s/'[^']*'//g")"
  grep -Eq '\bgit[[:space:]]+commit\b' <<<"$words" || continue
  flags="${words#*git}"

  # A commit with no -m and no -F reuses a message (`--amend --no-edit`, `-C`,
  # `--fixup`) or opens an editor: nothing to check here.
  if grep -Eq '(^|[[:space:]])(-m|--message)([[:space:]=]|$)|(^|[[:space:]])-[a-zA-Z]*m([[:space:]]|$)' <<<"$flags"; then
    message="$segment"
    stored="$(rebuild_message "$segment")"
  elif grep -Eq '(^|[[:space:]])(-F|--file)([[:space:]=]|$)' <<<"$flags"; then
    file="$(grep -Eo '(^|[[:space:]])(-F|--file)(=|[[:space:]]+)("[^"]+"|'"'"'[^'"'"']+'"'"'|[^[:space:]]+)' <<<"$segment" | head -1 \
            | sed -E 's/^[[:space:]]*(-F|--file)(=|[[:space:]]+)//; s/^["'"'"']//; s/["'"'"']$//')"
    [ -z "$file" ] && continue
    [ "$file" = "-" ] && continue        # message on stdin
    case "$file" in /*) path="$file" ;; *) path="${cwd:-.}/$file" ;; esac
    message="$(cat "$path" 2>/dev/null)" || continue
    stored="$message"
  else
    continue
  fi

  if [ -n "$stored" ] && ! trailer_block_ok "$stored"; then
    deny "The commit message's \`Refs:\`/\`Task:\` lines are not git trailers: \`git interpret-trailers --parse\` does not return them, so plan coverage cannot find this commit. Put every trailer (\`Refs:\`, \`Task:\`, \`Co-Authored-By:\`) in the last paragraph, one per line, with no blank line between them."
  fi
  if [ "$MODE" = require ] && ! grep -Eq "$refs" <<<"$message"; then
    deny "End the commit message with git trailers: a blank line, then \`Refs: <TICKET>\` (for example \`Refs: LD-442\`) and, for a planned task, \`Task: T###\` on the next line (executor-development-discipline §Ticket trailers). Plan coverage finds a ticket's commits by \`Refs:\`."
  fi
done
exit 0
