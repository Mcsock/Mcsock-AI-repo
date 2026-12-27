---
title: Mcsock-AI-repo contract
type: contract
description: Shelf roles and the repo check.
---

# Workspace contract

## Inputs
- Reference: `AGENTS.md`

Open one shelf file, then the exact target. Do not scan vendored trees.

| Shelf | Catalog |
|---|---|
| Rules and config | [personal-config](personal-config/CONTEXT.md) |
| Skills | [skills](skills/CONTEXT.md) |
| Design | [design](design/CONTEXT.md) |
| MCP servers | [mcp-servers](mcp-servers/CONTEXT.md) |
| Tools | [tools](tools/CONTEXT.md) |
| Antigravity, Claude Code and Codex together | [anti-claudex](anti-claudex/CONTEXT.md) |

## Check
`powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` exits 0 with 0 broken links.
