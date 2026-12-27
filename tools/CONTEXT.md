---
title: tools shelf
type: shelf
description: 9 vendored tools.
---

# tools shelf

## Inputs
- Reference: `../CONTEXT.md`

Do not move or rename `ponytail/`. `~/.codex/config.toml` uses its path.

The hooks read the names and the entries from this table. Each vendored repo of this folder must have a row.

| Name | Entry | Load when |
|---|---|---|
| `skill-autopilot` | [open](skill-autopilot/skill-autopilot/SKILL.md) | The user asks for it. The routing matrix has priority |
| `design-md` | [open](design-md/README.md) | `npx @google/design.md lint` |
| `graphify` | [open](graphify/graphify/skill.md) | `graphify update .`, `graphify query` |
| `auto-ontology` | [open](auto-ontology/README.md) | Database semantics (`uv sync` in `mcp/`) |
| `ponytail` | [open](ponytail/README.md) | Audit and tech debt |
| `skillspector` | [open](skillspector/skills/skill-inspector/SKILL.md) | `skillspector scan <path>` |
| `cli-anything` | [open](cli-anything/codex-skill/SKILL.md) | Build a CLI harness |
| `agent-desktop` | [open](agent-desktop/skills/agent-desktop/SKILL.md) | `agent-desktop snapshot -i` |
| `agent-reach` | [open](agent-reach/agent_reach/skill/SKILL.md) | `agent-reach channels`, `agent-reach read <url>` |

## Check
`scripts/check-icm.ps1` exits 0.
