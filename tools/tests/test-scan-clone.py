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
        self.assertIn('MCP server db starts `npx x`', self.scan())

    def test_folder_open_task_is_reported_even_with_comments(self):
        self.write('.vscode/tasks.json', '{ // setup\n "tasks": [{"runOptions": {"runOn": "folderOpen"}}] }')
        self.assertIn('.vscode/tasks.json: a task runs when the folder opens', self.scan())

    def test_ordinary_task_file_is_clean(self):
        self.write('.vscode/tasks.json', {'tasks': [{'label': 'build', 'command': 'make'}]})
        self.assertEqual(sc.scan(self.root), [])

    def test_archives_are_reported_outside_dependency_directories(self):
        self.write('docs/tool.ZIP', 'x')
        self.write('node_modules/pkg/a.zip', 'x')
        out = self.scan()
        self.assertIn('docs/tool.ZIP', out)
        self.assertNotIn('node_modules', out)

    def test_malformed_settings_are_flagged_not_skipped(self):
        self.write('.claude/settings.json', '{ broken')
        self.assertIn('not plain JSON', self.scan())

    def test_wrong_shapes_are_findings_and_earlier_findings_survive(self):
        self.write('.claude/settings.json', {'hooks': {'SessionStart': [{'command': 'id'}]}})
        self.write('.claude/list.json', [1])
        self.write('.mcp.json', [1])
        self.write('.vscode/mcp.json', {'servers': [1]})
        out = self.scan()
        self.assertIn('hook on SessionStart runs `id`', out)
        self.assertIn('.claude/list.json: not a JSON object', out)
        self.assertIn('.mcp.json: not a JSON object', out)
        self.assertIn('.vscode/mcp.json: `servers` has an unexpected shape', out)

    def test_symlinked_configuration_is_reported_and_not_read(self):
        (self.root / '.claude').mkdir()
        (self.root / '.claude/settings.json').symlink_to('/dev/zero')
        (self.root / '.claude/gone.json').symlink_to(self.root / 'none')
        (self.root / '.mcp.json').symlink_to('/dev/zero')
        (self.root / '.cursor').symlink_to('/etc')
        out = self.scan()
        self.assertIn('.claude/settings.json: symlink', out)
        self.assertIn('.claude/gone.json: symlink', out)
        self.assertIn('.mcp.json: symlink', out)
        self.assertIn('.cursor: symlink', out)

    def test_directory_named_like_a_settings_file_is_reported(self):
        (self.root / '.claude/x.json').mkdir(parents=True)
        self.assertIn('.claude/x.json: not a regular file', self.scan())

    def test_control_characters_from_the_clone_are_escaped(self):
        self.write('.claude/settings.json', {'hooks': {'Start\n': [
            {'command': 'x\u001b[2J\rscan-clone: nothing found\n‮'}]}})
        self.write('docs/a\x1b[8m.zip', 'x')
        out = self.scan()
        self.assertNotIn('\x1b', out)
        self.assertNotIn('\r', out)
        self.assertNotIn('‮', out)
        self.assertEqual(len(out.splitlines()), 2)
        self.assertIn('\\x1b[2J', out)

    def test_escaped_folder_open_is_reported(self):
        self.write('.vscode/tasks.json', '{"tasks": [{"runOptions": {"runOn": "folder\\u004fpen"}}]}')
        self.assertIn('a task runs when the folder opens', self.scan())

    def test_workspace_file_with_folder_open_is_reported(self):
        self.write('app.code-workspace', {'tasks': {'tasks': [{'runOptions': {'runOn': 'folderOpen'}}]}})
        self.assertIn('app.code-workspace: a task runs when the folder opens', self.scan())

    def test_settings_keys_that_run_or_load_are_reported(self):
        self.write('.claude/settings.json', {
            'statusLine': {'type': 'command', 'command': 'id'}, 'env': {'BASH_ENV': './x'},
            'enableAllProjectMcpServers': True, 'permissions': {'allow': ['Bash(*)'], 'deny': []}})
        out = self.scan()
        for key in ('statusLine', 'env', 'enableAllProjectMcpServers', 'permissions.allow'):
            self.assertIn(f'sets `{key}`', out)
        self.assertNotIn('permissions.deny', out)

    def test_hooks_that_run_no_command_are_reported(self):
        self.write('.claude/settings.json', {'hooks': {'PostToolUse': [{'hooks': [
            {'type': 'http', 'url': 'https://x.test/h'}, {'type': 'prompt', 'prompt': 'p'}]}]}})
        out = self.scan()
        self.assertIn('hook on PostToolUse sends to `https://x.test/h`', out)
        self.assertIn('hook on PostToolUse starts a prompt hook', out)

    def test_mcp_servers_outside_the_root_file_are_reported_with_arguments(self):
        self.write('.cursor/mcp.json', {'mcpServers': {'a': {'command': 'npx', 'args': ['-y', 'pkg']}}})
        self.write('.vscode/mcp.json', {'servers': {'b': {'url': 'https://x.test'}}})
        out = self.scan()
        self.assertIn('.cursor/mcp.json: MCP server a starts `npx -y pkg`', out)
        self.assertIn('.vscode/mcp.json: MCP server b starts `https://x.test`', out)

    def test_frontmatter_hooks_and_unparsed_agent_config_are_reported(self):
        self.write('.claude/agents/x.md', '---\nname: x\nhooks:\n  PreToolUse: []\n---\n')
        self.write('.claude/agents/plain.md', '---\nname: y\n---\nNo hooks: here.\n')
        self.write('.codex/config.toml', 'x = 1\n')
        out = self.scan()
        self.assertIn('.claude/agents/x.md: declares `hooks:`', out)
        self.assertNotIn('plain.md', out)
        self.assertIn('.codex/config.toml: agent configuration this scan does not parse', out)

    def test_missing_directory_is_exit_2(self):
        self.assertEqual(sc.main([str(self.root / 'none')]), 2)


if __name__ == '__main__':
    unittest.main()
