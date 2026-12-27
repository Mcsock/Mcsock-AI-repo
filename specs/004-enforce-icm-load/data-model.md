# Data Model: Load icm-architect before a new structure file

The feature adds no file type. It extends the state and the log of [spec 003](../003-enforce-ste-documents/data-model.md). This page shows only the differences.

## Structure file

| Condition | Value |
|---|---|
| Type | The name ends with `.md`. Upper case and lower case are equal |
| Commit | The commit does not have the path. Before an edit, this is the current commit. At the end of the turn, it is the commit at the start of the turn |
| One of these three | The name is `CONTEXT.md` or `AGENTS.md`. Or the commit does not have the folder of the file. Or the Git project is this repo |
| Never | An upstream file, a file that Git ignores, a deleted file, a file outside a Git project |

A file in the root of a project has no subfolder. Thus the second of the three conditions is not true for it.

## Edit

| Field | Meaning |
|---|---|
| `gone` | True if a patch deletes the file or moves it away. Only Codex has it ([research R6](research.md)) |

## Load

The mark `loaded` has the name of the skill. Each of the two skills has its own mark. In Codex and Antigravity, one read command can record the two loads.

## Items at the end of the turn

| Key | Condition |
|---|---|
| `icm-load` | The turn made or changed a structure file, the skill is installed, and the session did not load it |

## Fields in the log

| Field | Change |
|---|---|
| `missing` | It can also contain `icm-architect` |
| `rule` | The first missing step. The sequence is `research`, `icm-architect`, `asd-ste100` |
| `absent` | A list of the skills that the edit needs and that are not installed. Before, it was one name |
| `git` | `failed` also if Git cannot read the commit |
