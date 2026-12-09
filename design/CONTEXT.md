---
title: design Shelf
type: shelf
description: 13 vendored Design/UI/Motion/3D/Video/Media repos plus 3 cross-references (ui-ux-pro-max, design-md, figma-context-mcp).
tags: [icm, shelf, design, ui, motion, 3d]
---

# design - Design, UI, Motion, 3D & Media Shelf (16 Weapons)

## Inputs
- Reference: `../CONTEXT.md`
- Reference: `../_shared/design-guide.md`

Do NOT load: Backend tools (`graphify`, `auto-ontology`, `rea`, `cli-anything`), duplicate competing UI kits together, or pruned binary/media directories (`apps/docsite`, `examples/models`, `.yarn/cache`, `site`, `demos`) — navigate directly to `skills/`, `packages/`, `src/`, `docs/`, `AGENTS.md`, or `llms.txt`.

## Catalog

| Group | Weapon | Entrypoint | When to Load |
|---|---|---|---|
| **Taste / Anti-Slop** | `impeccable` | [impeccable](impeccable/.agents/skills/impeccable/SKILL.md) | Advanced design vocabulary, critique/audit/polish & anti-slop ([README](impeccable/README.md)). |
| **Taste / Anti-Slop** | `hallmark` | [hallmark](hallmark/skills/hallmark/SKILL.md) | Lightweight anti-AI-slop check for web UIs ([README](hallmark/README.md)). |
| **Taste / Tokens** | `ui-ux-pro-max` | [ui-ux-pro-max](../skills/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) | Initial palettes WCAG, typography & layout systems (stored in `skills/`). |
| **Tokens CLI** | `design-md` | [design-md](../tools/design-md/README.md) | Lock `DESIGN.md` YAML tokens, check WCAG contrast & export Tailwind CSS (stored in `tools/`). |
| **Design System** | `astryx` | [astryx](astryx/plugins/astryx/skills/astryx/SKILL.md) | Meta's agent-ready open-source design system ([AGENTS.md](astryx/AGENTS.md)). |
| **UI Components** | `shadcn-ui` | [shadcn-ui](shadcn-ui/skills/shadcn/SKILL.md) | Default composable React/Next.js components & theme patterns. |
| **CSS Engine** | `tailwindcss` | [tailwindcss](tailwindcss/README.md) | Tailwind CSS v4 utility engine & `@theme` tokens. |
| **Animated UI** | `magicui` | [magicui](magicui/skills/magic-ui/SKILL.md) | Animated landing/marketing UI accents paired with Tailwind/shadcn. |
| **Figma MCP** | `figma-context-mcp` | [figma-context-mcp](../mcp-servers/figma-context-mcp/README.md) | Fetch live Figma layout, tokens & nodes via MCP (stored in `mcp-servers/`). |
| **UI Motion** | `motion` | [motion AGENTS](motion/AGENTS.md) | React/JS micro-interactions & gestures ([improve skill](motion/.agents/skills/improve/SKILL.md)). |
| **Scroll Motion** | `gsap-skills` | [gsap-core](gsap-skills/skills/gsap-core/SKILL.md) | Complex GSAP timelines, ScrollTrigger & SVG animations. |
| **Video (React)** | `remotion-skills` | [remotion](remotion-skills/skills/remotion-best-practices/SKILL.md) | Programmatic MP4/WebM videos, captions & motion compositions in React. |
| **Video (Python)** | `manim` | [manim](manim/README.md) | Math, graph & algorithm explanation animations in Python. |
| **3D WebGL/GPU** | `three.js` | [three.js llms.txt](three.js/docs/llms.txt) | Interactive 3D WebGL/WebGPU scenes ([AGENTS.md](three.js/AGENTS.md)). |
| **Diagrams** | `excalidraw` | [excalidraw](excalidraw/AGENTS.md) | Hand-drawn architecture diagrams & whiteboard embeds. |
| **Media Asset** | `rembg` | [rembg](rembg/README.md) | Automated background removal CLI/Python for UI & video assets. |

## Naming & Sync Rule
Keep subfolder names in `design/` aligned with [sync-upstream.ps1](../scripts/sync-upstream.ps1). Never write inside upstream folders.

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root.
