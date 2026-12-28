---
name: new-project
description: Set up a new project, or bring an existing one up to standard, from the blueprint in setup_scripts.
disable-model-invocation: true
argument-hint: "[what the project does] [, small | medium | large]"
---

Set up this project: $ARGUMENTS

The blueprint is `/var/www/html/personal/setup_scripts/new-project/`. On a
machine without it, clone `https://github.com/stanimirdim92/setup_scripts` and
use its `new-project/` folder. Read `README.md` there first, then each file as
its step needs it. The blueprint covers Laravel with React. For another stack,
keep its architecture, test and agent rules, and name the tools you replace.

1. **Inspect.** Read the manifests, lockfiles, configuration and agent
   instructions of the target. Done when each blueprint entry is marked
   present, missing or different.
2. **Agree on the selection.** Ask for the project's purpose and size when they
   are unknown. Look up the current version and framework support of each
   package you propose, because the blueprint's versions age. Show one list:
   what you add, what you leave out and why, and what you would change. Wait
   for approval: packages and existing files are the owner's decision.
3. **Install.** Follow "Order of setup" in the blueprint. After each step, run
   the tool you added and see it pass. For each gate, also break one line and
   see it fail, then restore the line.
4. **Write the rules.** Copy from `ai-rules.md` only the groups whose paths
   exist, with the project's real paths. Leave out a rule that an installed
   check already enforces. Apply the `writing-for-agents` skill.
5. **Document.** Use the `project-docs` skill for the project documents, and
   `adr-recording` for each choice that departs from the blueprint.
6. **Report** what was installed, what was left out, and every check you did
   not run.

When the project teaches you something that every new project needs, propose
the blueprint edit. Keep client, product and ticket names out of it.
