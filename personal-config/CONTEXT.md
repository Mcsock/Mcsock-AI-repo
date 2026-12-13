---
title: personal-config Shelf
type: shelf
description: Personal global rules, sanitized MCP/CLI templates, and cross-agent config sync (ICM Priority -> Rules -> Design/Backend tracks).
tags: [icm, shelf, rules, codex, antigravity, claude]
---

# Personal Agent Configuration - L2 Shelf

Centralizes Mcsock's global rules, sanitized Antigravity/Codex/Claude templates, and sync tooling in execution priority order (**1. ICM Architect -> 2. Global Rules -> 3. Track Selection**).

## Inputs
- Reference: `../CONTEXT.md`
- Reference: `../_shared/agent-install.md`

Do NOT load: vendored `skills/*`, `design/*`, or `tools/*` source trees while syncing machine rules.

## Priority Rule Stack Across Agents

| Priority | Rule Pillar | Antigravity | Codex | Claude Code |
|---|---|---|---|---|
| **1** | **ICM Architect (`icm-architect`)** | [icm-workspace-routing.md](antigravity/rules/icm-workspace-routing.md) | Section 1 ([codex/AGENTS.md](codex/AGENTS.md)) | Section 1 ([claude/CLAUDE.md](claude/CLAUDE.md)) |
| **2** | **Global Rules and targeted intake** | [pre-code-research-and-intake.md](antigravity/rules/pre-code-research-and-intake.md) | Section 2 | Section 2 |
| **3** | **Task Router** | [icm-workspace-routing.md](antigravity/rules/icm-workspace-routing.md) | Section 3 | Section 3 |
| **4** | **No Comments / Docstrings in Code** | [coding-and-context.md](antigravity/rules/coding-and-context.md) | Section 4 | Section 4 |
| **5** | **400k Context Hygiene & Compacting** | [coding-and-context.md](antigravity/rules/coding-and-context.md) (`400k` `/compact` prompt) | Section 5 (`400000` in [config.template.toml](codex/config.template.toml)) | Section 5 |
| **6** | **Major-Step Checkpoints** | Artifacts / Steps | Section 6 (`PROGRESS.md`) | Section 6 (`PROGRESS.md`) |

## Templates & Inventory

| File | Role | Target Template / Reference |
|---|---|---|
| [antigravity/mcp_config.template.json](antigravity/mcp_config.template.json) | Sanitized Antigravity MCP servers | `~/.gemini/config/mcp_config.json` |
| [antigravity/plugins-and-settings.template.json](antigravity/plugins-and-settings.template.json) | Installed plugins + portable preferences | `~/.gemini/config/config.json` |
| [codex/config.template.toml](codex/config.template.toml) | Sanitized Codex runtime config (`400000` compact, `high` reasoning, `ponytail`) | `~/.codex/config.toml` |
| [opencli/clis/reddit/search.js](opencli/clis/reddit/search.js) | Reddit search adapter managed by Agent Doctor | `~/.opencli/clis/reddit/search.js` |
| [tooling-inventory.md](tooling-inventory.md) | Machine CLI wrappers, MCP wiring & cross-agent parity | Summary only (`<USERPROFILE>`) |
| [optimize-agent-budget.ps1](../scripts/optimize-agent-budget.ps1) | Global token-budget & on-demand pack organizer | Antigravity, Codex & `~/.agents/skills` |

## Sync & Check
- Use [Agent Doctor](../scripts/agent-doctor.ps1) for protected deployment. See the [runbook](../_shared/agent-doctor.md).
- Export local rules & sanitized templates into repo: `powershell -ExecutionPolicy Bypass -File scripts/sync-personal-config.ps1 -Mode Export`
- Legacy direct copy without drift checks (`-IncludeTemplates` emits `*.from-repo` safely): `powershell -ExecutionPolicy Bypass -File scripts/sync-personal-config.ps1 -Mode Apply`
- Slim global skills into 5 disabled auto-routed track packs & isolate `rea` MCP (Antigravity, Codex, `~/.agents`): `powershell -ExecutionPolicy Bypass -File scripts/optimize-agent-budget.ps1 -DryRun` (omit `-DryRun` to apply)

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` and `powershell -ExecutionPolicy Bypass -File scripts/sync-personal-config.ps1 -Mode Apply -DryRun` from the repo root.
