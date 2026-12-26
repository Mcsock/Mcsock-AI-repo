---
trigger: always_on
description: "Select skills by task and verify results."
---

# Workspace and task routing

ICM when applicable -> Global Rules -> Task Router -> Verification

## 1. ICM (priority 1)
- Before designing, auditing or restructuring a multi-step workspace, knowledge bundle, context or system map, folder, docs tree or vault, read `~/.gemini/config/skills/icm-architect/SKILL.md`; verify zero broken links with its `scripts/`.
- Not for single-file tasks or standard framework source trees.

## 3. Task Router

One row per step. Use the fewest skills (usually 1–3) and load only needed references. Check a CLI exists and supports a flag before relying on it. Prefer a plugin, then a CLI, then an optional MCP server.

| Goal | Start here | Verify |
|---|---|---|
| Quick fix | karpathy-guidelines, no-gold-plating, focused search | Reproduce and rerun the smallest check |
| Design | ui-ux-pro-max, one design guide, browser tools | Inspect the affected states and viewport sizes |
| Backend | tdd, Context7 for unfamiliar APIs, graphify in large projects | Run targeted tests and review the diff |
| Code performance | diagnosing-bugs, profiler for the project stack | Reproduce the slowdown and test the affected code path |
| Game & RE | game-recon for asset work, format-specific tools | Check a copy and verify the original stays intact |
| Research | research, first-party sources, relevant community evidence | Separate verified facts from hypotheses |
| Desktop automation | agent-desktop-windows or chrome-devtools for browser tasks | Observe current state and confirm the result |

Reference budgets per step: question 500–1,500 tokens, small edit 2,000–4,000, complex work up to 8,000. These are targets; split broad investigations by phase.

### Skills & CLIs
- Disabled pack skills: read `~/.gemini/config/plugins/<pack>/skills/<skill>/SKILL.md` on demand. Names and packs: `<MCSOCK_REPO>/personal-config/skills.json`. If that file is not installed, read `<MCSOCK_REPO>/<path>/SKILL.md` with the path listed there. Packs: design (UI, brand, media), game-re (modding, reverse engineering), replica (clone apps), web-desktop-tools (browser audits, desktop, CLIs), dev-extra (TDD, research, planning, review). Design assets: `<MCSOCK_REPO>/design/`.
- Prefer `~/.local/bin` CLIs when present (`rea`, `adb`, `apktool`, `rizin`, `objdump`, `graphify`, `um`, `specify`, `skillspector`, `agent-reach`, `cli-hub`; also `agent-desktop`, `ctx7`, `wrangler`, `firebase`, `gcloud`, `android`). If a disabled plugin MCP is required, emit `` `[<Name>](customization://<dir>)` ``.

## 6. Verification & Checkpoints
- Check the result against the request. After the last code edit, run the targeted tests and review the diff, or say why that does not apply. Keep a short `PROGRESS.md` checkpoint (reuse the file) after major steps, before compaction or at handoff: verified results, open uncertainties (kept apart from plans), next actions. No credentials. Avoid unrelated tools while measuring performance.
