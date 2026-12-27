# Mcsock-AI-repo

34 vendored AI repos in `skills/`, `design/`, `mcp-servers/`, `tools/`, plus `personal-config/`. Order: **ICM when applicable -> Global Rules -> Task Router -> Verification**.

## Routing

| Need | Read |
|---|---|
| Add, move or route a folder or doc | [icm-architect](skills/icm-architect/SKILL.md) before the first file, then [CONTEXT.md](CONTEXT.md) |
| A Spec Kit phase the owner names | Load its `speckit-*` skill first, then only the files of the feature in `.specify/feature.json` that the phase names |
| Global rules, config sync | [personal-config](personal-config/CONTEXT.md) |
| Pick tools for a task | [routing-matrix.md](_shared/routing-matrix.md) |
| Design, UI, motion, media | [design-guide.md](_shared/design-guide.md) |
| Backend, data, QA, automation, RE | [backend-guide.md](_shared/backend-guide.md) |
| Rule hooks | [Claude Code](_shared/rule-hooks.md), [Codex](_shared/codex-hooks.md) or [Antigravity](_shared/agy-hooks.md) |
| Change or check a hook | [Constitution](.specify/memory/constitution.md), then [Hook doctor](_shared/rule-hooks.md#hook-doctor) |
| Review the hook log | [Log and audit](_shared/rule-hooks.md#log-and-audit) |
| Codex or Gemini from Claude Code | [anti-claudex](anti-claudex/CONTEXT.md) |
| MCP servers | [mcp-servers](mcp-servers/CONTEXT.md) |
| Install, upstream sync | [agent-install.md](_shared/agent-install.md) |

## Invariants

1. One task profile per step, under 8,000 tokens. Verify the result.
2. Never edit inside upstream folders; keep their names.
3. A skill that is not installed: find its path in [skills.json](personal-config/skills.json). Check a CLI exists before calling it.
4. After edits run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1`; check installs with `scripts/agent-doctor.ps1 -Check`. After every change to hook code run `python -X utf8 scripts/hook_doctor.py` (includes the hook tests); after `agent_doctor.py`, its `scripts/test_*.py`.
