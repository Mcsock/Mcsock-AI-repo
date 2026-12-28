---
trigger: always_on
description: "Select skills by task and verify results."
---

# Workspace and task routing

ICM when applicable -> Global Rules -> Task Router -> Verification

## 1. ICM (priority 1)
Read the full `~/.gemini/config/skills/icm-architect/SKILL.md` before you do one of these tasks:
- Design, audit or change the structure of a workspace, folder, docs tree, vault, knowledge bundle, context map or system map.
- Create a `CONTEXT.md` or an `AGENTS.md`.
- Create a folder for Markdown documents.

Then obey its steps. After the change, run the check of the workspace, for example `scripts/check-icm.ps1`. If the workspace has no check, run `python -I ~/.gemini/config/skills/icm-architect/scripts/links.py <workspace folder>`. The result must be zero broken links.

Do not load it for the standard source tree of a framework. Do not load it for a task on one file, unless the list above names that task.

## 3. Task Router

- Use one row for each step.
- Use the minimum number of skills, usually 1 to 3. Load only the references that the step needs.
- Before you use a CLI or a flag, make sure that it is available.
- Use a plugin first. If there is no plugin, use a CLI. Use an optional MCP server last.

| Goal | Use first | Verify |
|---|---|---|
| Quick fix | karpathy-guidelines, no-gold-plating, LSP or a type checker, focused search | Reproduce and rerun the smallest check |
| Design | ui-ux-pro-max, one design guide, browser tools | Inspect the affected states and viewport sizes |
| Backend | tdd, Context7 for unfamiliar APIs, graphify in large projects | Run targeted tests and review the diff |
| Code performance | diagnosing-bugs, `fast-anything` or the profiler for the project stack | Reproduce the slowdown and test the affected code path |
| Game & RE | game-recon for asset work, format-specific tools | Check a copy and verify the original stays intact |
| Research | research, first-party sources, relevant community evidence | Separate verified facts from hypotheses |
| Desktop automation | agent-desktop-windows or chrome-devtools for browser tasks | Observe current state and confirm the result |

Reference budgets for each step: 500–1,500 for a question, 2,000–4,000 for a small edit, 8,000 maximum for complex work. The mandatory skills do not count: `karpathy-guidelines`, `ponytail`, `icm-architect`, `asd-ste100` and the `speckit-*` skill of the phase. If a workspace with ICM always needs more for a step, write the reason in the nearest `CONTEXT.md` under `## Broken on purpose`. Divide a broad investigation into phases.

### Skills & CLIs
- To load a skill, read its full `SKILL.md`. Do this only when the step needs it.
- Skills in a disabled pack are in `~/.gemini/config/plugins/<pack>/skills/<skill>/SKILL.md`. Their names and packs are in `<MCSOCK_REPO>/personal-config/skills.json`.
- If that file is not installed, read `<MCSOCK_REPO>/<path>/SKILL.md`. The path is in the same `skills.json`.
- Packs for product work: design (UI, brand, media), game-re (modding, reverse engineering), replica (clone apps).
- Packs for tools and process: web-desktop-tools (browser audits, desktop, CLIs), dev-extra (TDD, research, planning, review).
- Design assets are in `<MCSOCK_REPO>/design/`.
- If these CLIs are in `~/.local/bin`, use them before a large optional MCP server: `rea`, `adb`, `apktool`, `rizin`, `objdump`, `graphify`, `um`, `specify`, `skillspector`, `agent-reach`, `cli-hub`, `agent-desktop`, `ctx7`, `wrangler`, `firebase`, `gcloud`, `android`.
- To change the same code pattern in many places, use `ast-grep`. Read the matches before you apply the change with `-U`.
- If you need the MCP server of a disabled plugin, write `` `[<Name>](customization://<dir>)` ``.

## 6. Verification & Checkpoints
- Compare the result with the request.
- After the last code edit, run the targeted tests and read the diff. If one of these does not apply, tell the user why.
- Update `PROGRESS.md` after each major step, before compaction and before a handoff. Use the same file and keep it short.
- Write three parts in it: verified results, open uncertainties and next actions. Do not mix uncertainties with plans.
- Do not write credentials in it.
- Do not use other tools while you measure performance.
