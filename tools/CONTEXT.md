---
title: tools Shelf
type: shelf
description: 9 vendored CLI tools and frameworks split by Core routing, Design tokens (design-md), and Backend/QA/Automation/RE workflows.
tags: [icm, shelf, tools, cli, backend, design-md]
---

# tools - Vendored Tools & Frameworks Shelf (9 Tools)

## Inputs
- Reference: `../CONTEXT.md`
- Reference: `../_shared/design-guide.md`
- Reference: `../_shared/backend-guide.md`

Do NOT load: `design-md` during headless backend tasks, or `auto-ontology` / `cli-anything` during frontend-only UI builds. Preserve `ponytail/` path (`~/.codex/config.toml` points directly here).

## Catalog

| Tool | Entrypoint | Track | Quick Command / Role |
|---|---|---|---|
| `skill-autopilot` | [skill-autopilot](skill-autopilot/skill-autopilot/SKILL.md) | **On demand** | Intent classification & workflow chaining; [routing matrix](../_shared/routing-matrix.md) still decides what to load |
| `design-md` | [design-md](design-md/README.md) | **Design** | `npx @google/design.md lint` / `export --format css-tailwind` (cross-ref: [design/CONTEXT.md](../design/CONTEXT.md)) |
| `graphify` | [graphify](graphify/graphify/skill.md) | **Backend** | `graphify update .`, `graphify query` (AST codebase knowledge graph) |
| `auto-ontology` | [auto-ontology](auto-ontology/README.md) | **Backend / DB** | Semantic DB graph & MCP (`uv sync` in `tools/auto-ontology/mcp`) |
| `ponytail` | [ponytail](ponytail/README.md) | **Backend / QA** | `ponytail-audit`, `ponytail-debt`, `ponytail-review` (**frozen path**) |
| `skillspector` | [skill-inspector](skillspector/skills/skill-inspector/SKILL.md) | **Security** | `uv run skillspector scan <path>` for untrusted skills/MCPs |
| `cli-anything` | [cli-anything](cli-anything/codex-skill/SKILL.md) | **Backend / CLI** | Build tested JSON/REPL CLI harnesses ([HARNESS.md](cli-anything/cli-anything-plugin/HARNESS.md)) |
| `agent-desktop` | [agent-desktop](agent-desktop/skills/agent-desktop/SKILL.md) | **Desktop Auto** | `agent-desktop snapshot -i` (Windows GUI + Accessibility tree) |
| `agent-reach` | [agent_reach](agent-reach/agent_reach/skill/SKILL.md) | **Research** | `agent-reach channels` and `agent-reach doctor` (Web, GitHub, Reddit, X, YouTube extraction) |

## Naming & Sync Rule
Keep subfolder names identical to [sync-upstream.ps1](../scripts/sync-upstream.ps1).

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root.
