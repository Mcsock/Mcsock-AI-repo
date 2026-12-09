# Mcsock-AI-repo

Monorepo holding 34 vendored AI repositories (`8` Skills, `13` Design, `4` MCP servers, `9` Tools) plus `personal-config/`, structured with **ICM** so agents load in strict priority order: **ICM Architect -> Rules -> Combos (Design | Backend)**.

## Execution Order

| Priority | Layer | Open | Purpose |
|---|---|---|---|
| **1** | **ICM Architect** | [skills/icm-architect/SKILL.md](skills/icm-architect/SKILL.md) / [CONTEXT.md](CONTEXT.md) | Organize workspace hierarchy, contracts (`CONTEXT.md`), and `< 8k` token step scope |
| **2** | **Global Rules** | [personal-config/CONTEXT.md](personal-config/CONTEXT.md) / [karpathy](skills/karpathy-skills/skills/karpathy-guidelines/SKILL.md) | Enforce No-Comments, 400k hygiene, Pre-Code intake & prior-art search, discipline |
| **3A** | **Design Combos** | [_shared/design-guide.md](_shared/design-guide.md) / [design/CONTEXT.md](design/CONTEXT.md) | Separate track: UI/UX, `DESIGN.md`, Tailwind/shadcn/Astryx/MagicUI, Figma, Motion, 3D, Video |
| **3B** | **Backend Combos** | [_shared/backend-guide.md](_shared/backend-guide.md) / [_shared/synergy-pipelines.md](_shared/synergy-pipelines.md) | Separate track: Planning, Graphify, DB Ontology, QA, Desktop/CLI, Reverse Engineering |

## Shelves & Scripts

| Folder / File | Role | Load When |
|---|---|---|
| [_shared/routing-matrix.md](_shared/routing-matrix.md) | Project profiles + 34-weapon routing table (Design vs Backend) | Choosing minimum tools per project |
| [_shared/agent-install.md](_shared/agent-install.md) | Selective install (ICM -> Rules -> Track) & upstream sync guide | Provisioning a workspace or machine |
| [skills/CONTEXT.md](skills/CONTEXT.md) | 8 Agent Skill packs (ICM first, coding discipline, planning, modding) | Loading core workflow/coding skills |
| [design/CONTEXT.md](design/CONTEXT.md) | 16 Design weapons (13 here + 3 cross-refs) | Working on UI, motion, 3D, video, Figma |
| [mcp-servers/CONTEXT.md](mcp-servers/CONTEXT.md) | 4 MCP servers (`figma-context-mcp`, `context7`, `chrome-devtools`, `rea`) | Configuring Figma, docs, Chrome, or RE MCP |
| [tools/CONTEXT.md](tools/CONTEXT.md) | 9 Tools & CLI frameworks (`graphify`, `design-md`, `ponytail`, `cli-anything`, etc.) | Running CLI tools & code/DB graphs |
| [scripts/sync-upstream.ps1](scripts/sync-upstream.ps1) | Pull updates from all 34 upstream repos | Syncing latest upstream commits |
| [scripts/sync-personal-config.ps1](scripts/sync-personal-config.ps1) | Export/apply personal global rules & sanitized configs | Backing up or restoring machine configs |

## Core Rules

1. **ICM -> Rules -> Track Combo:** Establish ICM scoping first, follow personal/coding rules second, then enter either the Design track or Backend track.
2. **Keep Design and Backend separated cleanly:** Load Design packs only for UI/media work and Backend packs only for API/DB/systems/QA/RE work (`<= 8,000` tokens per step).
3. **Never rename or edit upstream folders:** Keep `skills/*`, `design/*`, `mcp-servers/*`, and `tools/*` untouched for `scripts/sync-upstream.ps1` and `~/.codex/config.toml`. Validate edits with `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1`.
