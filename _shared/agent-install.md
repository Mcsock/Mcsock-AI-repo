---
title: Install and upstream sync
type: guide
description: New machine setup, per-project copy and upstream sync.
---

# Install and sync

## Inputs
- Reference: `../personal-config/CONTEXT.md`

## New Machine
Needs Git, Python 3.12+ and Windows PowerShell 5.1+. Start each agent once so `~/.claude`, `~/.codex` or `~/.gemini/config` exists. The repo can sit in any folder.

```powershell
git clone https://github.com/Mcsock/Mcsock-AI-repo.git
Set-Location Mcsock-AI-repo
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -DryRun -Install
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -Sync -Install
```

Installs rules, core skills, the Codex vault, the five Antigravity packs (`~/.gemini/config/plugins/pack-*`, switched off until you enable them) and the pack skills the Claude rules name. CLI tools and MCP servers are not installed; `-Check` lists what is missing. Run `-Sync` again after moving the repo.

## Optional
- The same rules in Codex: `python -I -B scripts/codex_hooks.py install`, then approve all four entries in `/hooks`. Codex skips hooks that are not approved, so approve again after every reinstall. See [Codex hooks](codex-hooks.md) for verification and removal.
- The same rules in Antigravity CLI: `python -I scripts/agy_hooks.py install`, no approval needed. See [Antigravity hooks](agy-hooks.md).
- Enforce the coding and design rules in Claude Code: `python scripts/claude_hooks.py install`, then start a new chat. Run it again after an update that changes which tools or session events are watched. See [rule-hooks.md](rule-hooks.md). Agent Doctor does not install or check it.
- Delegate to Codex or Gemini from Claude Code: install the CLIs and plugins, see [anti-claudex](../anti-claudex/CONTEXT.md). Agent Doctor does not install them.
- Large projects: `uv tool install graphifyy`. Without it the hook only says it is missing. Upgrade it the way it was installed: `uv tool upgrade graphifyy`, or `py -m pip install --user --upgrade graphifyy` for a pip install.
- Slim existing Antigravity, Codex and `~/.agents` installs: `scripts/optimize-agent-budget.ps1 -DryRun`, then without `-DryRun`.
- Config templates: `scripts/sync-personal-config.ps1 -Mode Apply -IncludeTemplates -DryRun`. Apply replaces rule files.
- One project only: copy the single skill folder you need into its `.claude/skills/` or `.agents/skills/`.

## Upstream sync
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-upstream.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\check-icm.ps1
```
Add `-Only name,name` for some repos. New upstream files hidden by their own `.gitignore` need `git add -f`.

The sync leaves commits to you and keeps the previous folders in the temp path it prints. Then update the installed copies:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -Sync
```
`-Rollback` restores the last backup. `-Check` warns when `graphify` installed with `uv` or `pip install --user` differs from the repo version. It does not look in a custom `UV_TOOL_DIR` or a system-wide pip install.

## Check
`scripts/agent-doctor.ps1 -Check` matches the installed files.
