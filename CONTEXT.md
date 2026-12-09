# Mcsock-AI-repo - Workspace Contract

This monorepo stores 20 vendored AI repositories across three shelves (`skills/`, `mcp-servers/`, `tools/`), wrapped in an ICM L0-L3 layer so agents load only the playbooks and tools relevant to the target project.

## Shelves & Frozen Paths

| Folder | Role | Rule |
|---|---|---|
| [skills/CONTEXT.md](skills/CONTEXT.md) | Shelf L2 (`8` skill packs) | Keep subfolder names untouched for `sync-upstream.ps1`. |
| [mcp-servers/CONTEXT.md](mcp-servers/CONTEXT.md) | Shelf L2 (`3` MCP servers) | Keep subfolder names untouched for `sync-upstream.ps1`. |
| [tools/CONTEXT.md](tools/CONTEXT.md) | Shelf L2 (`9` tools & frameworks) | Keep `tools/ponytail` path frozen (`~/.codex/config.toml` points here). |
| [_shared/routing-matrix.md](_shared/routing-matrix.md) | Factory L3 routing & project profiles | Load instead of crawling upstream READMEs. |
| [_shared/synergy-pipelines.md](_shared/synergy-pipelines.md) | Factory L3 combo workflows | Use to avoid overlapping skill chains. |
| [_shared/agent-install.md](_shared/agent-install.md) | Factory L3 install & upstream sync | Selective per-project install guide + sync workflow. |
| [personal-config/CONTEXT.md](personal-config/CONTEXT.md) | Shelf L2 (personal agent config) | Sanitized global rules, MCP/runtime templates & sync rules. |

## Selective Skill & Tool Loading

- Inspect the target project first (stack, database, UI needs, workflow vs app code, existing tools).
- Load **only** the skills, MCP servers, and tools the project actually needs now — skip everything unused to keep context small and token cost low.
- Never bulk-copy all skills into a target project's `.agents/skills/` or `.claude/skills/`; follow [_shared/agent-install.md](_shared/agent-install.md).

## Maintenance & Check

- Sync personal global rules & sanitized templates: run [scripts/sync-personal-config.ps1](scripts/sync-personal-config.ps1) (`-Mode Export` or `-Mode Apply`).
- Sync the 20 upstream repos: run [scripts/sync-upstream.ps1](scripts/sync-upstream.ps1) (upstream folders hold their own files; L0-L3 ICM contracts live outside them).
- Check every relative link and contract input across ICM docs: run [scripts/check-icm.ps1](scripts/check-icm.ps1) (`powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1`), which wraps [_tools/links.py](_tools/links.py). Must report `0 broken`.
