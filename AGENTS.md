# Mcsock-AI-repo

34 vendored AI repos in `skills/`, `design/`, `mcp-servers/`, `tools/`, plus `personal-config/`. Order: **ICM when applicable -> Global Rules -> Task Router -> Verification**.

## Routing

| Need | Read |
|---|---|
| Workspace or knowledge structure | [icm-architect](skills/icm-architect/SKILL.md), [CONTEXT.md](CONTEXT.md) |
| Global rules, config sync | [personal-config](personal-config/CONTEXT.md) |
| Pick tools for a task | [routing-matrix.md](_shared/routing-matrix.md) |
| Design, UI, motion, media | [design-guide.md](_shared/design-guide.md) |
| Backend, data, QA, automation, RE | [backend-guide.md](_shared/backend-guide.md) |
| Rule hooks | [Claude Code](_shared/rule-hooks.md), [Codex](_shared/codex-hooks.md) or [Antigravity](_shared/agy-hooks.md) |
| Review the hook log | [Log and audit](_shared/rule-hooks.md#log-and-audit) |
| Codex or Gemini from Claude Code | [anti-claudex](anti-claudex/CONTEXT.md) |
| MCP servers | [mcp-servers](mcp-servers/CONTEXT.md) |
| Install, upstream sync | [agent-install.md](_shared/agent-install.md) |

## Invariants

1. One task profile per step, under 8,000 tokens. Verify the result.
2. Never edit inside upstream folders; keep their names.
3. A skill that is not installed: find its path in [skills.json](personal-config/skills.json). Check a CLI exists before calling it.
4. After edits run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1`; check installs with `scripts/agent-doctor.ps1 -Check`. After changing `rule_hooks.py`, `codex_hooks.py` or `agent_doctor.py` run its `scripts/test_*.py`. Both hook suites use `rule_hooks.py`; `hook_audit.py` is tested in `test_rule_hooks.py`.
