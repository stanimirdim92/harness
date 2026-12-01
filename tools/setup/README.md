# setup — install the harness on a machine

You run these once per machine, and again when the harness gains a new file
or a pinned skill moves. `scan-clone.py` is the exception: run it once per
unfamiliar clone. Nothing here runs during ticket work.

| File | What it does | Run |
| --- | --- | --- |
| `link_dotfiles.sh` | Links `claude` and `codex` into `~/.claude` and `~/.codex`, so Claude Code and Codex use this repository's agents, commands, skills and hooks. It backs up any real file it would replace, and shows the plan before it changes anything. | `./tools/setup/link_dotfiles.sh` |
| `scan-clone.py` | Lists what an unfamiliar clone would run when an agent or editor opens it: agent hooks, settings keys that run a command, project MCP servers, folder-open tasks, symlinked configuration, archives and executables. It reads files and runs nothing from the clone. Its header lists what it does not check. | `python3 -I tools/setup/scan-clone.py <clone>`, before the first session there |
| `fetch-figma-skill.sh` | Downloads Figma's design-to-code skill at a pinned version and checks its fingerprint. It is fetched, not committed, because Figma ships it without a licence. | `./tools/setup/fetch-figma-skill.sh` |

After a `git pull`, run `link_dotfiles.sh` again. It changes nothing when the
links are already right.
