#!/usr/bin/env python3
"""Fixture tests for tools/validate-frontmatter.py.

Each case is a frontmatter block and the violations it must or must not
produce. The allow cases carry the weight: a check that flags the real
executor -- which legitimately holds Bash, Write and Edit -- gets deleted the
first time it blocks a green build.
"""
import json
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('vf', Path(__file__).resolve().parent.parent / 'checks' / 'validate-frontmatter.py')
vf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vf)


def agent(name, body):
    return f'---\n{body.strip()}\n---\n\nBody text.\n'


EXECUTOR = """
name: executor
description: Implements one planned task end-to-end.
tools: Read, Edit, Write, Bash, Grep, Glob, Skill
model: claude-sonnet-5-5
hooks:
  PreToolUse:
    - matcher: Bash
      hooks:
        - type: command
          command: "$HOME/.claude/hooks/block-agent-push.sh"
        - type: command
          command: "$HOME/.claude/hooks/require-commit-trailers.sh"
  Stop:
    - hooks:
        - type: command
          command: "$HOME/.claude/hooks/require-handoff-report.sh"
"""

RECON = """
name: repo-recon
description: Read-only repository reconnaissance.
tools: Read, Grep, Glob
model: claude-sonnet-5-5
maxTurns: 40
"""

REVIEWER = """
name: blind-reviewer
description: Reviews a diff with no knowledge of what it was supposed to do.
tools: Read, Grep, Glob
model: opus[1m]
effort: high
maxTurns: 60
"""

SETTINGS_OK = """{
  "model": "opus[1m]",
  "effortLevel": "medium",
  "permissions": {"deny": [
    "Read(~/.ssh/**)", "Read(~/.aws/**)", "Read(~/.config/gh/**)", "Read(~/.git-credentials)",
    "Read(**/.env)", "Read(**/*.pem)", "Read(**/*.key)",
    "Bash(*~/.ssh*)", "Bash(*~/.aws*)", "Bash(*~/.config/gh*)", "Bash(*~/.git-credentials*)"
  ], "allow": ["Bash(ls:*)"], "ask": ["Bash(git push:*)", "Bash(gh pr create:*)"]},
  "enableAllProjectMcpServers": false,
  "env": {
    "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "1",
    "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "0",
    "CLAUDE_CODE_FORK_SUBAGENT": "0"
  },
  "worktree": {"baseRef": "head"},
  "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
    {"type": "command", "command": "$HOME/.claude/hooks/block-destructive-bash.sh", "onFailure": "block"},
    {"type": "command", "command": "$HOME/.claude/hooks/warn-force-push.sh", "onFailure": "block"}
  ]}]}
}"""


class AllowCases(unittest.TestCase):
    def test_real_executor_shape_passes(self):
        self.assertEqual(vf.check_agent('executor', agent('executor', EXECUTOR)), [])

    def test_real_recon_shape_passes(self):
        self.assertEqual(vf.check_agent('repo-recon', agent('repo-recon', RECON)), [])

    def test_writer_may_hold_write_tools(self):
        problems = vf.check_agent('executor', agent('executor', EXECUTOR))
        self.assertFalse([p for p in problems if 'Write' in p or 'Bash' in p])

    def test_settings_pins_present_passes(self):
        self.assertEqual(vf.check_settings(SETTINGS_OK), [])

    def test_reviewer_on_opus_passes(self):
        self.assertEqual(vf.check_agent('blind-reviewer', agent('blind-reviewer', REVIEWER)), [])


class SpecAgentCases(unittest.TestCase):
    def test_read_only_reviewer(self):
        directory = Path(__file__).resolve().parents[2] / 'claude' / 'agents'
        reviewer = (directory / 'spec-reviewer.md').read_text()
        self.assertEqual(vf.check_agent('spec-reviewer', reviewer), [])
        self.assertTrue(vf.check_agent('spec-reviewer', reviewer.replace('Read, Grep', 'Agent(repo-recon), Read, Grep')))
        self.assertTrue(vf.check_agent('spec-reviewer', reviewer.replace('Read, Grep', 'Write, Read, Grep')))

    def test_plan_reviewer_is_read_only(self):
        directory = Path(__file__).resolve().parents[2] / 'claude' / 'agents'
        reviewer = (directory / 'plan-reviewer.md').read_text()
        self.assertEqual(vf.check_agent('plan-reviewer', reviewer), [])
        self.assertTrue(vf.check_agent('plan-reviewer', reviewer.replace('Read, Grep', 'Bash, Read, Grep')))

    def test_scoped_mutating_grant_is_still_mutating(self):
        directory = Path(__file__).resolve().parents[2] / 'claude' / 'agents'
        reviewer = (directory / 'spec-reviewer.md').read_text()
        for grant in ('Write(docs/x)', 'Bash(git:*)', 'Edit(docs/**)'):
            with self.subTest(grant=grant):
                self.assertTrue(vf.check_agent('spec-reviewer', reviewer.replace('Read, Grep', grant + ', Read, Grep')))


class DenyCases(unittest.TestCase):
    def test_missing_frontmatter(self):
        problems = vf.check_agent('executor', 'No fences here.\n')
        self.assertTrue(any('no YAML frontmatter' in p for p in problems))

    def test_missing_tools_line_inherits_everything(self):
        body = RECON.replace('tools: Read, Grep, Glob\n', '')
        problems = vf.check_agent('repo-recon', agent('repo-recon', body))
        self.assertTrue(any('no explicit `tools:`' in p for p in problems))

    def test_misspelled_field_is_flagged(self):
        body = RECON.replace('maxTurns:', 'maxturns:')
        problems = vf.check_agent('repo-recon', agent('repo-recon', body))
        self.assertTrue(any("unknown frontmatter field 'maxturns'" in p for p in problems))

    def test_reviewer_granted_bash(self):
        body = RECON.replace('tools: Read, Grep, Glob', 'tools: Read, Grep, Glob, Bash')
        problems = vf.check_agent('repo-recon', agent('repo-recon', body))
        self.assertTrue(any('read-only persona grants Bash' in p for p in problems))

    def test_recon_write_needs_its_hook(self):
        body = RECON.replace('tools: Read, Grep, Glob', 'tools: Read, Grep, Glob, Write')
        problems = vf.check_agent('repo-recon', agent('repo-recon', body))
        self.assertTrue(any('read-only persona grants Write' in p for p in problems))

    def test_recon_write_with_hook_passes(self):
        body = RECON.replace('tools: Read, Grep, Glob', 'tools: Read, Grep, Glob, Write') + (
            'hooks:\n  PreToolUse:\n    - matcher: Write\n      hooks:\n'
            '        - type: command\n          command: "$HOME/.claude/hooks/limit-recon-write.sh"\n')
        self.assertEqual(vf.check_agent('repo-recon', agent('repo-recon', body)), [])

    def test_reviewer_granted_edit(self):
        body = REVIEWER.replace('tools: Read, Grep, Glob', 'tools: Read, Grep, Glob, Edit, Write')
        problems = vf.check_agent('blind-reviewer', agent('blind-reviewer', body))
        self.assertTrue(any('Edit' in p and 'Write' in p for p in problems))

    def test_persona_granted_agent_tool(self):
        body = RECON.replace('tools: Read, Grep, Glob', 'tools: Read, Grep, Glob, Agent')
        problems = vf.check_agent('repo-recon', agent('repo-recon', body))
        self.assertTrue(any('personas never dispatch personas' in p for p in problems))

    def test_writer_missing_push_hook(self):
        body = EXECUTOR.replace('block-agent-push.sh', 'some-other-hook.sh')
        problems = vf.check_agent('executor', agent('executor', body))
        self.assertTrue(any('block-agent-push.sh' in p for p in problems))

    def test_executor_granted_browser_tools(self):
        body = EXECUTOR.replace('Glob, Skill', 'Glob, Skill, mcp__chrome-devtools__*')
        problems = vf.check_agent('executor', agent('executor', body))
        self.assertTrue(any('browser checks belong to test-engineer' in p for p in problems))

    def test_test_engineer_without_browser_tools(self):
        body = (EXECUTOR.replace('name: executor', 'name: test-engineer')
                + 'isolation: worktree\n')
        problems = vf.check_agent('test-engineer', agent('test-engineer', body))
        self.assertTrue(any('real-browser checks route here' in p for p in problems))
        body = body.replace('Glob, Skill', 'Glob, Skill, mcp__chrome-devtools__*')
        self.assertEqual(vf.check_agent('test-engineer', agent('test-engineer', body)), [])

    def test_writer_missing_handoff_gate(self):
        body = EXECUTOR.replace('require-handoff-report.sh', 'some-other-hook.sh')
        problems = vf.check_agent('executor', agent('executor', body))
        self.assertTrue(any('require-handoff-report.sh' in p for p in problems))

    def test_read_only_persona_missing_max_turns(self):
        body = RECON.replace('maxTurns: 40\n', '')
        problems = vf.check_agent('repo-recon', agent('repo-recon', body))
        self.assertTrue(any('no maxTurns' in p for p in problems))

    def test_name_mismatch(self):
        problems = vf.check_agent('test-engineer', agent('test-engineer', EXECUTOR))
        self.assertTrue(any('expected' in p and 'name' in p for p in problems))

    def test_settings_matcher_list_is_flagged(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"matcher": "Bash"', '"matcher": ["Bash"]'))
        self.assertTrue(any('not a string' in p for p in problems), problems)

    def test_settings_matcher_wrong_case_is_flagged(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"matcher": "Bash"', '"matcher": "bash|Agent"'))
        self.assertTrue(any("unknown 'bash'" in p for p in problems), problems)

    def test_settings_guard_without_onfailure_is_flagged(self):
        problems = vf.check_settings(SETTINGS_OK.replace('warn-force-push.sh", "onFailure": "block"', 'warn-force-push.sh"'))
        self.assertTrue(any('lacks onFailure' in p for p in problems), problems)

    def test_settings_spawn_depth_unset(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "1",\n    ', ''))
        self.assertTrue(any('SPAWN_DEPTH is unset' in p for p in problems))

    def test_settings_fork_re_enabled(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"CLAUDE_CODE_FORK_SUBAGENT": "0"', '"CLAUDE_CODE_FORK_SUBAGENT": "1"'))
        self.assertTrue(any('FORK_SUBAGENT' in p for p in problems))

    def test_persona_drifted_off_the_model(self):
        body = REVIEWER.replace('model: opus[1m]', 'model: claude-sonnet-5-5')
        problems = vf.check_agent('blind-reviewer', agent('blind-reviewer', body))
        self.assertTrue(any("expected 'opus[1m]'" in p for p in problems))

    def test_credential_shell_denial_removed(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"Bash(*~/.ssh*)", ', ''))
        self.assertTrue(any('no Bash(*~/.ssh*) rule' in p for p in problems))

    def test_publishing_and_echo_must_not_be_allowed(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"allow": ["Bash(ls:*)"]', '"allow": ["Bash(gh pr create:*)", "Bash(echo:*)"]'))
        self.assertTrue(any('gh pr create' in p for p in problems))
        self.assertTrue(any('Bash(echo:*)' in p for p in problems))

    def test_project_mcp_servers_not_auto_trusted(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"enableAllProjectMcpServers": false', '"enableAllProjectMcpServers": true'))
        self.assertTrue(any('enableAllProjectMcpServers' in p for p in problems))

    def test_mcp_key_inside_permissions_is_flagged(self):
        data = json.loads(SETTINGS_OK)
        data['permissions']['enableAllProjectMcpServers'] = True
        problems = vf.check_settings(json.dumps(data))
        self.assertTrue(any('permissions.enableAllProjectMcpServers' in p for p in problems))

    def test_credential_read_denial_removed(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"Read(~/.ssh/**)", ', ''))
        self.assertTrue(any('no Read(~/.ssh) rule' in p for p in problems))

    def test_reviewer_effort_dropped_to_session_default(self):
        body = REVIEWER.replace('effort: high\n', '')
        problems = vf.check_agent('blind-reviewer', agent('blind-reviewer', body))
        self.assertTrue(any("effort is None, expected 'high'" in p for p in problems))

    def test_settings_session_effort_drifted(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"effortLevel": "medium"', '"effortLevel": "xhigh"'))
        self.assertTrue(any('effortLevel' in p for p in problems))

    def test_floating_alias_is_not_the_pinned_model(self):
        body = REVIEWER.replace('model: opus[1m]', 'model: opus')
        problems = vf.check_agent('blind-reviewer', agent('blind-reviewer', body))
        self.assertTrue(any("expected 'opus[1m]'" in p for p in problems))

    def test_sonnet_persona_escalated_to_opus(self):
        body = RECON.replace('model: claude-sonnet-5-5', 'model: opus[1m]')
        problems = vf.check_agent('repo-recon', agent('repo-recon', body))
        self.assertTrue(any("expected 'claude-sonnet-5-5'" in p for p in problems))

    def test_project_secrets_are_denied_and_env_testing_stays_readable(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"Read(**/.env)", ', ''))
        self.assertTrue(any('Read(**/.env)' in p for p in problems))
        problems = vf.check_settings(SETTINGS_OK.replace('"Read(**/.env)"', '"Read(**/.env)", "Read(**/.env*)"'))
        self.assertTrue(any('.env.testing' in p for p in problems))

    def test_settings_session_model_drifted(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"model": "opus[1m]"', '"model": "sonnet"'))
        self.assertTrue(any('settings.json: model' in p for p in problems))

    def test_the_session_model_is_opus_or_fable(self):
        self.assertEqual(vf.check_settings(SETTINGS_OK), [])
        for model in ('fable', 'opus'):
            self.assertEqual(vf.check_settings(SETTINGS_OK.replace('"model": "opus[1m]"', f'"model": "{model}"')), [])

    def test_executor_must_inherit_ticket_checkout(self):
        body = EXECUTOR + 'isolation: worktree\n'
        problems = vf.check_agent('executor', agent('executor', body))
        self.assertTrue(any('isolation belongs to concurrent dispatch' in p for p in problems))

    def test_verifier_still_requires_worktree_isolation(self):
        body = (EXECUTOR.replace('name: executor', 'name: test-engineer')
                .replace('Glob, Skill', 'Glob, Skill, mcp__chrome-devtools__*'))
        problems = vf.check_agent('test-engineer', agent('test-engineer', body))
        self.assertTrue(any('isolation: worktree' in p for p in problems))
        body += 'isolation: worktree\n'
        self.assertEqual(vf.check_agent('test-engineer', agent('test-engineer', body)), [])

    def test_settings_worktree_base_ref_missing(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"worktree": {"baseRef": "head"},\n  ', ''))
        self.assertTrue(any('baseRef' in p for p in problems))

    def test_settings_worktree_base_ref_fresh(self):
        problems = vf.check_settings(SETTINGS_OK.replace('"baseRef": "head"', '"baseRef": "fresh"'))
        self.assertTrue(any('baseRef' in p for p in problems))

    def test_settings_invalid_json(self):
        problems = vf.check_settings('{"env": ')
        self.assertTrue(any('invalid JSON' in p for p in problems))

    def test_settings_global_hook_dropped(self):
        problems = vf.check_settings(SETTINGS_OK.replace('block-destructive-bash.sh', 'nothing.sh'))
        self.assertTrue(any('block-destructive-bash.sh' in p for p in problems))


FIGMA = ', '.join(vf.FIGMA_TOOLS)
FIGMA_EXECUTOR = (EXECUTOR.replace('name: executor', 'name: figma-executor')
                  .replace('Implements one planned task end-to-end.', 'executor for a task that links a Figma design.')
                  .replace('Glob, Skill', 'Glob, Skill, ' + FIGMA))


class FigmaVariants(unittest.TestCase):
    """ADR 0118: Figma tools load in full in every subagent call, so only the
    figma-* copies grant them, and each copy must stay its base persona."""

    def test_base_persona_must_not_grant_figma(self):
        body = EXECUTOR.replace('Glob, Skill', 'Glob, Skill, mcp__claude_ai_Figma__get_screenshot')
        problems = vf.check_agent('executor', agent('executor', body))
        self.assertTrue(any('figma-executor' in p for p in problems))

    def test_base_persona_must_not_grant_plugin_figma(self):
        body = EXECUTOR.replace('Glob, Skill', 'Glob, Skill, mcp__plugin_figma_figma__get_screenshot')
        problems = vf.check_agent('executor', agent('executor', body))
        self.assertTrue(any('figma-executor' in p for p in problems))

    def test_variant_must_grant_both_figma_servers(self):
        # The claude.ai connector and the figma plugin serve the same tools under
        # two names; a session may have only one of them connected.
        for server in ('mcp__claude_ai_Figma__', 'mcp__plugin_figma_figma__'):
            kept = ', '.join(t for t in vf.FIGMA_TOOLS if not t.startswith(server))
            body = FIGMA_EXECUTOR.replace(FIGMA, kept)
            problems = vf.check_variant('figma-executor', agent('figma-executor', body), agent('executor', EXECUTOR))
            self.assertTrue(any(server + 'get_design_context' in p for p in problems), server)

    def test_variant_shape_passes(self):
        self.assertEqual(vf.check_agent('figma-executor', agent('figma-executor', FIGMA_EXECUTOR)), [])
        self.assertEqual(vf.check_variant('figma-executor', agent('figma-executor', FIGMA_EXECUTOR),
                                          agent('executor', EXECUTOR)), [])

    def test_variant_must_grant_figma(self):
        body = FIGMA_EXECUTOR.replace(', ' + FIGMA, '')
        problems = vf.check_variant('figma-executor', agent('figma-executor', body), agent('executor', EXECUTOR))
        self.assertTrue(any('mcp__claude_ai_Figma__get_design_context' in p for p in problems))

    def test_variant_must_not_grant_the_wildcard(self):
        body = FIGMA_EXECUTOR.replace(FIGMA, 'mcp__claude_ai_Figma__*')
        problems = vf.check_variant('figma-executor', agent('figma-executor', body), agent('executor', EXECUTOR))
        self.assertTrue(any('tools must be' in p for p in problems))

    def test_variant_body_drift(self):
        variant = agent('figma-executor', FIGMA_EXECUTOR).replace('Body text.', 'Edited body.')
        problems = vf.check_variant('figma-executor', variant, agent('executor', EXECUTOR))
        self.assertTrue(any('body differs' in p for p in problems))

    def test_variant_frontmatter_drift(self):
        body = FIGMA_EXECUTOR.replace('require-commit-trailers.sh', 'nothing.sh')
        problems = vf.check_variant('figma-executor', agent('figma-executor', body), agent('executor', EXECUTOR))
        self.assertTrue(any('frontmatter differs' in p for p in problems))

    def test_verifier_variant_keeps_verifier_rules(self):
        body = (FIGMA_EXECUTOR.replace('name: figma-executor', 'name: figma-test-engineer')
                .replace(FIGMA, 'mcp__chrome-devtools__*, ' + FIGMA))
        problems = vf.check_agent('figma-test-engineer', agent('figma-test-engineer', body))
        self.assertTrue(any('isolation: worktree' in p for p in problems))


if __name__ == '__main__':
    unittest.main(verbosity=1)
