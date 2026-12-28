# Mcsock-AI-repo

This repo holds 34 vendored AI repos in `skills/`, `design/`, `mcp-servers/` and `tools/`. Our rules and config are in `personal-config/`. Order: **ICM when applicable -> Global Rules -> Task Router -> Verification**.

## Routing

| Task | Read |
|---|---|
| Add, move or route a folder or document | Load [icm-architect](skills/icm-architect/SKILL.md) before the first change. Then read [CONTEXT.md](CONTEXT.md) |
| Write or change a document | Load [asd-ste100](skills/asd-ste100/SKILL.md) first. Use the [terms](_shared/rule-adherence.md#terms) |
| Do a Spec Kit phase that the user names | Load its `speckit-*` skill first. Then read [specs](specs/CONTEXT.md) |
| Change global rules or sync config | [personal-config](personal-config/CONTEXT.md) |
| Select tools for a task | [routing-matrix.md](_shared/routing-matrix.md) |
| Design, UI, motion, media | [design-guide.md](_shared/design-guide.md) |
| Backend, data, QA, automation, reverse engineering | [backend-guide.md](_shared/backend-guide.md) |
| Learn what a hook does | [Claude Code](_shared/rule-hooks.md), [Codex](_shared/codex-hooks.md) or [Antigravity](_shared/agy-hooks.md) |
| Change or check a hook | [Constitution](.specify/memory/constitution.md). Then [Hook doctor](_shared/rule-hooks.md#hook-doctor) |
| Review the hook log | [Log and audit](_shared/rule-hooks.md#log-and-audit) |
| Use Codex or Gemini from Claude Code | [anti-claudex](anti-claudex/CONTEXT.md) |
| MCP servers | [mcp-servers](mcp-servers/CONTEXT.md) |
| Install, or sync from upstream | [agent-install.md](_shared/agent-install.md) |
| Other guide or script | [_shared](_shared/CONTEXT.md) or [scripts](scripts/CONTEXT.md) |

## Invariants

1. Use one row for each step. The files of a step must have less than 8,000 tokens. Mandatory skills do not count. Record each exception under `## Broken on purpose` in the nearest `CONTEXT.md`.
2. An upstream folder is a vendored repo, for example `skills/spec-kit/`. Do not edit files in it. Do not change its name.
3. If a skill is not installed, find its path in [skills.json](personal-config/skills.json).

## Check

| After you change | Run |
|---|---|
| A document or JSON file | `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` |
| An installed rule or skill | `scripts/agent-doctor.ps1 -Check` |
| Hook code | `python -X utf8 scripts/hook_doctor.py` |
| Another script | Its `scripts/test_*` file |
