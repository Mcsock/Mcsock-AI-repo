# Mcsock-AI-repo

Monorepo holding 34 vendored AI repositories across four shelves (`skills/`, `design/`, `mcp-servers/`, `tools/`) plus `personal-config/`. Follow **ICM when applicable -> Global Rules -> Task Router -> Verification**.

## Priority Routing

| Step | Layer | Go To | Scope / Trigger |
|---|---|---|---|
| **1** | **ICM Architect** | [icm-architect](skills/icm-architect/SKILL.md) / [CONTEXT.md](CONTEXT.md) | Multi-step workspace, knowledge bundle, context/system map, or `< 8k` token contract routing |
| **2** | **Global Rules** | [personal-config](personal-config/CONTEXT.md) / [karpathy](skills/karpathy-skills/skills/karpathy-guidelines/SKILL.md) / [fable-5](skills/fable-5-skills/SKILL.md) | Always apply: No-Comments, targeted intake and research, 400k hygiene, surgical diffs |
| **3A** | **Design Track** | [design-guide.md](_shared/design-guide.md) / [design/CONTEXT.md](design/CONTEXT.md) | Web UI, `DESIGN.md`, Tailwind/shadcn/Astryx/MagicUI, Figma MCP, Motion, GSAP, Three.js, Video |
| **3B** | **Backend Track** | [backend-guide.md](_shared/backend-guide.md) / [skills/CONTEXT.md](skills/CONTEXT.md) / [tools/CONTEXT.md](tools/CONTEXT.md) | APIs, DB schemas (`auto-ontology`), `graphify`, `spec-kit`, TDD, QA (`ponytail`), CLI, RE (`rea`) |
| **Ref** | **Track Matrix & Setup** | [routing-matrix.md](_shared/routing-matrix.md) / [synergy-pipelines.md](_shared/synergy-pipelines.md) / [agent-install.md](_shared/agent-install.md) | Project loading profiles, combo flow diagram, selective workspace copy & [sync-upstream.ps1](scripts/sync-upstream.ps1) |
| **MCP** | **MCP Servers** | [mcp-servers/CONTEXT.md](mcp-servers/CONTEXT.md) | Enable only needed servers (`figma-context-mcp`, `chrome-devtools`, `context7`, `rea`) |

## Core Invariants

1. Use [one task profile](_shared/routing-matrix.md) per step. Target <8,000 tokens. Verify the result.
2. Keep upstream folders (`skills/*`, `design/*`, `mcp-servers/*`, `tools/*`) immutable so `sync-upstream.ps1` and `~/.codex/config.toml` stay intact.
3. Verify edits with `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` (`0 broken` links and passing token budgets).

4. A named skill that is not installed: look up its path in [skills.json](personal-config/skills.json). Check a CLI exists before calling it.
5. Check installed rules and skills with [Agent Doctor](scripts/agent-doctor.ps1) `-Check`.
