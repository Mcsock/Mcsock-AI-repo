# Contract: the log line and the output of the audit

## End line of a refusal

```json
{"id": "1-2", "t": 1, "end": 1, "ms": 5, "decision": "refused", "missing": ["named", "icm-architect", "asd-ste100"]}
```

There is no `rule` in this line. A refusal for an upstream file has `"rule": "upstream"` and no `missing`.

## Message after a failed write

| Agent | Where | Text |
|---|---|---|
| Claude Code, Codex | `systemMessage` in the JSON. If there is another message, the new one is on the next line | `The <agent> rule hook could not write its log in <folder>, so the audit misses this work: <error>` |
| Antigravity | stderr | The same text |

The rest of the JSON and the exit code do not change.

## `hook_audit.py [days] [part of a project path]`

- The line of a project shows `refused N` for the number of refusals. It then shows `refused:<step> N` for each step.
- `LOOP`: `refused 3 times in a row by <step>, <step>: <action>`.
- `NOSTART`: `no SessionStart in the log, <number or no> log lines`.
- `NOSTOP`: the text of today for code edits, or `no Stop came after this request`.
- The command reads `CLAUDE_CONFIG_DIR` and `CODEX_HOME`, and also the usual folders.
