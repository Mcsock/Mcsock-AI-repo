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
