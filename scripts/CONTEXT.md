---
title: scripts shelf
type: shelf
description: Installers, sync, repo checks and hook code.
---

# scripts shelf

## Inputs
- Reference: the guide in the row you need

| Script | Job | Guide |
|---|---|---|
| `check-icm.ps1`, `icm_links.py`, `icm_structure.py` | Links, structure, start-up size and STE of the documents in this repo | [AGENTS.md](../AGENTS.md) |
| `agent-doctor.ps1`, `agent_doctor.py`, `probe_tools.py` | Check, install, sync, roll back and probe the agents | [agent-doctor.md](../_shared/agent-doctor.md) |
| `sync-personal-config.ps1` | Copy rules between this repo and the agents | [personal-config](../personal-config/CONTEXT.md) |
| `sync-upstream.ps1` | Update the vendored repos | [agent-install.md](../_shared/agent-install.md) |
| `optimize-agent-budget.ps1` | Move skills in the home folders of the agents. Skills that Windows does not need go to `skills-removed`. Run it with `-DryRun` first | None |
| `claude_hooks.py`, `rule_hooks.py` | Core of the three hook sets, and the shared checks | [rule-hooks.md](../_shared/rule-hooks.md) |
| `codex_hooks.py`, `agy_hooks.py` | Code for one agent only | [codex-hooks.md](../_shared/codex-hooks.md), [agy-hooks.md](../_shared/agy-hooks.md) |
| `dsh_hooks.py` | Code for DeepSeek Harness only | [deepseek.md](../anti-claudex/deepseek.md) |
| `hook_doctor.py`, `hook_audit.py` | Test the hooks. Review their log | [rule-hooks.md](../_shared/rule-hooks.md#hook-doctor) |
| `hook_stress.py` | Play difficult cases for the hooks. The doctor runs it | [rule-hooks.md](../_shared/rule-hooks.md#stress-cases) |

Before you change hook code, read the [constitution](../.specify/memory/constitution.md). When you save `claude_hooks.py` or `rule_hooks.py`, Claude Code and Antigravity use the new code immediately.

## Check
- For a hook file, run `python -X utf8 scripts/hook_doctor.py --only <rule>` during the change. After the last change, run `python -X utf8 scripts/hook_doctor.py` one time. It includes all Python tests of this folder and `check-icm.ps1`. Thus do not run them again on the same code.
- For another script, run its `test_*` file.
- If the script has no `test_*` file, run it and read its result.
