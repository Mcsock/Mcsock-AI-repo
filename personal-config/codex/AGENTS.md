# Global Rules

ICM when applicable -> Global Rules -> Task Router -> Verification

## 1. Workspace Architecture (ICM) — Priority 1
- When designing a multi-step workflow workspace, knowledge bundle, context map, system map, or auditing/restructuring a folder, docs tree, or vault into an agent-ready tree, read `~/.codex/skills/icm-architect/SKILL.md` first.
- Keep ICM scoped to multi-step/knowledge workspaces; preserve standard framework source trees and keep single-file tasks lean.
- Validate ICM workspaces with `~/.codex/skills/icm-architect/scripts/` (`links.py`, `index.py`, `quotes.py`, `viz.py`) and verify zero broken links.

## 2. Global Rules

Reuse confirmed requirements. Ask only for missing information that changes the result or needs permission. For new or uncertain work, check the relevant prior art before coding. Prefer official docs and source, then use issue trackers, forums or videos when they address a specific gap. Summarize important findings and edge cases. Keep changes scoped to the request. For code, start with karpathy-guidelines and add only relevant discipline skills.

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

### On-Demand Packs & CLI Auto-Routing
- **Auto-Load Vault Skills:** Read non-core `SKILL.md` directly from `~/.codex/skills-vault/<pack>/<skill>/SKILL.md` (+ `~/Downloads/code/Mcsock-AI-repo/design/` for Design):
  - `pack-design`: `ui-ux-pro-max`, `ui-styling`, `design`, `design-system`, `brand`, `banner-design`, `fal-assets`.
  - `pack-game-re`: `mod-any-game`, `port-a-mod`, `mashup-mods`, `publish-mod`, `game-*`, `asset-pipeline`, `blitz3d-decomp`, `showcase-video`, `share-field-notes`, `reverse-engineering*`, `rea-*`.
  - `pack-replica`: `replica-*` (`recon`, `architect`, `design`, `build`, `backend`, `test`, `diff`, `entrepreneur`, `brand`, `launch`, `deploy`).
  - `pack-web-desktop-tools`: Chrome audits (`a11y`, `cookie`, `lcp`, `inspect`, `memory-leak`, `troubleshooting`, `chrome-devtools-cli`), `agent-desktop*`/`jev-desktop`, `android-cli`, `cli-anything`, `agent-reach`, `context7-cli`, `find-docs`, `nvidia-ontology-*`.
  - `pack-dev-extra`: `tdd`, `to-spec`/`tickets`/`implement*`, `codebase-design`, `domain-modeling`, `grill*`, `pr`, `prototype`, `research`, `ponytail-*`, `subagent-orchestration`, `skill-*`, `wizard`, `markdown-memory`, `regrounding-summary`.
- **CLIs First:** Prefer `~/.local/bin` (`rea.cmd`, `adb.cmd`, `apktool.cmd`, `rizin.cmd`, `objdump.cmd`, `graphify.cmd`, `um.exe`, `specify.exe`, `skillspector.exe`, `agent-reach.exe`, `cli-hub.exe`) before disabled MCPs; `[mcp_servers.rea]` defaults to `enabled = false` in `~/.codex/config.toml` (use `rea.cmd` first; ask user to set `enabled = true` only if MCP mode is strictly needed).

## 4. No Comments in Code
- Emit zero comments or docstrings (`//`, `#`, `--`, `/* ... */`, HTML/XML comments, docstrings/JSDoc) when writing or editing source code; express intent directly through clear identifiers and clean structure.
- Keep a comment-like directive only when runtime/compiler execution strictly requires it (for example a shebang `#!/usr/bin/env ...` or explicit pragma requested by the user).

## 5. Context Hygiene (400k Limit)
- Keep `model_auto_compact_token_limit = 400000` configured in `~/.codex/config.toml`; verify the live setting directly before claiming it.
- Exclude `.venv` and `node_modules` from routine recursive searches; inspect dependency files only for concrete diagnosis using bounded ranges.
- Keep tool output compact via targeted `rg` searches, selected fields, and path references instead of full logs.

## 6. Verification & Checkpoints (PROGRESS.md)
- Check the result against the request. Record what passed, what remains uncertain and the next action. Avoid running unrelated tools while measuring performance.
- Record a concise checkpoint in the task's `PROGRESS.md` (reuse an existing file rather than creating new reports per command) after major steps, before compaction, or at handoff.
- Include completed changes, observed verification results with exact paths/PIDs, open uncertainties separating verified facts from plans, and next actions while keeping credentials and tokens excluded.
