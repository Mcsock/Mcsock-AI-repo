# Selective Agent Install & Upstream Sync

## 1. Per-Project Selective Provisioning Rule

Do **not** dump all 119 global skills into a target project repo or load every MCP server when a project only needs a small subset. Decide from the project first (see [routing-matrix.md](routing-matrix.md)):

1. Start every coding project with the lean discipline core (`karpathy-guidelines` + needed `fable-5` skills).
2. Add **only** domain skills required by that project's stack (for example: `ui-ux-pro-max` + `design-md` only if building UI; `tdd` / `code-review` for app code; `icm-architect` only for multi-step workspaces, vaults, or repo restructuring).
3. Add new skills or MCP servers on demand as the project enters a new phase rather than pre-loading unused definitions.

## 2. Project-Level Copy Examples

### Antigravity / Codex / OpenCode / Gemini CLI (`.agents/skills/`)

```powershell
New-Item -ItemType Directory -Force -Path ".agents/skills" | Out-Null
Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\karpathy-skills\skills\karpathy-guidelines" ".agents/skills/"
Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\icm-architect" ".agents/skills/"
```

### Claude Code (`.claude/skills/`)

```powershell
New-Item -ItemType Directory -Force -Path ".claude/skills" | Out-Null
Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\karpathy-skills\skills\karpathy-guidelines" ".claude/skills/"
Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\icm-architect" ".claude/skills/"
```

### Cursor (`.cursor/rules/`)

Copy the relevant `SKILL.md` into `.cursor/rules/<skill-name>.mdc`.

## 3. Sync & Validate This Monorepo

Pull the latest commits from all 20 upstream repositories and verify every ICM link:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-upstream.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\check-icm.ps1
```

See [sync-upstream.ps1](../scripts/sync-upstream.ps1) and [check-icm.ps1](../scripts/check-icm.ps1). Keep the `skills/<name>`, `mcp-servers/<name>`, and `tools/<name>` folder names unchanged so upstream sync continues cleanly.

## 4. Apply Personal Global Rules & Templates

To restore Mcsock's global agent rules (`No Comments`, `400k` context hygiene, `ICM routing`, `Selective Skill Loading`, `Pre-Code Intake & Prior-Art Search`) and sanitized MCP/CLI templates onto a machine, see [personal-config/CONTEXT.md](../personal-config/CONTEXT.md) and run [sync-personal-config.ps1](../scripts/sync-personal-config.ps1):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-personal-config.ps1 -Mode Apply
powershell -ExecutionPolicy Bypass -File .\scripts\sync-personal-config.ps1 -Mode Apply -IncludeTemplates -DryRun
```
