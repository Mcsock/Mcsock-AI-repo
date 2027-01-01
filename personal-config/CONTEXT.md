---
title: personal-config shelf
type: shelf
description: Global rules, sanitized config templates and sync.
---

# personal-config shelf

## Inputs
- Reference: `../CONTEXT.md`

The installer replaces `<MCSOCK_REPO>` and `<USERPROFILE>` with the real paths.

| File | Installs to |
|---|---|
| [claude/CLAUDE.md](claude/CLAUDE.md) | `~/.claude/CLAUDE.md` |
| [codex/AGENTS.md](codex/AGENTS.md) | `~/.codex/AGENTS.md` |
| [codex/config.template.toml](codex/config.template.toml) | `~/.codex/config.toml` |
| [antigravity/rules](antigravity/rules/icm-workspace-routing.md) | `~/.gemini/config/rules/` |
| [antigravity/mcp_config.template.json](antigravity/mcp_config.template.json) | `~/.gemini/config/mcp_config.json` |
| [antigravity/plugins-and-settings.template.json](antigravity/plugins-and-settings.template.json) | `~/.gemini/config/config.json` |
| [opencli/clis/reddit/search.js](opencli/clis/reddit/search.js) | `~/.opencli/clis/reddit/search.js` |
| [rule hooks](../_shared/rule-hooks.md) | `~/.claude/settings.json`, only with `claude_hooks.py install` |
| [Codex hooks](../_shared/codex-hooks.md) | `~/.codex/hooks.json`, only with `codex_hooks.py install` |
| [Antigravity hooks](../_shared/agy-hooks.md) | `~/.gemini/config/hooks.json`, only with `agy_hooks.py install` |
| [skills.json](skills.json) | Skill registry: 18 core, 5 packs (Codex `skills-vault/`, Antigravity `plugins/pack-*`) |
| [tooling-inventory.md](tooling-inventory.md) | Reference only |

To install or update, use [Agent Doctor](../_shared/agent-doctor.md). To copy the installed rules to this repo, run `scripts/sync-personal-config.ps1 -Mode Export`. The export replaces credentials and unknown values of `env` and `headers` with `<REDACTED>`. Read the diff before you commit it. The rules of only one computer stay on that computer. Refer to "Local rules" in [Agent Doctor](../_shared/agent-doctor.md#behavior).

## Broken on purpose
The same rules are in the files of the three agents, because each agent reads only its own files. The Task Router table is also in [routing-matrix.md](../_shared/routing-matrix.md). If you change a shared rule, change it in each file.

## Check
`scripts/check-icm.ps1` exits 0. `scripts/agent-doctor.ps1 -Check` finds the same Task Router table in each file.
