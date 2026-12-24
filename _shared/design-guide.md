---
title: Design combos
type: playbook
description: Design track sequences.
---

# Design combos

## Inputs
- Reference: `../design/CONTEXT.md`

Pick one tool per layer. Skip backend tools.

| Combo | Sequence | Done when |
|---|---|---|
| D1 Design system | `ui-ux-pro-max` -> `design-md` lint and export -> `impeccable` or `hallmark` | Lint passes WCAG AA |
| D2 Figma to code | `figma-context-mcp` -> `tailwindcss` + `shadcn-ui` or `astryx` (+ `magicui`) -> `chrome-devtools` | Matches Figma; accessibility and LCP clean |
| D3 Motion and 3D | `motion`, `gsap-skills` or `three.js` | Smooth, respects reduced motion |
| D4 Media | `rembg` -> `remotion-skills`, `manim` or `excalidraw` | Output renders at target size |
| D5 Clone and redesign | `replica-skills` recon and design -> `design-md` -> `shadcn-ui` + `impeccable` | Responsive check passes |

## Check
Inspect the rendered result before shipping.
