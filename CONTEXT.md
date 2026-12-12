---
title: Mcsock-AI-repo Workspace Contract
type: contract
description: L1 workspace contract defining shelf roles, frozen paths, Design vs Backend isolation, and automated walk-test checks.
tags: [icm, l1, contract, monorepo]
---

# Mcsock-AI-repo - Workspace Contract

## Inputs
- Reference: `AGENTS.md`

Do NOT load: multiple shelves simultaneously or raw vendored trees under `skills/*`, `design/*`, `mcp-servers/*`, `tools/*` before selecting the exact target file.

## Frozen Shelves (34 Upstream Repos + Personal Config)

| Path | Layer / Scope | Freeze Rule |
|---|---|---|
| [personal-config/CONTEXT.md](personal-config/CONTEXT.md) | L2 Global Rules & templates | Sync via [sync-personal-config.ps1](scripts/sync-personal-config.ps1); sanitize paths as `<USERPROFILE>`. |
| [design/CONTEXT.md](design/CONTEXT.md) | L2 Design Shelf (`13` + `3` refs) | Keep folder names frozen for [sync-upstream.ps1](scripts/sync-upstream.ps1). |
| [skills/CONTEXT.md](skills/CONTEXT.md) | L2 Skills Shelf (`8` packs) | Keep `icm-architect`, `ui-ux-pro-max`, etc. in place. |
| [mcp-servers/CONTEXT.md](mcp-servers/CONTEXT.md) | L2 MCP Shelf (`4` servers) | Keep `figma-context-mcp`, `context7`, `chrome-devtools`, `rea` frozen. |
| [tools/CONTEXT.md](tools/CONTEXT.md) | L2 Tools Shelf (`9` tools) | Keep `tools/ponytail` path frozen (`~/.codex/config.toml` points here). |
| [_shared/synergy-pipelines.md](_shared/synergy-pipelines.md) | L3 Master Flow & Track Split | Routes `ICM -> Rules -> Design | Backend`. |

## Process
1. Apply **ICM Architect** scoping when designing/restructuring multi-step workspaces or knowledge maps; keep single-file tasks minimal.
2. Enforce **Global Rules** (`personal-config/` + `karpathy-guidelines` + `fable-5`): resolve open questions, check relevant sources, emit zero code comments, respect `400k` context limits.
3. Choose [one profile](_shared/routing-matrix.md) per subtask (`_shared/design-guide.md` or `_shared/backend-guide.md`) as needed. Verify the result and read only the targeted entrypoint (`< 8,000` tokens/step).

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` (wraps [_tools/links.py](_tools/links.py) plus AGENTS/contract/token gates). Must exit `0` with `0 broken` links.
