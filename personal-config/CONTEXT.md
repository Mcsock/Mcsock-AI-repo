---
title: personal-config shelf
type: shelf
description: Global rules, sanitized config templates and sync.
---

# personal-config shelf

## Inputs
- Reference: `../CONTEXT.md`

`<MCSOCK_REPO>` and `<USERPROFILE>` are filled in on install.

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
| [skills.json](skills.json) | Skill registry: 15 core, 5 packs (Codex `skills-vault/`, Antigravity `plugins/pack-*`) |
| [tooling-inventory.md](tooling-inventory.md) | Reference only |

Install and update with [Agent Doctor](../_shared/agent-doctor.md). Export local rules with `scripts/sync-personal-config.ps1 -Mode Export`.

## Check
`scripts/check-icm.ps1` passes.
