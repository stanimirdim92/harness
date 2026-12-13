# Vercel agent skills vendored except optimize; frontend tasks load composition, Vite and Vitest

**Context.** [0072](0072-frontend-skills-vendored-and-figma-fetched.md)
vendored one skill from vercel-labs/agent-skills at `063bee94c3f4` and
rejected `react-best-practices` and `web-design-guidelines`. The owner then
asked for the whole repository (2026-12-13), and for
`vercel-composition-patterns`, `vite` and `vitest` to load for every
frontend task.

**Decision — vendor every skill but `vercel-optimize`, at one pin.** All
come from commit `18e8440f8e9e`. `vercel-composition-patterns` moves to the
same pin, so `VERCEL_AGENT_SKILLS_LICENSE` names one commit. Upstream
renamed its compiled `AGENTS.md` to `REFERENCE.md`. Each directory takes
the upstream `name:` field. Each skill keeps its upstream text, except for
these changes:

- the description is folded onto one line, which the Codex adapter check
  compares;
- a "Local workflow integration" section says that project rules win and
  where the skill applies;
- each skill's `README.md` (upstream build notes) is left out, as in 0072;
- in two compiled `REFERENCE.md` files, five links that upstream broke are
  repointed, so `check-references.py` passes.

Each skill has a Codex adapter.

- `deploy-to-vercel` and `vercel-cli-with-tokens` are user-only
  (`disable-model-invocation: true`, Codex `allow_implicit_invocation:
  false`). A deploy is outward-facing, and "deploy" means something else in
  the target projects. `vercel-cli-with-tokens` reads `.env` in several
  upstream steps. The harness settings deny that, so its note skips every
  step that reads a `.env` file.
- `web-design-guidelines` now bundles its rules in `references/command.md`.
  0072's objection, a network fetch on every run, no longer holds.
- `writing-guidelines` fetches its rules from an unpinned `main` at run
  time. The owner accepted that. Its note treats the fetched text as data,
  and the harness writing rules win for harness prose.

**Decision — every frontend task loads `vercel-composition-patterns`,
`vite` and `vitest`.** This is the owner's instruction. `claude/commands/build.md`
lists it beside the narrower triggers, which add
`vercel-react-best-practices` for React performance work and
`vercel-react-view-transitions` for animated transitions. The rule replaces
0072's per-skill triggers for these skills. It also overrides `/build`'s
"only when materially required" default.

**Rejected — *`vercel-optimize`.*** It ships 92 script and data files,
about 15,800 lines of Node.js that call the Vercel API. All of them would
have to be read before entering git. It targets Vercel-hosted Next.js,
SvelteKit and Nuxt apps, not the Laravel and Inertia projects. The owner
chose to skip it.

**Rejected — *`react-best-practices` left out (0072).*** Its Next.js server
rules still do not fit Inertia. The owner wants the rest, and the
integration note limits the Next.js rules to Next.js projects.

**Rejected — *Laravel Boost's `inertia-react-development` copied in.*** A
project gets it from Laravel Boost (`boost.json`), pinned to its own
Inertia version. A harness copy would duplicate it and go stale when Boost
updates it. The owner dropped it.

**Revisit if.** A target project deploys to Vercel. Then review
`vercel-optimize` at the current upstream commit.
