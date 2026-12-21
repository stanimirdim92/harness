#!/usr/bin/env python3
"""Find local Claude Code and Codex conversations using literal terms."""
import argparse
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys

UUID = re.compile(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$", re.I)


def records(path, needles=()):
    try:
        with path.open("rb") as stream:
            for number, line in enumerate(stream, 1):
                if needles:
                    lower = line.lower()
                    if not any(term in lower for term in needles):
                        continue
                try:
                    row = json.loads(line)
                except (ValueError, UnicodeError):
                    continue
                if isinstance(row, dict):
                    yield number, row
    except OSError as error:
        print(f"Skipped {path}: {error.strerror}", file=sys.stderr)


def message(row):
    kind = row.get("type")
    if kind in ("user", "assistant") and not (row.get("isMeta") or row.get("isCompactSummary")):
        data = row.get("message")
    elif kind == "response_item" and (row.get("payload") or {}).get("type") == "message":
        data = row["payload"]
    elif kind == "event_msg":
        data = row.get("payload") or {}
        role = {"user_message": "user", "agent_message": "assistant"}.get(data.get("type"))
        return role, data.get("message") or ""
    else:
        return None, ""
    if not isinstance(data, dict):
        return None, ""
    content = data.get("content", "")
    if isinstance(content, list):
        content = " ".join(block["text"] for block in content if isinstance(block, dict)
                           and block.get("type") in ("text", "input_text", "output_text")
                           and isinstance(block.get("text"), str))
    return data.get("role"), content


def date(value):
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000 if value > 1e11 else value, timezone.utc).date().isoformat()
    return str(value or "")[:10]


def excerpt(text, start=0, size=240):
    left = max(0, start - 65)
    snippet = " ".join(text[left:left + size].split())
    return ("…" if left else "") + snippet + ("…" if left + size < len(text) else "")


def transcripts(source, home):
    roots = [("projects", "*/*.jsonl")] if source == "claude" else [
        ("sessions", "**/*.jsonl"), ("archived_sessions", "**/*.jsonl")]
    for folder, pattern in roots:
        for path in (home / folder).glob(pattern):
            match = UUID.search(path.stem)
            if match and not path.is_symlink():
                yield match[0], path


def checkout(path):
    """Skip Codex worker threads that inherit the parent conversation."""
    for line, row in records(path):
        if row.get("type") == "session_meta":
            meta = row.get("payload") or {}
            origin = meta.get("source")
            if isinstance(origin, dict) and "subagent" in origin:
                return None
            return meta.get("cwd") or ""
        if row.get("cwd"):
            return row["cwd"]
        if line >= 30:
            break
    return ""


def context(path, target):
    before = deque(maxlen=3)
    after = []
    for line, row in records(path):
        role, text = message(row)
        if role not in ("user", "assistant") or not isinstance(text, str) or not text.strip():
            continue
        item = (line, date(row.get("timestamp")), role, excerpt(text, size=1800))
        if line <= target:
            before.append(item)
        elif not after or item[2:] != after[-1][2:]:
            after.append(item)
            if len(after) == 3:
                break
    for item in [*before, *after]:
        print(*item)


@dataclass
class Session:
    path: Path
    cwd: str
    terms: set = field(default_factory=set)
    roles: set = field(default_factory=set)
    hits: list = field(default_factory=list)

    def add(self, line, role, text, timestamp, terms):
        if role not in ("user", "assistant") or not isinstance(text, str):
            return
        if text.lstrip().startswith(("<environment_context>", "# AGENTS.md instructions",
                                    "/find-session", "$find-session")):
            return
        folded = text.casefold()
        found = {term for term in terms if term in folded}
        if not found:
            return
        self.terms.update(found)
        self.roles.add(role)
        start = min(folded.index(t) for t in found)
        snippet = excerpt(text, start)
        if any(hit[-2:] == (role, snippet) for hit in self.hits):
            return
        score = (len(found), role == "user", -len(text))
        self.hits.append((score, date(timestamp), line, role, snippet))
        self.hits.sort(reverse=True)
        del self.hits[3:]

    def rank(self):
        return len(self.terms), len(self.roles), self.hits[0][:2]


def search(args):
    terms = set(t.casefold() for t in args.terms if t.strip())
    # Only skip decoding when the raw UTF-8 test preserves literal matching.
    needles = [t.encode() for t in terms] if all(re.fullmatch(r"[a-z0-9_. -]+", t) for t in terms) else []
    results = {}
    homes = {"claude": Path(os.getenv("CLAUDE_CONFIG_DIR", "~/.claude")).expanduser(),
             "codex": Path(os.getenv("CODEX_HOME", "~/.codex")).expanduser()}
    for source, home in homes.items():
        if args.source and args.source != source:
            continue
        for sid, path in transcripts(source, home):
            if args.session and not sid.startswith(args.session):
                continue
            cwd = checkout(path)
            if cwd is None or (args.project and args.project.casefold() not in (cwd or str(path.parent)).casefold()):
                continue
            if args.around:
                print(path)
                context(path, args.around)
                return
            session = Session(path, cwd)
            for number, item in records(path, needles):
                session.add(number, *message(item), item.get("timestamp"), terms)
            if session.hits:
                results[source, sid] = session
        history = home / "history.jsonl"
        if args.around or not history.exists():
            continue
        for line, row in records(history, needles):
            sid = row.get("sessionId") or row.get("session_id") or ""
            if not UUID.fullmatch(sid) or (args.session and not sid.startswith(args.session)):
                continue
            cwd = row.get("project")
            if args.project and args.project.casefold() not in str(cwd or "").casefold():
                continue
            session = results.setdefault((source, sid), Session(history, cwd or ""))
            if session.path == history:
                session.add(line, "user", row.get("display") or row.get("text"),
                            row.get("timestamp") or row.get("ts"), terms)

    matches = [(key, session) for key, session in results.items() if session.hits]
    if not matches:
        print("No matching local sessions.")
    matches.sort(key=lambda pair: pair[1].rank(), reverse=True)
    for (source, sid), session in matches[:args.limit]:
        cmd = "claude --resume" if source == "claude" else "codex resume"
        print(f"\n{source} {sid}  {session.cwd}\n{session.path}")
        print(f"{cmd} {sid}" if session.path.name != "history.jsonl" else "History only. Transcript unavailable.")
        for _, day, line, role, snippet in session.hits:
            print(f"  {day} L{line} {role}  {snippet}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*", help="literal words or quoted phrases, ranked by coverage")
    parser.add_argument("--source", choices=["claude", "codex"])
    parser.add_argument("--project", help="substring of the checkout path, including worktrees")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--session", help="session UUID or prefix")
    parser.add_argument("--around", type=int, help="show conversation around a transcript line")
    args = parser.parse_args()
    if args.around is not None:
        if not args.session or not UUID.fullmatch(args.session) or args.around < 1:
            parser.error("--around requires a positive line number and full --session UUID")
    elif not any(t.strip() for t in args.terms) or args.limit < 1:
        parser.error("provide search terms and a positive limit")
    search(args)
