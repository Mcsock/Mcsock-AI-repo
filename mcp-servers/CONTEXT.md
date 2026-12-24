---
title: mcp-servers Shelf
type: shelf
description: 4 vendored MCP servers split by Design Track (figma-context-mcp, chrome-devtools) and Backend/RE Track (context7, chrome-devtools, rea).
tags: [icm, shelf, mcp, figma, context7, chrome-devtools, rea]
---

# mcp-servers - Vendored MCP Servers Shelf (4 Servers)

## Inputs
- Reference: `../CONTEXT.md`
- Reference: `../_shared/design-guide.md`
- Reference: `../_shared/backend-guide.md`

Do NOT load: unused MCP server schemas; enable `figma-context-mcp` only for Figma/UI tasks and `rea` only for reverse engineering.

## Catalog

| Server | Entrypoint | Track | When to Enable |
|---|---|---|---|
| `figma-context-mcp` | [figma-context-mcp](figma-context-mcp/README.md) | **Design** | Extract exact Figma node layout, spacing & tokens for Figma-to-Code UI builds. |
| `chrome-devtools` | [chrome-devtools](chrome-devtools/README.md) | **Design + Web QA** | Live browser DOM/CSS inspection, network/cookies, LCP, and A11y audits (`chrome-devtools/skills/`). |
| `context7` | [context7-mcp](context7/skills/context7-mcp/SKILL.md) | **Backend + UI Libs** | Live official API docs for external libraries before calling unfamiliar SDKs. |
| `rea` | [reverse-engineer-anything](rea/.agents/skills/reverse-engineer-anything/SKILL.md) | **Backend / RE** | Static & dynamic binary/APK/web-bundle reverse engineering ([README](rea/README.md)). |

## Client Config Snippets

On Windows, if the client cannot start `npx`, set `"command": "cmd"` and put `"/c", "npx"` at the start of `args`.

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

## Naming & Sync Rule
Keep subfolder names identical to [sync-upstream.ps1](../scripts/sync-upstream.ps1).

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root.
