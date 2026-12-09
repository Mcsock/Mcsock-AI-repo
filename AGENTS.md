# Mcsock-AI-repo

Monorepo holding 20 vendored AI weapons (`8` Skill packs, `3` MCP servers, `9` Tools & Frameworks) organized with ICM so agents load only what the active project needs.

## Where things live

| Folder / File | Role | Load When |
|---|---|---|
| [CONTEXT.md](CONTEXT.md) | Repo architecture, frozen paths & selective loading contract | Orienting in the monorepo |
| [_shared/routing-matrix.md](_shared/routing-matrix.md) | Project loading profiles + 20-weapon task routing table | Choosing which skills/tools to load |
| [_shared/synergy-pipelines.md](_shared/synergy-pipelines.md) | Mermaid routing diagram + Combos 1-9 | Coordinating multi-skill workflows |
| [_shared/agent-install.md](_shared/agent-install.md) | Selective per-project install + upstream sync instructions | Installing into a project or syncing |
| [skills/CONTEXT.md](skills/CONTEXT.md) | 8 Agent Skill packs | Needing discipline, planning, UI, modding, or ICM |
| [mcp-servers/CONTEXT.md](mcp-servers/CONTEXT.md) | 3 MCP servers (`context7`, `chrome-devtools`, `rea`) | Configuring docs, browser debug, or RE MCP |
| [tools/CONTEXT.md](tools/CONTEXT.md) | 9 Tools & CLI frameworks | Running `graphify`, `design-md`, `ponytail`, `cli-anything`, etc. |
| [personal-config/CONTEXT.md](personal-config/CONTEXT.md) | Personal global rules & config shelf | Syncing or restoring Antigravity/Codex/Claude setups |
| [scripts/sync-upstream.ps1](scripts/sync-upstream.ps1) | Pull updates from all 20 upstream repos | User asks to update upstream |
| [scripts/sync-personal-config.ps1](scripts/sync-personal-config.ps1) | Export/apply sanitized global rules & templates | Backing up or bootstrapping machine configs |

## Route by task

| Task | Open | Then |
|---|---|---|
| Starting a new project / deciding what to load | [_shared/routing-matrix.md](_shared/routing-matrix.md) | Load only matching packs |
| Combining multiple tools without overlap | [_shared/synergy-pipelines.md](_shared/synergy-pipelines.md) | Pick one combo |
| Installing selected skills into a project | [_shared/agent-install.md](_shared/agent-install.md) | Copy only needed folders |
| Backing up or restoring global rules & configs | [personal-config/CONTEXT.md](personal-config/CONTEXT.md) | Run `scripts/sync-personal-config.ps1` |
| Auditing or updating links in ICM docs | [CONTEXT.md](CONTEXT.md) | Run `scripts/check-icm.ps1` |

## Core rules

1. **Decide per project, load selectively:** Inspect the target project's stack and stage first; load only the skills/tools required now and leave unused ones unloaded.
2. **Keep context lean:** Stay under ~8,000 tokens per step — read one shelf `CONTEXT.md` or one `SKILL.md` at a time, never crawl upstream trees blindly.
3. **Never rename or edit upstream folders:** Keep `skills/*`, `mcp-servers/*`, and `tools/*` untouched for `scripts/sync-upstream.ps1` and `~/.codex/config.toml`. Check edits with `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1`.
