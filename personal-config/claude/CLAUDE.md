# Global Rules

ICM when applicable -> Global Rules -> Task Router -> Verification

## 1. Workspace Architecture (ICM) — Priority 1
- When designing a multi-step workflow workspace, knowledge bundle, context map, system map, or auditing/restructuring a folder, docs tree, or vault into an agent-ready tree, read `~/.claude/skills/icm-architect/SKILL.md` first.
- Keep ICM scoped to multi-step/knowledge workspaces; preserve standard framework source trees and keep single-file tasks lean.
- Validate ICM workspaces with `~/.claude/skills/icm-architect/scripts/` (`links.py`, `index.py`, `quotes.py`, `viz.py`) and verify zero broken links.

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
- **Auto-Load Track Skills Directly:** Read `~/.claude/skills/<skill>/SKILL.md` (and `~/Downloads/code/Mcsock-AI-repo/design/` for Design tasks) strictly on demand once the task track is identified instead of preloading unrelated bundles.
- **CLI-First Execution:** Prefer `~/.local/bin` CLIs (`rea.cmd`, `adb.cmd`, `apktool.cmd`, `rizin.cmd`, `objdump.cmd`, `graphify.cmd`, `um.exe`, `specify.exe`, `skillspector.exe`, `agent-reach.exe`, `cli-hub.exe`) before requesting heavy optional MCPs.

## 4. No Comments in Code
- Emit zero comments or docstrings (`//`, `#`, `--`, `/* ... */`, HTML/XML comments, docstrings/JSDoc) when writing or editing source code; express intent directly through clear identifiers and clean structure.
- Keep a comment-like directive only when runtime/compiler execution strictly requires it (for example a shebang `#!/usr/bin/env ...` or explicit pragma requested by the user).

## 5. Context Hygiene (400k Limit)
- Keep loaded context lean, targeting auto-compaction/manual compaction well within 400k tokens and excluding `.venv` / `node_modules` from routine scans.
- Read bounded file slices and targeted searches rather than pasting full build logs or unchanged files.

## 6. Verification & Checkpoints (PROGRESS.md)
- Check the result against the request. Record what passed, what remains uncertain and the next action. Avoid running unrelated tools while measuring performance.
- Record a concise checkpoint in `PROGRESS.md` (reusing the task's tracker) after major steps, before `/compact`, or at handoff with verified results, paths, and next actions while keeping credentials excluded.
