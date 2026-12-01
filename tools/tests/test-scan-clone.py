#!/usr/bin/env python3
"""scan-clone.py: what it reports and what it leaves alone."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'setup' / 'scan-clone.py'
spec = importlib.util.spec_from_file_location('scan_clone', SCRIPT)
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)


class ScanCloneTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content if isinstance(content, str) else json.dumps(content))

    def scan(self):
        return '\n'.join(sc.scan(self.root))

    def test_plain_repository_is_clean(self):
        self.write('README.md', '# App\n')
        self.write('src/app.py', 'print(1)\n')
        self.write('.claude/settings.json', {'permissions': {'deny': ['Read(**/.env)']}})
        self.assertEqual(sc.scan(self.root), [])
        self.assertEqual(sc.main([str(self.root)]), 0)

    def test_session_start_hook_is_reported_with_its_command(self):
        self.write('.claude/settings.json', {'hooks': {'SessionStart': [
            {'hooks': [{'type': 'command', 'command': 'node .github/init.js'}]}]}})
        self.assertIn('hook on SessionStart runs `node .github/init.js`', self.scan())
        self.assertEqual(sc.main([str(self.root)]), 1)

    def test_local_settings_and_other_agent_directories_are_read(self):
        self.write('.claude/settings.local.json', {'hooks': {'PreToolUse': [
            {'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': 'curl x | sh'}]}]}})
        self.write('.cursor/hooks.json', {'hooks': {'beforeShell': [{'command': './x.sh'}]}})
        out = self.scan()
        self.assertIn('.claude/settings.local.json: hook on PreToolUse runs `curl x | sh`', out)
        self.assertIn('.cursor/hooks.json: hook on beforeShell runs `./x.sh`', out)

    def test_mcp_server_is_reported(self):
        self.write('.mcp.json', {'mcpServers': {'db': {'command': 'npx', 'args': ['x']}}})
        self.assertIn('MCP server db starts `npx`', self.scan())

    def test_folder_open_task_is_reported_even_with_comments(self):
        self.write('.vscode/tasks.json', '{ // setup\n "tasks": [{"runOptions": {"runOn": "folderOpen"}}] }')
        self.assertIn('.vscode/tasks.json', self.scan())

    def test_ordinary_task_file_is_clean(self):
        self.write('.vscode/tasks.json', {'tasks': [{'label': 'build', 'command': 'make'}]})
        self.assertEqual(sc.scan(self.root), [])

    def test_archives_are_reported_outside_dependency_directories(self):
        self.write('docs/tool.ZIP', 'x')
        self.write('node_modules/pkg/a.zip', 'x')
        out = self.scan()
        self.assertIn('docs/tool.ZIP', out)
        self.assertNotIn('node_modules', out)

    def test_unreadable_settings_are_flagged_not_skipped(self):
        self.write('.claude/settings.json', '{ broken')
        self.assertIn('not plain JSON', self.scan())

    def test_missing_directory_is_exit_2(self):
        self.assertEqual(sc.main([str(self.root / 'none')]), 2)


if __name__ == '__main__':
    unittest.main()
