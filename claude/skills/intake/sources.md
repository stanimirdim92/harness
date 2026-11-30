# Sources

How to read each provider for the [intake skill](SKILL.md), step 2. The rules
that hold for every provider are in that step. Read only the sections for the
providers this intake uses.

The locator is the first field of a source row in the
[intake template](../../references/templates/intake.md). Use the form given
here, so requirements can cite it.

A tool that is not in the session makes the source unavailable for that
recorded reason. It is never evidence that the source does not exist. When a
tool is missing or its call fails, name the tool and quote the error. Tell
apart authentication, permissions, a wrong site or cloud, an item that was
not found, a tool or API failure, and an integration that is not configured.
When a provider has no integration, say so and ask for the description, the
acceptance criteria, the relevant comments and the linked or parent items.

## Jira

Locator: the issue key, `WF-9`. Cite a part as `WF-9 AC8` or
`WF-9 comment 10231`.

- Prefer a configured `jira` CLI, then Atlassian or Jira MCP tools, then
  contents the user supplies.
- With Atlassian MCP, resolve the cloud ID once, reuse it for the session and
  prefer markdown-formatted content.
- Read title, status, type, priority, assignee, description, acceptance
  criteria or Definition of Done, comments, links, parent and other relevant
  fields. Keep comments that change requirements, criteria, scope, constraints
  or priority. Skip status chatter and social replies.
- Enumerate the whole child hierarchy. When a response does not establish a
  complete child list, query it, for example
  `parent = <KEY> ORDER BY key ASC`, and exhaust pagination.
- Record key, title and status for every child, parent and linked issue, with
  the link's actual relationship type.
- Revision: the issue's `updated` value exactly as returned. It does not cover
  every linked or external change, so record a revision on each row.

## GitHub and other issue trackers

Locator: `<owner>/<repo>#<number>`. Cite a part as
`<owner>/<repo>#12 comment <id>` or `review <id>`.

- Read the body, every comment and review page, and the linked issues and
  pull requests that carry requirements. Use `gh` when it is configured.
- Revision: `updatedAt` as returned.

## Figma and other designs

Locator: `Figma <fileKey> node <nodeId>`. Pin by file key and node id, never
by frame name.

- When any item in scope names a file, frame or node, open it with the Figma
  read tools, `get_metadata` and `get_screenshot`. A link alone is not a read.
  Design often lives on a sibling, parent or linked item, so look across the
  hierarchy.
- Skip cover and thumbnail nodes. They hold no requirements, and
  `get_metadata` on a cover can return tens of thousands of characters.
- Write the text and each visual state a requirement rests on into the intake,
  under that requirement. The reviewer cannot open the link.
- Revision: the file version when the tool gives one.
- On a seat or access failure, give the owner paste-ready feedback for the
  designer. Ask for reauthentication only on an authentication error.
- A design edit happens only on an explicit request.

## Slack and other discussions

Locator: `Slack <channel id> thread <thread_ts>`. Cite a message by its `ts`.

- Read the named message, then page the thread to its end. A thread that was
  not paged to the end is `partially read`.
- Classify after reading: a thread that sets a requirement is a required
  reference; background is context.

## Repository documents, ADRs, ledgers and SARIF

Locator: `repo <path>`. Cite a part as `repo <path> OPEN-005` or
`repo <path> §3`. Revision: `commit <sha>` and the branch that was read.

- Read the document at the revision the source names. A ledger or a review
  file on another branch is read from that branch.
- Label what you take from it: a requirement that the scope inherits, a
  candidate the owner has yet to accept, or an observation.

## Uploaded documents, pasted text and conversation

Locator: `File <name>`, `Pasted <what> <date>` or `Conversation <date>`.
Revision: `supplied <date>`.

- Ask whether a paste is the complete item or an excerpt. A complete snapshot
  is `read`; an excerpt is `partially read`, and the missing part is named.
- For a pasted tracker export, enumeration is complete only when the paste
  shows the children and links, or states that there are none.
- Record only the metadata the paste contains. Leave out timestamps, links and
  page counts it does not show.
