---
trigger: always_on
description: "Priority 1: ICM workspace architecture (icm-architect) first, followed by global rules and separate Design vs Backend selective skill loading."
---

# Workspace Architecture (ICM) — Priority 1

Execute non-trivial work in strict order: **1. ICM Architect (`icm-architect`) -> 2. Global Rules -> 3. Separate Design vs Backend Track Combos**.

## 1. ICM Architecture & Scoping
- When designing a multi-step workflow workspace, knowledge bundle, context map, system map, or restructuring an existing repo/vault into an agent-ready tree, read `~/.gemini/config/skills/icm-architect/SKILL.md` first.
- Keep ICM scoped to structured multi-step/knowledge workspaces; preserve standard application framework layouts under `spec-kit`, `karpathy-guidelines`, and `graphify`, and keep single-file tasks lean.
- Validate scaffolded or restructured ICM trees with `~/.gemini/config/skills/icm-architect/scripts/` (`links.py`, `index.py`, `quotes.py`, `viz.py`).

## 2. Selective Track Loading (Design vs Backend, <= 8k Tokens/Step)
- Inspect the project's stack, goals, and stage before activating skills or MCP servers; load only the exact `SKILL.md` or L2/L3 `CONTEXT.md` required for the current step (target under ~8,000 tokens per step).
- Separate tracks cleanly: load Design packs/MCPs (`impeccable`, `hallmark`, `ui-ux-pro-max`, `design-md`, `shadcn-ui`, `astryx`, `tailwindcss`, `magicui`, `figma-context-mcp`, `motion`, `gsap-skills`, `remotion-skills`, `manim`, `three.js`, `excalidraw`, `rembg`) only for UI/motion/3D/media work, and Backend/Systems packs (`spec-kit`, `graphify`, `auto-ontology`, `ponytail`, `cli-anything`, `rea`, `universal-modder`) only for API/DB/architecture/QA/RE work.
- Start workspace skill provisioning with a lean core (`karpathy-guidelines` + needed `fable-5` skills) and add track skills strictly on demand rather than bulk-copying global directories.

## 3. Auto-Routing On-Demand Packs & CLIs
- **Auto-Load Disabled Skills:** Read `SKILL.md` directly via `read_file` from `~/.gemini/config/plugins/<pack>/skills/<skill>/SKILL.md`:
  - `pack-design`: `ui-ux-pro-max`, `ui-styling`, `design*`, `brand`, `banner-design`, `slides`, `fal-assets` (+ `~/Downloads/code/Mcsock-AI-repo/design/`).
  - `pack-game-re`: `mod-any-game`, `port-a-mod`, `mashup-mods`, `publish-mod`, `game-*`, `asset-pipeline`, `blitz3d-decomp`, `showcase-video`, `share-field-notes`, `reverse-engineering*`, `rea-*`.
  - `pack-replica`: `replica-*` (`recon`, `architect`, `design`, `build`, `backend`, `test`, `diff`, `entrepreneur`, `brand`, `launch`, `deploy`).
  - `pack-web-desktop-tools`: Chrome audits (`a11y`, `cookie`, `lcp`, `inspect`, `memory-leak`, `troubleshooting`), `agent-desktop*`/`jev-desktop`, `android-cli`, `cli-anything`, `agent-reach`, `context7-cli`, `find-docs`, `nvidia-ontology-*`.
  - `pack-dev-extra`: `tdd`, `to-spec`/`tickets`/`implement*`, `codebase-design`, `domain-modeling`, `grill*`, `pr`, `prototype`, `research`, `ponytail-*`, `subagent-orchestration`, `skill-*`, `wizard`, `markdown-memory`, `regrounding-summary`.
- **CLIs First & MCPs:** Prefer `~/.local/bin` (`rea.cmd`, `adb.cmd`, `apktool.cmd`, `rizin.cmd`, `objdump.cmd`, `graphify.cmd`, `um.exe`, `specify.exe`, `skillspector.exe`, `agent-reach.exe`, `cli-hub.exe`) & `agent-desktop`/`ctx7`/`wrangler`/`firebase`/`gcloud`/`android`; if a disabled plugin MCP (`pack-game-re`, `cloudflare`, `firebase`, `flutter`, `google-cloud-developer`, `structural-biology`) is required, emit `` `[<Name>](customization://<dir>)` ``.
