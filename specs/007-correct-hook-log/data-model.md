# Data model: the hook log

The log format is JSON lines. A reader puts the start line and the end line with the same `id` together to one event.

## Refusal

| Field | Type | Rule |
|---|---|---|
| `decision` | text | `refused` |
| `missing` | list of text | All missing steps. Each refusal by the gate has it |
| `rule` | text | Only `upstream`. In old files, the first step, `steps` or `request` |
| `turn` | text | The request |
| `code` | list of text | The code files of the edit, if there are any |

The values of `missing` are `research`, `named`, `karpathy-guidelines`, `ponytail`, `icm-architect` and `asd-ste100`, in this order.

## Step sequence (audit only)

The key is agent, session and step. For `named`, the request is also part of the key.

| Event | Result |
|---|---|
| A refusal has the step | The count increases by one |
| The count becomes three | One LOOP for that refusal, with all steps that became three |
| A permitted edit of code | All counts of the session become zero |

## Session (audit only)

| Field | Source |
|---|---|
| Identity | The name of the session file, or its `session_meta` in Codex |
| Folder | The first `cwd` |
| Start | The first time in the file. Empty for a subagent of Codex |
| Edits | Time, call and path of each edit |

## Suspects

NOSTART is new. NOSTOP has a new reason. The [contract](contracts/log-and-audit.md) shows the text.
