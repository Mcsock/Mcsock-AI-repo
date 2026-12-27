---
title: Mcsock-AI-repo contract
type: contract
description: Shelf roles and the repo check.
---

# Workspace contract

## Inputs
- Reference: `AGENTS.md`

Open one catalog. Then open the one file that the task needs. Do not search all of a vendored repo.

| Shelf | Catalog |
|---|---|
| Rules and config | [personal-config](personal-config/CONTEXT.md) |
| Skills | [skills](skills/CONTEXT.md) |
| Design | [design](design/CONTEXT.md) |
| MCP servers | [mcp-servers](mcp-servers/CONTEXT.md) |
| Tools | [tools](tools/CONTEXT.md) |
| Work that Claude Code gives to Codex or Gemini | [anti-claudex](anti-claudex/CONTEXT.md) |
| Shared guides | [_shared](_shared/CONTEXT.md) |
| Installers, sync, checks and hook code | [scripts](scripts/CONTEXT.md) |
| Spec Kit features | [specs](specs/CONTEXT.md) |
| Link checker | [_tools](_tools/CONTEXT.md) |

`.specify/` and `.claude/` have no contract, because Spec Kit makes most of their files. [specs](specs/CONTEXT.md) tells which files are ours.

## Check
`powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` exits 0 with 0 broken links.
