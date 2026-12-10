# Global Rules

Execute non-trivial engineering and workspace tasks in strict order: **1. ICM Architect -> 2. Selective Track Loading (Design vs Backend) -> 3. Global Rules**.

## 1. Workspace Architecture (ICM) — Priority 1
- When designing a multi-step workflow workspace, knowledge bundle, context map, system map, or auditing/restructuring a folder, docs tree, or vault into an agent-ready tree, read `~/.codex/skills/icm-architect/SKILL.md` first.
- Keep ICM scoped to multi-step/knowledge workspaces; preserve standard framework source trees and keep single-file tasks lean.
- Validate ICM workspaces with `~/.codex/skills/icm-architect/scripts/` (`links.py`, `index.py`, `quotes.py`, `viz.py`) and verify zero broken links.

## 2. Selective Skill & Track Loading (Design vs Backend)
- Inspect the target project's stack, goals, and current stage before activating skills or MCP servers; load only what the active step needs and target under ~8,000 tokens per step.
- Separate **Design** (`ui-ux-pro-max`, `design-md`, `impeccable`, `hallmark`, `shadcn-ui`, `astryx`, `tailwindcss`, `magicui`, `figma-context-mcp`, `motion`, `gsap-skills`, `remotion-skills`, `manim`, `three.js`, `excalidraw`, `rembg`) from **Backend/Systems** (`spec-kit`, `tdd`, `graphify`, `auto-ontology`, `ponytail`, `cli-anything`, `rea`, `universal-modder`).
- Start `.agents/skills/` or `.claude/skills/` provisioning with a lean discipline core (`karpathy-guidelines` + needed `fable-5` skills) and add track skills strictly on demand.

### On-Demand Packs & CLI Auto-Routing
- **Auto-Load Vault Skills:** Read non-core `SKILL.md` directly from `~/.codex/skills-vault/<pack>/<skill>/SKILL.md` (+ `~/Downloads/code/Mcsock-AI-repo/design/` for Design):
  - `pack-design`: `ui-ux-pro-max`, `ui-styling`, `design`, `design-system`, `brand`, `banner-design`, `fal-assets`.
  - `pack-game-re`: `mod-any-game`, `port-a-mod`, `mashup-mods`, `publish-mod`, `game-*`, `asset-pipeline`, `blitz3d-decomp`, `showcase-video`, `share-field-notes`, `reverse-engineering*`, `rea-*`.
  - `pack-replica`: `replica-*` (`recon`, `architect`, `design`, `build`, `backend`, `test`, `diff`, `entrepreneur`, `brand`, `launch`, `deploy`).
  - `pack-web-desktop-tools`: Chrome audits (`a11y`, `cookie`, `lcp`, `inspect`, `memory-leak`, `troubleshooting`, `chrome-devtools-cli`), `agent-desktop*`/`jev-desktop`, `android-cli`, `cli-anything`, `agent-reach`, `context7-cli`, `find-docs`, `nvidia-ontology-*`.
  - `pack-dev-extra`: `tdd`, `to-spec`/`tickets`/`implement*`, `codebase-design`, `domain-modeling`, `grill*`, `pr`, `prototype`, `research`, `ponytail-*`, `subagent-orchestration`, `skill-*`, `wizard`, `markdown-memory`, `regrounding-summary`.
- **CLIs First:** Prefer `~/.local/bin` (`rea.cmd`, `adb.cmd`, `apktool.cmd`, `rizin.cmd`, `objdump.cmd`, `graphify.cmd`, `um.exe`, `specify.exe`, `skillspector.exe`, `agent-reach.exe`, `cli-hub.exe`) before disabled MCPs; `[mcp_servers.rea]` defaults to `enabled = false` in `~/.codex/config.toml` (use `rea.cmd` first; ask user to set `enabled = true` only if MCP mode is strictly needed).

## 3. Pre-Code Research & User Knowledge Intake
- Applies to every new project, feature, automation, integration, or non-trivial problem (skip only for trivial self-contained edits or already-settled follow-ups).
- Ask the user concisely what domain mechanics, exact thresholds/triggers, tier hierarchies, preferred workflow order, and known quirks they already know first; wait for confirmation and lock those facts into the design.
- Search prior art across **GitHub, Reddit, Stack Overflow, YouTube, Bilibili**, and official docs before writing implementation code from scratch; summarize reusable approaches and edge cases first.

## 4. No Comments in Code
- Emit zero comments or docstrings (`//`, `#`, `--`, `/* ... */`, HTML/XML comments, docstrings/JSDoc) when writing or editing source code; express intent directly through clear identifiers and clean structure.
- Keep a comment-like directive only when runtime/compiler execution strictly requires it (for example a shebang `#!/usr/bin/env ...` or explicit pragma requested by the user).

## 5. Context Hygiene (400k Limit)
- Keep `model_auto_compact_token_limit = 400000` configured in `~/.codex/config.toml`; verify the live setting directly before claiming it.
- Exclude `.venv` and `node_modules` from routine recursive searches; inspect dependency files only for concrete diagnosis using bounded ranges.
- Keep tool output compact via targeted `rg` searches, selected fields, and path references instead of full logs.

## 6. Major-Step Checkpoints (`PROGRESS.md`)
- Record a concise checkpoint in the task's `PROGRESS.md` (reuse an existing file rather than creating new reports per command) after major steps, before compaction, or at handoff.
- Include completed changes, observed verification results with exact paths/PIDs, open uncertainties separating verified facts from plans, and next actions while keeping credentials and tokens excluded.
