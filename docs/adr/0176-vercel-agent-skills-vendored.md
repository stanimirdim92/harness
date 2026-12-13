# Vercel agent skills: web skills vendored; frontend tasks load composition, Vite and Vitest

**Context.** [0072](0072-frontend-skills-vendored-and-figma-fetched.md)
vendored one skill from vercel-labs/agent-skills at `063bee94c3f4` and
rejected `react-best-practices` and `web-design-guidelines`. On 2026-12-13
the owner asked for the repository's skills, then narrowed the set. The
owner also asked for `vercel-composition-patterns`, `vite` and `vitest` to
load for every frontend task.

**Decision — vendor the web frontend skills at one pin.** The vendored
skills are `vercel-composition-patterns`, `vercel-react-best-practices`,
`vercel-react-view-transitions` and `web-design-guidelines`, all from commit
`18e8440f8e9e`. `vercel-composition-patterns` moves to that pin, so
`VERCEL_AGENT_SKILLS_LICENSE` names one commit. Upstream renamed its
compiled `AGENTS.md` to `REFERENCE.md`. Each directory takes the upstream
`name:` field. Each skill keeps its upstream text, except for these changes:

- the description is folded onto one line, which the Codex adapter check
  compares;
- a "Local workflow integration" section says that project rules win and
  where the skill applies;
- each skill's `README.md` (upstream build notes) is left out, as in 0072;
- in two compiled `REFERENCE.md` files, five links that upstream broke are
  repointed, so `check-references.py` passes.

Each skill has a Codex adapter. `web-design-guidelines` now bundles its
rules in `references/command.md`, so 0072's objection, a network fetch on
every run, no longer holds.

**Decision — every frontend task loads `vercel-composition-patterns`,
`vite` and `vitest`.** This is the owner's instruction.
`claude/commands/build.md` states it as its own rule, beside the narrower
triggers. Those add `vercel-react-best-practices` for React performance
work and `vercel-react-view-transitions` for animated transitions. The rule
replaces 0072's per-skill triggers for these skills. It also overrides
`/build`'s "only when materially required" default.

**Rejected — *`deploy-to-vercel` and `vercel-cli-with-tokens`.*** The owner
dropped both. The target projects do not deploy to Vercel, and a deploy is
an outward-facing action.

**Rejected — *`vercel-react-native-skills`.*** The owner dropped it: the
target projects are web apps with no React Native code.

**Rejected — *`writing-guidelines`.*** The owner dropped it. It fetched its
rules from an unpinned `main` at run time, and it overlapped the harness
writing rules in `claude/AGENTS.md`. Instead, those rules gained the parts
that fit harness prose: no recap openers, no filler or pressure words,
specific claims over vague qualifiers, link text that names its
destination, bold only for a UI label or a critical fact, and every
acronym or term explained on first use. `check-writing.py` now flags the
filler words in ADRs from this one on. The rest targets Vercel's docs site,
or conflicts with harness files: no em dashes, curly quotes, unwrapped
paragraphs, content types, and TypeScript first.

**Rejected — *`vercel-optimize`.*** It ships 92 script and data files,
about 15,800 lines of Node.js that call the Vercel API. All of them would
have to be read before entering git. It targets Vercel-hosted Next.js,
SvelteKit and Nuxt apps, not the Laravel and Inertia projects. The owner
chose to skip it.

**Rejected — *`react-best-practices` left out (0072).*** Its Next.js server
rules still do not fit Inertia. The integration note limits those rules to
Next.js projects, and the rest applies to any React code.

**Rejected — *Laravel Boost's `inertia-react-development` copied in.*** A
project gets it from Laravel Boost (`boost.json`), pinned to its own
Inertia version. A harness copy would duplicate it and go stale when Boost
updates it. The owner dropped it.

**Revisit if.** A target project deploys to Vercel or ships a React Native
app. Then review the matching upstream skills at the current commit.
