# Data Model: Load asd-ste100 before a document edit

The feature adds no file type. It adds fields to the state and the log that the hooks already have.

## Edit

One changed file of one edit call.

| Field | Meaning |
|---|---|
| `file_path` | The path as the agent wrote it |
| `content` | The full new text. Only for a call that writes the full file |
| `old_string`, `new_string` | The old text and the new text. For a patch: the lines of that file |

Rule: the edit counts only if the new text adds something to the old text ([research R2](research.md)).

## Load

| Agent | Record |
|---|---|
| Claude Code | The transcript. After the first check, a mark `loaded` for the session and the skill |
| Codex, Antigravity | A line with `kind: load` and the skill name in the evidence file of the session |

States: no load, then a load. A load stays valid until the session ends.

## Snapshot of a turn

Each file with uncommitted changes has three values: the stamp, the old lines and the checksum of the file.

| File | Old lines |
|---|---|
| Code | The checksums of its comments, as before |
| Document | For each line, the checksums of its words |
| Other | `null` |

If a document has `null`, an older hook made the snapshot. The hook then does not check that document in that turn.

## Items at the end of the turn

| Key | Condition |
|---|---|
| `ste-load` | A document changed, the skill is installed, and the session did not load it |
| `ste-lint` | A changed line has a hard violation |
| `ste-language` | A changed line has Vietnamese text |

## New fields in the log

| Field | Meaning |
|---|---|
| `missing` | All steps that one refusal names, for example `research` and `asd-ste100` |
| `rule` | The first of these steps |
| `absent` | The skill is not installed, and the edit passed |
| `linter` | `failed` if the linter gave no result |
