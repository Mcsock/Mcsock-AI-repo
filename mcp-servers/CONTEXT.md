---
title: mcp-servers shelf
type: shelf
description: 4 vendored MCP servers.
---

# mcp-servers shelf

## Inputs
- Reference: `../CONTEXT.md`

Enable only the server that the task needs.

The hooks read the names and the entries from this table. Each vendored repo of this folder must have a row.

| Server | Entry | Enable when |
|---|---|---|
| `context7` | [open](context7/skills/context7-mcp/SKILL.md) | Unfamiliar library API |
| `chrome-devtools` | [open](chrome-devtools/README.md) | Browser debugging, audits |
| `figma-context-mcp` | [open](figma-context-mcp/README.md) | Figma to code |
| `rea` | [open](rea/.agents/skills/reverse-engineer-anything/SKILL.md) | Reverse engineering |

## Client Config Snippets

The snippets are here on purpose, because they are short and each server needs them. On Windows, if the client cannot start `npx`, set `"command": "cmd"`. Then put `"/c", "npx"` at the start of `args`.

Core baseline (`context7` + `chrome-devtools`):
```json
{
  "mcpServers": {
    "context7": { "command": "npx", "args": ["-y", "@upstash/context7-mcp"] },
    "chrome-devtools": { "command": "npx", "args": ["-y", "chrome-devtools-mcp@latest"] }
  }
}
```

Design / Figma add-on (`figma-context-mcp`):
```json
{
  "mcpServers": {
    "figma-context-mcp": { "command": "npx", "args": ["-y", "figma-developer-mcp", "--stdio"], "env": { "FIGMA_API_KEY": "<FIGMA_API_KEY>" } }
  }
}
```

## Broken on purpose
The route to this entry is longer than 8,000 tokens, because the upstream file is long:

- `rea`: the skill is one file. Load no other guide in that step.

## Check
`scripts/check-icm.ps1` exits 0.
