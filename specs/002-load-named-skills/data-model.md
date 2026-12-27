# Data Model: Load the named items and the code skills

## Named item

One record in the list `named` of the turn state. [research.md](research.md) R5 gives the sources.

| Field | Meaning |
|---|---|
| `name` | The correct name, for example `icm-architect` or `codex:review` |
| `kinds` | One or more of `skill`, `plugin`, `cli`, `mcp`, `entry`, `server`. Empty if no item has that name. `entry` is an item of an ICM table that is not an installed skill. `server` is such an item of the table `mcp-servers/` |
| `here` | True if the agent that runs has the item |
| `file` | The path of `SKILL.md` for a skill, the path of the entry file for `entry`, else empty |
| `skill` | Only for `entry`: the installed skill to which the entry file belongs. The field is not there if there is no such skill |
| `family` | Only for `entry` without `skill`: the installed skills of the same family, for example the `speckit-*` skills. The field is not there if there is no such skill |

Rules:
- A new request replaces the list. A second message in an open turn adds to it. An automatic message does not remove a name. A message is automatic only if it has no text outside its tags. A message that contains only pasted text is a request of the owner.
- A name is one time in the list.

## Load of a code skill

A sequence of events for one conversation: `load` of a skill, or `compact`. The skill is valid at a time if the last event before that time is a `load` of that skill.

| Agent | Source of the events |
|---|---|
| Claude Code | The main transcript |
| Codex | The evidence file, kinds `load` and `compact` |
| Antigravity | The evidence file, kind `load`. There is no `compact` |

## Load of a named item

| Kind | Period | Evidence |
|---|---|---|
| `skill` | The session | A load of that skill in the main session or a subagent |
| `plugin` | The request | A command, a skill, an agent or an MCP tool of that plugin |
| `cli` | The request | A shell command that starts with the name |
| `mcp`, `server` | The request | A tool call of that server |
| `entry` with `skill` | The session | A load of that skill |
| `entry` without `skill` | The session | One call that shows the full entry file |

One of the kinds is sufficient.

## `Chưa nạp:` line

A line with the correct name, a separator and a reason. For GATE-NAMED, it can be in each reply of the request. For STOP-NAMED, it must be in the last reply.

## Log

| Field | Event | Meaning |
|---|---|---|
| `named` | Start of the request, edit, Stop | The names in the request |
| `unloaded` | Edit, Stop | The names that are not loaded |
| `missing` | Edit | The missing steps: `research`, `named` or the name of a skill |
| `left` | Stop | The open items. New: `code-skills` and `named` |
