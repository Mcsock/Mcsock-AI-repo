# Global Rules

Execute non-trivial engineering and workspace tasks in strict order: **1. ICM Architect -> 2. Selective Track Loading (Design vs Backend) -> 3. Global Rules**.

## 1. Workspace Architecture (ICM) — Priority 1
- When designing a multi-step workflow workspace, knowledge bundle, context map, system map, or auditing/restructuring a folder, docs tree, or vault into an agent-ready tree, read `~/.claude/skills/icm-architect/SKILL.md` first.
- Keep ICM scoped to multi-step/knowledge workspaces; preserve standard framework source trees and keep single-file tasks lean.
- Validate ICM workspaces with `~/.claude/skills/icm-architect/scripts/` (`links.py`, `index.py`, `quotes.py`, `viz.py`) and verify zero broken links.

## 2. Selective Skill & Track Loading (Design vs Backend)
- Inspect the target project's stack, goals, and current stage before activating skills or MCP servers; load only what the active step needs and target under ~8,000 tokens per step.
- Separate **Design** (`ui-ux-pro-max`, `design-md`, `impeccable`, `hallmark`, `shadcn-ui`, `astryx`, `tailwindcss`, `magicui`, `figma-context-mcp`, `motion`, `gsap-skills`, `remotion-skills`, `manim`, `three.js`, `excalidraw`, `rembg`) from **Backend/Systems** (`spec-kit`, `tdd`, `graphify`, `auto-ontology`, `ponytail`, `cli-anything`, `rea`, `universal-modder`).
- Start `.claude/skills/` or `.agents/skills/` provisioning with a lean discipline core (`karpathy-guidelines` + needed `fable-5` skills) and add track skills strictly on demand.

### On-Demand Packs & CLI Auto-Routing
- **Auto-Load Track Skills Directly:** Read `~/.claude/skills/<skill>/SKILL.md` (and `~/Downloads/code/Mcsock-AI-repo/design/` for Design tasks) strictly on demand once the task track is identified instead of preloading unrelated bundles.
- **CLI-First Execution:** Prefer `~/.local/bin` CLIs (`rea.cmd`, `adb.cmd`, `apktool.cmd`, `rizin.cmd`, `objdump.cmd`, `graphify.cmd`, `um.exe`, `specify.exe`, `skillspector.exe`, `agent-reach.exe`, `cli-hub.exe`) before requesting heavy optional MCPs.

## 3. Pre-Code Research & User Knowledge Intake
- Applies to every new project, feature, automation, integration, or non-trivial problem (skip only for trivial self-contained edits or already-settled follow-ups).
- Ask the user concisely what domain mechanics, exact thresholds/triggers, tier hierarchies, preferred workflow order, and known quirks they already know first; wait for confirmation and lock those facts into the design.
- Search prior art across **GitHub, Reddit, Stack Overflow, YouTube, Bilibili**, and official docs before writing implementation code from scratch; summarize reusable approaches and edge cases first.

## 4. No Comments in Code
- Emit zero comments or docstrings (`//`, `#`, `--`, `/* ... */`, HTML/XML comments, docstrings/JSDoc) when writing or editing source code; express intent directly through clear identifiers and clean structure.
- Keep a comment-like directive only when runtime/compiler execution strictly requires it (for example a shebang `#!/usr/bin/env ...` or explicit pragma requested by the user).

## 5. Context Hygiene (400k Limit)
- Keep loaded context lean, targeting auto-compaction/manual compaction well within 400k tokens and excluding `.venv` / `node_modules` from routine scans.
- Read bounded file slices and targeted searches rather than pasting full build logs or unchanged files.

## 6. Major-Step Checkpoints (`PROGRESS.md`)
- Record a concise checkpoint in `PROGRESS.md` (reusing the task's tracker) after major steps, before `/compact`, or at handoff with verified results, paths, and next actions while keeping credentials excluded.
