---
title: Selective Agent Install, Rules & Upstream Sync
type: guide
description: Ordered onboarding playbook: 1. ICM setup -> 2. Global Rules apply -> 3. Selective Design vs Backend provisioning -> 4. Upstream sync & walk-test check.
tags: [icm, l3, install, sync, setup]
---

# Selective Agent Install, Rules & Upstream Sync

## Inputs
- Reference: `../CONTEXT.md`
- Reference: `../personal-config/CONTEXT.md`

Provision strictly in order: **1. ICM Workspace** -> **2. Global Rules** -> **3. Single Track (Design OR Backend)** -> **4. Validate**.

## 0. New Machine
Needs Git, Python 3.12+ and Windows PowerShell 5.1 or later. Start each agent you use once so `~/.claude`, `~/.codex` or `~/.gemini/config` exists. The repo can sit in any folder; `<MCSOCK_REPO>` in the rule templates is filled in at install time.

```powershell
git clone https://github.com/Mcsock/Mcsock-AI-repo.git
```

Run the next two from the repo root. Read the preview before applying it.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -DryRun -Install
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -Sync -Install
```

This installs the global rules, the core skills, the Codex skill vault and the pack skills the Claude rules name. It does not install the CLI tools in `~/.local/bin` or the MCP servers; `-Check` lists what is missing. After moving the repo, run `-Sync` again.

## 1. Setup ICM Workspace Skeleton
When a target workspace runs repeatable multi-step workflows or holds structured knowledge:

```powershell
New-Item -ItemType Directory -Force -Path ".agents/skills" | Out-Null
Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\icm-architect" ".agents/skills/"
```

Copy `_tools/links.py` into the workspace `_tools/` folder ([links.py](../_tools/links.py)) and author `AGENTS.md` + `CONTEXT.md` per [icm-architect](../skills/icm-architect/SKILL.md).

## 2. Apply Personal Global Rules (`personal-config/`)
Prefer [Agent Doctor](agent-doctor.md) for backed-up updates and conflict detection. The legacy commands below copy rules directly and can overwrite edits.

Sync `No Comments`, `Pre-Code Intake + Prior-Art Search`, `400k Context Hygiene`, and `ICM -> Rules -> Track` across Antigravity, Codex, and Claude Code:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-personal-config.ps1 -Mode Apply
powershell -ExecutionPolicy Bypass -File .\scripts\sync-personal-config.ps1 -Mode Apply -IncludeTemplates -DryRun
```

## 2B. Slim Global Token Budget (Antigravity, Codex & ~/.agents)
Prevent Antigravity's customization cap from dropping global skills (like `icm-architect`) and keep Codex lean while still auto-routing skills & CLIs:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\optimize-agent-budget.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File .\scripts\optimize-agent-budget.ps1
```

- Keeps `15` lean core skills in `~/.gemini/config/skills/` (`14` + `.system` in `~/.codex/skills/`, `14` in shared `~/.agents/skills/`).
- Packages `102` specialized skills into `5` disabled on-demand packs (`pack-design`, `pack-game-re`, `pack-replica`, `pack-web-desktop-tools`, `pack-dev-extra`) for Antigravity plugins and archives duplicates under `~/.codex/skills-vault/` + `~/.agents/skills-vault/`.
- Isolates the 263-tool `rea` MCP out of global defaults (`rea.cmd` stays available in `~/.local/bin`); global rules auto-read matching pack `SKILL.md` files on demand at 0 idle token cost.

## 3. Copy Track Skills Selectively (Design vs Backend)
Always start with `karpathy-guidelines` (+ needed `fable-5` discipline skills), then copy only **one** track:

- **Design Track** (see [design-guide.md](design-guide.md) and [design/CONTEXT.md](../design/CONTEXT.md)):
  ```powershell
  Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\karpathy-skills\skills\karpathy-guidelines" ".agents/skills/"
  Copy-Item -Recurse -Force "<MCSOCK_REPO>\design\impeccable\.agents\skills\impeccable" ".agents/skills/"
  Copy-Item -Recurse -Force "<MCSOCK_REPO>\design\shadcn-ui\skills\shadcn" ".agents/skills/"
  ```
  Enable `figma-context-mcp` + `chrome-devtools` per [mcp-servers/CONTEXT.md](../mcp-servers/CONTEXT.md) only when working on Figma/Web UI.

- **Backend Track** (see [backend-guide.md](backend-guide.md)):
  ```powershell
  Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\karpathy-skills\skills\karpathy-guidelines" ".agents/skills/"
  Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\mattpocock-skills\skills\engineering\tdd" ".agents/skills/"
  ```
  Target `.claude/skills/` for Claude Code or `.cursor/rules/<name>.mdc` for Cursor.

## 4. Upstream Sync (34 Repos) & Walk-Test Gate
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-upstream.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\sync-upstream.ps1 -Only impeccable,shadcn-ui
powershell -ExecutionPolicy Bypass -File .\scripts\check-icm.ps1
```

Keep folder names in `skills/`, `design/`, `mcp-servers/`, `tools/` unchanged for [sync-upstream.ps1](../scripts/sync-upstream.ps1) and validate with [check-icm.ps1](../scripts/check-icm.ps1).
