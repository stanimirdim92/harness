---
name: intake
description: "Intake and grilling before /spec, for any source. Use when the user asks to work on, grill, refine, draft or rewrite a ticket, issue, document or feature request. Also use whenever you create or rewrite a tracker ticket, even a draft, so it takes the template shape. Collects every required source, grills the owner, saves one confirmed intake and hands off to /spec without invoking it. A key used only as context, or a read, search or status question, does not trigger this skill."
---

Resolve this file's symlink before opening the relative links below.

Read [Codex workflow conventions](../../references/workflow-runtime.md), then
follow the shared [intake skill](../../../claude/skills/intake/SKILL.md).
On a ready standalone intake, report `$spec` as the next action. If called by `$spec`, return the intake to the caller. A blocked or pending intake pauses either path.
