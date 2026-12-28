---
name: update-blueprint
description: Transfer the current project's architecture, tools, packages, tests, commands and AI rules into the new-project blueprint in setup_scripts.
disable-model-invocation: true
argument-hint: "[area: architecture | packages | tools | testing | commands | ai-rules]"
---

Transfer what this project does into the blueprint. Area: $ARGUMENTS (every
area when empty).

The project is the source and stays unchanged. The blueprint is the target:
`/var/www/html/personal/setup_scripts/new-project/`, or the `new-project/`
folder of a clone of `https://github.com/stanimirdim92/setup_scripts` on
another machine. Read the target's `README.md` and the file of each area first.

| Target | Source in the project |
| --- | --- |
| `architecture.md` | `ARCHITECTURE.md`, `docs/adr/`, the boundary rules (`deptrac.php`), one real request path |
| `packages.md` | `composer.json`, `package.json`, the lockfiles for the majors |
| `tools.md` | Lint, analysis, hook and CI configuration, monitoring, `AGENTS.md`, MCP servers |
| `testing.md` | `TESTING.md`, `phpunit.xml`, the test runner and bootstrap |
| `commands.md` | `COMMANDS.md`, Composer and package scripts, `bin/` |
| `ai-rules.md` | `.ai/rules/`, `AGENTS.md`, project skills |
| `pint.json` | `pint.json` |

1. **Compare.** List every package, tool, rule, decision and command of the
   source, and mark each one: in the blueprint, missing, different, or gone
   from the project. Compare manifests with a script. Done when each source
   file in the table is read and each item has a mark.
2. **Select.** Take an item when a different product would want it, and state
   the problem it solves. Describe what the code does; where a document and
   the code disagree, the code wins. Leave domain rules, workarounds for one
   incident and unproven plans in the project. An item that is gone from the
   project leaves the blueprint only if the project dropped it for a reason
   that holds elsewhere.
3. **Generalise.** Rewrite each item for a reader who has never seen the
   project: `<DomainA>` for a module, a generic path for a real one, the reason
   in place of the ticket or ADR number. Client, product, person, host, ticket
   and database names stay out, because the blueprint's repository leaves this
   project.
4. **Write.** Edit the existing section that owns the topic. Put each fact in
   one file and link to it from the others. Update the date in `README.md`.
5. **Check.** Search the whole blueprint, ignoring case, for the project's
   names: the repository, modules, clients, hosts and ticket prefix. Resolve
   every link. Done when the search finds nothing and each link resolves.
6. **Report** what you added, changed and removed, what you left in the project
   and why, and the diff summary. Leave the changes uncommitted until the owner
   asks for a commit.
