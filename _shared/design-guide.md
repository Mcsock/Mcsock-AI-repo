---
title: Design & UI Combos Playbook
type: playbook
description: Dedicated Design track combos (D1-D5) for UI/UX, anti-slop polish, Figma-to-Code, motion, 3D, video, and media — isolated from backend tools.
tags: [icm, l3, design, ui, motion, 3d, figma]
---

# Design & UI Combos Playbook (Separated from Backend)

## Inputs
- Reference: `../CONTEXT.md`
- Reference: `../design/CONTEXT.md`
- Reference: `../mcp-servers/CONTEXT.md`

Do NOT load: Backend tools (`graphify`, `auto-ontology`, `rea`, `cli-anything`, `spec-kit`) or two overlapping tools for the same layer (`shadcn-ui` + `astryx`, or `motion` + `gsap-skills`) unless merging components explicitly.

## Single-Pick Selection Rules

1. **Taste & Tokens:** `ui-ux-pro-max` (direction, palette, typography) -> `design-md` (`DESIGN.md`, WCAG AA lint, CSS/Tailwind export) -> pick **1** polish tool: `impeccable` (deep critique/audit/polish) **or** `hallmark` (fast anti-slop guard).
2. **Component Base:** Pick **1**: `shadcn-ui` (flexible React/Next.js default) **or** `astryx` (complete agent-ready Meta system), always paired with `tailwindcss` (+ `magicui` strictly for hero/accent animations).
3. **Motion, Video & 3D:** Pick **1** engine per job: `motion` (React micro-interactions) | `gsap-skills` (ScrollTrigger/timelines) | `three.js` (3D WebGL/WebGPU) | `remotion-skills` (React video) | `manim` (Python math video).

## Combos (`D1`-`D5`)

| Combo | Sequence | Done Criteria |
|---|---|---|
| **D1. Design System & Anti-Slop** | `ui-ux-pro-max` -> `design-md` (`lint` + `export --format css-tailwind`) -> `impeccable` or `hallmark` | `DESIGN.md` lint passes WCAG AA and UI polish clears anti-slop review. |
| **D2. Figma-to-Code & Web UI** | `figma-context-mcp` -> `tailwindcss` + (`shadcn-ui` \| `astryx`) + `magicui` -> `chrome-devtools` | Layout/tokens match Figma nodes; Chrome DevTools DOM, A11y & LCP verify clean. |
| **D3. Web Motion & 3D** | `motion` (app UI) \| `gsap-skills` (scroll story) \| `three.js` (`docs/llms.txt`) | Smooth 60fps transitions/scene respecting reduced-motion constraints. |
| **D4. Video, Diagrams & Cutouts** | `rembg` (cutout assets) -> `remotion-skills` \| `manim` \| `excalidraw` | Rendered video MP4/WebM or valid diagram matches target resolution cleanly. |
| **D5. Clone & Redesign UI** | `replica-skills` (`recon` -> `design`) -> `design-md` -> `shadcn-ui` + `impeccable` | Rebuilt UI passes Playwright/Chrome visual & responsive verification. |

## Check
Verify rendered UI in `chrome-devtools` (layout, contrast, console, LCP) or preview exported assets before shipping.
