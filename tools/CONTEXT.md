---
title: tools shelf
type: shelf
description: 11 vendored tools.
---

# tools shelf

## Inputs
- Reference: `../CONTEXT.md`

Do not move or rename `ponytail/`. `~/.codex/config.toml` uses its path.

The hooks read the names and the entries from this table. Each vendored repo of this folder must have a row.

| Name | Entry | Load when |
|---|---|---|
| `design-md` | [open](design-md/README.md) | `npx @google/design.md lint` |
| `graphify` | [open](graphify/graphify/skill.md) | `graphify update .`, `graphify query` |
| `auto-ontology` | [open](auto-ontology/README.md) | Database semantics (`uv sync` in `mcp/`) |
| `ponytail` | [open](ponytail/README.md) | Audit and tech debt |
| `skillspector` | [open](skillspector/skills/skill-inspector/SKILL.md) | `skillspector scan <path>` |
| `cli-anything` | [open](cli-anything/codex-skill/SKILL.md) | Build a CLI harness |
| `agent-desktop` | [open](agent-desktop/skills/agent-desktop/SKILL.md) | `agent-desktop snapshot -i` |
| `agent-reach` | [open](agent-reach/agent_reach/skill/SKILL.md) | `agent-reach channels`, `agent-reach read <url>` |
| `rust-anything` | [open](rust-anything/skills/rust-anything/SKILL.md) | Port code to Rust and compare the two: `rust-anything worth-it` |
| `fast-anything` | [open](fast-anything/skills/fast-anything/SKILL.md) | Find slow code and measure a change |
| `ast-grep` | [open](ast-grep/ast-grep/skills/ast-grep/SKILL.md) | Find and change code by its structure |

## Fast Anything without its MCP server
The skill `fast-anything` names MCP tools, for example `fast_diagnose`. Claude Code and Codex have that server ([installation](../_shared/agent-install.md#code-tools)). Antigravity does not have it. Without the server, use the CLI in the project folder:

| MCP tool in the skill | Command |
|---|---|
| `fast_inspect` | `fast-anything inspect --json` |
| `fast_diagnose`, `fast_scan` | `fast-anything scan --json --quick -- <command>` |
| `fast_status` | `fast-anything status --json` |

The CLI has no command `diagnose`. For the other tools, read `fast-anything --help`.

## Broken on purpose
The route to each of these entries is longer than 8,000 tokens, because the upstream files are long:

- `graphify`: read only the section of the command that you need. If the skill is installed, load it.
- `auto-ontology`: read only the section that you need.
- `rust-anything`: read only the step and the language file that you need.

`ast-grep/` has no license file. Its [README](ast-grep/README.md) says: "This skill follows ast-grep's MIT license for any included documentation or examples." The source is [ast-grep/agent-skill](https://github.com/ast-grep/agent-skill). The owner approved the repo on 2026-12-28.

## Check
`scripts/check-icm.ps1` exits 0.
