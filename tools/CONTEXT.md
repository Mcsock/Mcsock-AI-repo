# tools - Vendored Tools & Frameworks Shelf (9 Tools)

Load only the tool required by the active task or project phase. Do **not** move or rename `ponytail/` because `~/.codex/config.toml` points directly to it.

## Inputs
- Reference: `../_shared/routing-matrix.md`
- Reference: `../_shared/synergy-pipelines.md`

## Catalog

| Tool | Entrypoint | Quick Setup / CLI |
|---|---|---|
| `graphify` | [graphify/skill.md](graphify/graphify/skill.md) | `pip install -e tools/graphify` -> `graphify update .`, `graphify query`, `graphify path` |
| `auto-ontology` | [auto-ontology/README.md](auto-ontology/README.md) | Semantic DB graph + MCP (`uv sync` in `tools/auto-ontology/mcp`, skills in `auto-ontology/skills/`) |
| `design-md` | [design-md/README.md](design-md/README.md) | `npx @google/design.md spec` / `lint` / `export --format css-tailwind` |
| `skill-autopilot` | [skill-autopilot/SKILL.md](skill-autopilot/skill-autopilot/SKILL.md) | Intent-to-skill router and chain resolver |
| `agent-desktop` | [agent-desktop/SKILL.md](agent-desktop/skills/agent-desktop/SKILL.md) | `npm install -g @vercellabs/agent-desktop` -> `agent-desktop snapshot -i` |
| `agent-reach` | [agent_reach/SKILL.md](agent-reach/agent_reach/skill/SKILL.md) | `pip install -e tools/agent-reach` -> `agent-reach doctor` |
| `skillspector` | [skill-inspector/SKILL.md](skillspector/skills/skill-inspector/SKILL.md) | `uv run skillspector scan <path>` (in `tools/skillspector`) |
| `ponytail` | [ponytail/README.md](ponytail/README.md) | Tech debt & review (`ponytail/skills/ponytail-*`). Frozen path for Codex marketplace! |
| `cli-anything` | [cli-anything/SKILL.md](cli-anything/codex-skill/SKILL.md) | Build tested JSON/REPL CLI harnesses from source (`cli-anything-plugin/HARNESS.md`) |

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root to verify all links resolve.
