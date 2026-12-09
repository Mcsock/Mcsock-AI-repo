# Mcsock-AI-repo - Workspace Contract

This monorepo stores 34 vendored AI repositories across four shelves (`skills/`, `design/`, `mcp-servers/`, `tools/`) plus `personal-config/`, wrapped in an ICM L0-L3 layer so agents load strictly in order: **1. ICM Architect -> 2. Global Rules -> 3. Combos (Design vs Backend)**.

## Priority Order & Contracts

| Step | Layer | File | Rule |
|---|---|---|---|
| **1** | **ICM Architect** | [skills/icm-architect/SKILL.md](skills/icm-architect/SKILL.md) | Apply L0-L3 scoping only when a project needs structured stages or knowledge maps; keep single-step scripts lean. |
| **2** | **Global Rules** | [personal-config/CONTEXT.md](personal-config/CONTEXT.md) | Enforce No-Comments, 400k hygiene, Pre-Code User Intake + Prior-Art Search, and `karpathy` / `fable-5` discipline. |
| **3A** | **Design Track** | [_shared/design-guide.md](_shared/design-guide.md) | Exclusive home for UI/UX, anti-slop (`impeccable`/`hallmark`), Design Systems, Figma MCP, Motion, 3D & Media combos (`D1`-`D5`). |
| **3B** | **Backend Track** | [_shared/backend-guide.md](_shared/backend-guide.md) | Exclusive home for Architecture, DB, Code Graphs, QA/Security, CLI Harness, Desktop/Web & RE combos (`B1`-`B6`). |

## Shelves & Frozen Paths

| Folder | Role | Rule |
|---|---|---|
| [skills/CONTEXT.md](skills/CONTEXT.md) | Shelf L2 (`8` skill packs) | Keep subfolder names untouched for `sync-upstream.ps1`. |
| [design/CONTEXT.md](design/CONTEXT.md) | Shelf L2 (`13` Design repos + `3` cross-refs) | Keep subfolder names untouched; cross-references `ui-ux-pro-max`, `design-md`, and `figma-context-mcp` without moving them. |
| [mcp-servers/CONTEXT.md](mcp-servers/CONTEXT.md) | Shelf L2 (`4` MCP servers) | Keep subfolder names untouched (`figma-context-mcp`, `context7`, `chrome-devtools`, `rea`). |
| [tools/CONTEXT.md](tools/CONTEXT.md) | Shelf L2 (`9` tools & frameworks) | Keep `tools/ponytail` path frozen (`~/.codex/config.toml` points here). |
| [_shared/routing-matrix.md](_shared/routing-matrix.md) | Factory L3 routing (Design vs Backend profiles) | Load instead of crawling upstream READMEs. |
| [_shared/synergy-pipelines.md](_shared/synergy-pipelines.md) | Factory L3 master flowchart (`D1`-`D5` vs `B1`-`B6`) | Route cleanly between ICM, Rules, Design, and Backend. |
| [_shared/agent-install.md](_shared/agent-install.md) | Factory L3 selective provisioning & sync | Install strictly by project track (Core -> Design / Backend). |

## Maintenance & Check

- Sync personal global rules & sanitized templates: run [scripts/sync-personal-config.ps1](scripts/sync-personal-config.ps1) (`-Mode Export` or `-Mode Apply`).
- Sync all 34 upstream repos: run [scripts/sync-upstream.ps1](scripts/sync-upstream.ps1) (supports `-Only name1,name2` for targeted refreshes and auto-prunes heavy binary caches/demo assets).
- Check every relative link and contract input across ICM docs: run [scripts/check-icm.ps1](scripts/check-icm.ps1) (`powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1`), which wraps [_tools/links.py](_tools/links.py). Must report `0 broken`.
