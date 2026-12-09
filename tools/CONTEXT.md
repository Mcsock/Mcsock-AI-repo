# tools - Vendored Tools & Frameworks Shelf (9 Tools)

Load only the tool required by the active track or project phase. Do **not** move or rename `ponytail/` or `design-md/` because external configs and [sync-upstream.ps1](../scripts/sync-upstream.ps1) depend on exact paths.

## Inputs
- Reference: `../_shared/routing-matrix.md`
- Reference: `../_shared/design-guide.md`
- Reference: `../_shared/backend-guide.md`

## Catalog

| Tool | Entrypoint | Track | Quick Setup / CLI |
|---|---|---|---|
| `skill-autopilot` | [skill-autopilot/SKILL.md](skill-autopilot/skill-autopilot/SKILL.md) | **Core Router** | Intent-to-skill router and chain resolver |
| `design-md` | [design-md/README.md](design-md/README.md) | **Design** | `npx @google/design.md spec` / `lint` / `export --format css-tailwind` (cross-referenced in [design/CONTEXT.md](../design/CONTEXT.md)) |
| `graphify` | [graphify/skill.md](graphify/graphify/skill.md) | **Backend** | `pip install -e tools/graphify` -> `graphify update .`, `graphify query`, `graphify path` |
| `auto-ontology` | [auto-ontology/README.md](auto-ontology/README.md) | **Backend / DB** | Semantic DB graph + MCP (`uv sync` in `tools/auto-ontology/mcp`, skills in `auto-ontology/skills/`) |
| `ponytail` | [ponytail/README.md](ponytail/README.md) | **Backend / QA** | Tech debt & review (`ponytail/skills/ponytail-*`). Frozen path for Codex marketplace! |
| `skillspector` | [skill-inspector/SKILL.md](skillspector/skills/skill-inspector/SKILL.md) | **Security** | `uv run skillspector scan <path>` (in `tools/skillspector`) |
| `cli-anything` | [cli-anything/SKILL.md](cli-anything/codex-skill/SKILL.md) | **Backend / CLI** | Build tested JSON/REPL CLI harnesses from source (`cli-anything-plugin/HARNESS.md`) |
| `agent-desktop` | [agent-desktop/SKILL.md](agent-desktop/skills/agent-desktop/SKILL.md) | **Desktop Auto** | `npm install -g @vercellabs/agent-desktop` -> `agent-desktop snapshot -i` |
| `agent-reach` | [agent_reach/SKILL.md](agent-reach/agent_reach/skill/SKILL.md) | **Research** | `pip install -e tools/agent-reach` -> `agent-reach doctor` |

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root to verify all shelf links resolve.
