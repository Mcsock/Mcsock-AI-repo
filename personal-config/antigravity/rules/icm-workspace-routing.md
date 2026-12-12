---
trigger: always_on
description: "Select skills by task and verify results."
---

# Workspace and task routing

ICM when applicable -> Global Rules -> Task Router -> Verification

## 1. ICM Architecture & Scoping
- When designing a multi-step workflow workspace, knowledge bundle, context map, system map, or restructuring an existing repo/vault into an agent-ready tree, read `~/.gemini/config/skills/icm-architect/SKILL.md` first.
- Keep ICM scoped to structured multi-step/knowledge workspaces; preserve standard application framework layouts under `spec-kit`, `karpathy-guidelines`, and `graphify`, and keep single-file tasks lean.
- Validate scaffolded or restructured ICM trees with `~/.gemini/config/skills/icm-architect/scripts/` (`links.py`, `index.py`, `quotes.py`, `viz.py`).

## 3. Task Router

Select one row per step from the task goal and stack. Prefer the smallest useful set, usually 1–3 skills. Load only needed references. Check installed CLI capabilities before relying on a new flag. Use a plugin that covers the task, then an available CLI before enabling an optional MCP server.

| Goal | Start here | Verify |
|---|---|---|
| Quick fix | karpathy-guidelines, no-gold-plating, focused search | Reproduce and rerun the smallest check |
| Design | ui-ux-pro-max, one design guide, browser tools | Inspect the affected states and viewport sizes |
| Backend | tdd, Context7 for unfamiliar APIs, graphify for large dependency questions | Run targeted tests and review the diff |
| System & performance | diagnosing-bugs, grounded-progress, platform profiler | Compare repeated runs with a fixed workload |
| Game & RE | game-recon for asset work, format-specific tools | Check a copy and verify the original stays intact |
| Research | research, first-party sources, relevant community evidence | Separate verified facts from hypotheses |
| Desktop automation | agent-desktop-windows or chrome-devtools for browser tasks | Observe current state and confirm the result |

For frame pacing, start with PresentMon. Hold scene, settings and duration fixed. Separate cold and warm runs. Avoid polling, screenshots and shell work during capture. Use a separate WPR trace for unexplained spikes. Report the 1% low formula, frame count, dropped events and measurement overhead. For local AI, compare the same model, prompt, context and backend.

Reference budgets per step range from 500–1,500 tokens for a question to 2,000–4,000 for a small edit and up to 8,000 for complex work. These are targets. Split broad investigations by phase.

### Auto-Routing On-Demand Packs & CLIs
- **Auto-Load Disabled Skills:** Read `SKILL.md` directly via `read_file` from `~/.gemini/config/plugins/<pack>/skills/<skill>/SKILL.md`:
  - `pack-design`: `ui-ux-pro-max`, `ui-styling`, `design*`, `brand`, `banner-design`, `slides`, `fal-assets` (+ `~/Downloads/code/Mcsock-AI-repo/design/`).
  - `pack-game-re`: `mod-any-game`, `port-a-mod`, `mashup-mods`, `publish-mod`, `game-*`, `asset-pipeline`, `blitz3d-decomp`, `showcase-video`, `share-field-notes`, `reverse-engineering*`, `rea-*`.
  - `pack-replica`: `replica-*` (`recon`, `architect`, `design`, `build`, `backend`, `test`, `diff`, `entrepreneur`, `brand`, `launch`, `deploy`).
  - `pack-web-desktop-tools`: Chrome audits (`a11y`, `cookie`, `lcp`, `inspect`, `memory-leak`, `troubleshooting`), `agent-desktop*`/`jev-desktop`, `android-cli`, `cli-anything`, `agent-reach`, `context7-cli`, `find-docs`, `nvidia-ontology-*`.
  - `pack-dev-extra`: `tdd`, `to-spec`/`tickets`/`implement*`, `codebase-design`, `domain-modeling`, `grill*`, `pr`, `prototype`, `research`, `ponytail-*`, `subagent-orchestration`, `skill-*`, `wizard`, `markdown-memory`, `regrounding-summary`.
- **CLIs First & MCPs:** Prefer `~/.local/bin` (`rea.cmd`, `adb.cmd`, `apktool.cmd`, `rizin.cmd`, `objdump.cmd`, `graphify.cmd`, `um.exe`, `specify.exe`, `skillspector.exe`, `agent-reach.exe`, `cli-hub.exe`) & `agent-desktop`/`ctx7`/`wrangler`/`firebase`/`gcloud`/`android`; if a disabled plugin MCP (`pack-game-re`, `cloudflare`, `firebase`, `flutter`, `google-cloud-developer`, `structural-biology`) is required, emit `` `[<Name>](customization://<dir>)` ``.

## 6. Verification & Checkpoints (PROGRESS.md)
- Check the result against the request. Record what passed, what remains uncertain and the next action. Avoid running unrelated tools while measuring performance.
- Reuse PROGRESS.md after major steps and exclude secrets.
