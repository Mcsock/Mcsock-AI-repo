# Personal Agent Configuration - L2 Shelf

Centralizes Mcsock's personal global rules, sanitized Codex/Antigravity configuration templates, Claude global instructions, and machine toolchain notes across all active AI coding agents.

## Shelf Contents

| File | Scope | Source Location on Windows |
|---|---|---|
| [antigravity/rules/coding-and-context.md](antigravity/rules/coding-and-context.md) | No comments in code + `/compact` reminder at 400k tokens | `~/.gemini/config/rules/coding-and-context.md` |
| [antigravity/rules/icm-workspace-routing.md](antigravity/rules/icm-workspace-routing.md) | ICM workspace routing + selective per-project skill loading | `~/.gemini/config/rules/icm-workspace-routing.md` |
| [antigravity/rules/pre-code-research-and-intake.md](antigravity/rules/pre-code-research-and-intake.md) | Ask user domain knowledge first + search GitHub/Reddit/SO/YouTube/Bilibili before coding | `~/.gemini/config/rules/pre-code-research-and-intake.md` |
| [antigravity/mcp_config.template.json](antigravity/mcp_config.template.json) | Sanitized Antigravity MCP servers (`rea`, `context7`, `chrome-devtools`, `agent-desktop`) | `~/.gemini/config/mcp_config.json` |
| [antigravity/plugins-and-settings.template.json](antigravity/plugins-and-settings.template.json) | Installed plugins + portable Antigravity runtime preferences | `~/.gemini/config/config.json` |
| [codex/AGENTS.md](codex/AGENTS.md) | Codex global rules (no comments, 400k auto-compact hygiene, `PROGRESS.md` checkpoints, ICM, selective loading, pre-code intake & research) | `~/.codex/AGENTS.md` |
| [codex/config.template.toml](codex/config.template.toml) | Sanitized Codex runtime config (`400000` auto-compact, `high` reasoning, live web search, memories, `ponytail` plugin, 4 MCP servers) | `~/.codex/config.toml` |
| [claude/CLAUDE.md](claude/CLAUDE.md) | Claude Code global rules synced with Antigravity & Codex pillars | `~/.claude/CLAUDE.md` |
| [tooling-inventory.md](tooling-inventory.md) | Git defaults, `<USERPROFILE>\.local\bin` wrappers, MCP/plugin/skill parity summary | Machine-wide (`~/.local`, `git config`) |

## Global Rule Matrix Across Agents

| Rule Pillar | Antigravity | Codex | Claude Code |
|---|---|---|---|
| **No Comments / No Docstrings in Code** | Yes (`always_on`) | Yes | Yes |
| **400k Context Hygiene & Compacting** | Manual `/compact` reminder at ~400k | `model_auto_compact_token_limit = 400000` + exclude build caches | Covered by shared discipline |
| **ICM Architecture (`icm-architect`)** | Yes (`icm-workspace-routing.md`) | Yes (+ validation script refs) | Yes |
| **Selective Per-Project Skill Loading** | Yes (~8k tokens/step cap) | Yes (~8k tokens/step cap) | Yes (~8k tokens/step cap) |
| **Major-Step Checkpoints (`PROGRESS.md`)** | Conversation artifacts / steps | Explicit `PROGRESS.md` rule | Session handoff |
| **Pre-Code Intake & Prior-Art Search** | Yes (`always_on`) | Yes | Yes |

## Sync & Restore (`scripts/sync-personal-config.ps1`)

Export current machine rules and sanitized templates into the repo:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-personal-config.ps1 -Mode Export
```

Restore global rule files onto a machine (`-DryRun` previews all copies):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-personal-config.ps1 -Mode Apply
```

Also write expanded `mcp_config` and `config.toml` templates (writes `*.from-repo` alongside existing files so live local settings are never overwritten):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-personal-config.ps1 -Mode Apply -IncludeTemplates
```

## Secret-Safety Boundary

- Never commit credentials, credential stores, access keys, SQLite history databases, machine hostnames, local project trust paths, or IPC pipe IDs.
- All home paths are normalized to `<USERPROFILE>` by [../scripts/sync-personal-config.ps1](../scripts/sync-personal-config.ps1).
