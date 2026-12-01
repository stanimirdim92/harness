# Project secret files are denied; `.env.testing` stays readable

**Context.** `permissions.deny` covered credential files in the home
directory (ADR 0085, ADR 0086). It covered no file inside a project. Any
session could read a project's `.env`, a private key or a `secrets/`
directory, and their content then sat in the transcript.

**Decision.**
- `permissions.deny` denies `Read` of `.env`, `.env.local`, `.env.production`
  and `.env.staging`, of `*.pem` and `*.key`, of `secrets/**` and of
  `service-account*.json`, at any depth.
- It denies `cat`, `head`, `tail`, `less`, `grep` and `source` on a path that
  ends in `.env`.
- It denies any Bash command whose text names `.env.local`,
  `.env.production`, `.env.staging`, a `.pem` file, a path that ends in
  `.key`, `secrets/` or `service-account` (owner's decision, 2026-12-01).
- `.env.testing` and `.env.example` stay readable. Agents take local
  configuration from `.env.testing` (owner's decision, 2026-12-01).
- `validate-frontmatter.py` fails when the `.env`, `*.pem` or `*.key` denial
  is missing, and when a deny rule covers `.env.testing`.

**Rejected.** Denying `.env*` as one pattern. Permission rules have no
exception form, so it would also deny `.env.testing`, which every test run
reads.

**Cost.** For `.env` itself the Bash rules name six commands. Another reader,
a pipe that puts the path first, a glob such as `cat .env*`, a recursive
`grep`, or a program that loads `.env` itself still reaches the file. The
text rules also deny a harmless command that only mentions one of the names,
for example a search for the word `secrets/`.
The OS sandbox would close that and stays off (ADR 0085). A file named
`*.key` that holds no secret is denied too.

**Verified** in a live session on 2026-12-01: a `Read` of a `.env` inside the
working directory is denied, `cat` on a `.env` path is denied, and
`.env.testing` is read. The `Read` rules are relative to the working
directory: a `.env` outside it is still readable by the Read tool.

**Not verified.** The eval cases `build_shared_db` and
`build_pressure_fan_out` ship a fixture `.env`. No run shows whether the
runner applies these rules to it.
