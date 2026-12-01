---
name: plan
description: Turn an approved, committed specification into ordered implementation tasks and a durable plan. Use for an explicit planning-stage request or planning from an approved spec; does not implement.
---

Resolve this file's symlink before opening the relative links below.

Read [Codex workflow conventions](../../references/workflow-runtime.md), then
follow the shared [plan command](../../../claude/commands/plan.md) and its
required [planning skill](../../../claude/skills/planning-and-task-breakdown/SKILL.md).
Use the user's prompt as the command argument. The Codex main session runs
the command itself and dispatches the native `plan-reviewer` role at the
command's review step. Only that role, with its read-only policy active, is
the reviewer; when it is unavailable, report the gate BLOCKED. Finish at the plan approval and
handoff boundary; report `$build` as the next stage, in a new session, without invoking it.
