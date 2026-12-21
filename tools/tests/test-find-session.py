"""Exercise the local session finder without reading personal history."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "claude/skills/find-session/scripts/search.py"
A = "12345678-4321-1234-1234-123456789abc"
B = "87654321-4321-1234-1234-123456789abc"


class FindSessionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.claude = f".claude/projects/-app--claude-worktrees-LD-1/{A}.jsonl"
        self.codex = f".codex/sessions/2026/12/07/rollout-2026-12-07T10-30-00-{B}.jsonl"

    def write(self, name, *rows):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row) + "\n" for row in rows) + '{"incomplete":')

    def search(self, *terms):
        env = dict(os.environ, HOME=str(self.root), CODEX_HOME=str(self.root / ".codex"),
                   CLAUDE_CONFIG_DIR=str(self.root / ".claude"))
        return subprocess.check_output([sys.executable, SCRIPT, *terms], env=env, text=True)

    def test_worktree_evidence_and_context(self):
        self.write(self.claude,
                   {"type": "user", "cwd": "/app/.claude/worktrees/LD-1",
                    "message": {"role": "user", "content": "Rebuild TickerRepository?"}},
                   {"type": "user", "message": {"role": "user", "content": [
                       {"type": "tool_result", "content": "ignored"}]}},
                   {"type": "assistant", "timestamp": "2026-12-07T12:30:00Z",
                    "message": {"role": "assistant", "content": [{"type": "text", "text": "After grouping."}]}})
        self.write(".claude/history.jsonl", {"sessionId": A, "display": "Rebuild TickerRepository?"})
        self.write(self.codex, {"type": "event_msg", "payload": {"type": "user_message", "message": "grouping"}})
        output = self.search("tickerrepository", "grouping", "--limit", "1")
        self.assertIn("claude --resume " + A, output)
        self.assertIn("2026-12-07 L3 assistant", output)
        self.assertNotIn(B, output)
        self.assertNotIn(A, self.search("ignored"))
        self.assertIn(A, self.search("rebuild", "--project", "LD-1"))
        self.assertNotIn(A, self.search("rebuild", "--project", "unrelated"))
        context = self.search("--session", A, "--around", "1")
        self.assertIn("After grouping.", context)
        self.assertNotIn("ignored", context)

    def test_codex_worker_and_duplicate_events(self):
        prompt = {"type": "response_item", "payload": {"type": "message", "role": "user",
                  "content": [{"type": "input_text", "text": "План за търсене"}]}}
        self.write(self.codex, {"type": "session_meta", "payload": {"cwd": "/app"}}, prompt,
                   {"type": "event_msg", "payload": {"type": "user_message", "message": "План за търсене"}})
        self.write(self.codex.replace(B, A), {"type": "session_meta", "payload": {
            "cwd": "/app", "source": {"subagent": {"thread_spawn": {}}}}}, prompt)
        output = self.search("--source", "codex", "търсене")
        self.assertEqual(output.count("План за търсене"), 1)
        self.assertIn("codex resume " + B, output)
        self.assertNotIn(A, output)

    def test_history_only(self):
        self.write(".codex/history.jsonl", {"session_id": B, "ts": 1796083200, "text": "LD-722"})
        output = self.search("ld-722")
        self.assertIn("History only", output)
        self.assertNotIn("codex resume", output)
        self.assertNotIn(B, self.search("ld-722", "--source", "claude"))


if __name__ == "__main__":
    unittest.main()
