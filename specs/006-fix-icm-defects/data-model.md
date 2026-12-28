# Data Model: Fix the ICM defects and the other open defects

The feature adds no saved file type. It adds one field to an item in the saved turn of the hooks.

## Structure error

One line of text: `<file>: <error>`. The check prints all errors and then exits with 1.

## Route

| Field | Source |
|---|---|
| Shelf | `skills`, `design`, `mcp-servers` or `tools` |
| Name and entry | The first two columns of the table in the contract of the shelf |
| Size | `AGENTS.md` + contract + entry, in bytes, divided by 4 |
| Exception | A line ``- `name`: reason`` under `## Broken on purpose` in the same contract |

A route longer than 8,000 tokens without an exception is an error. An exception for a shorter route is also an error.

## Named item

| Field | Meaning |
|---|---|
| `lsp` | The file extensions that the language servers of the plugin handle. It exists only for a plugin that has a language server |

A saved turn without this field stays valid.

## Config folder

| Agent | Variable | Without the variable |
|---|---|---|
| Claude Code | `CLAUDE_CONFIG_DIR` | `~/.claude`, and `~/.claude.json` next to it |
| Codex | `CODEX_HOME` | `~/.codex` |

With the variable of Claude Code, `.claude.json` is in the folder. An empty value is the same as no value.
