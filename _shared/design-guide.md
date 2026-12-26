---
title: Design combos
type: playbook
description: Design track sequences.
---

# Design combos

## Inputs
- Reference: `../design/CONTEXT.md`

Use this whenever part of a task needs design, whatever the output or tool. Pick one tool per layer. Skip backend tools. Read the project's `DESIGN.md` or `design-system/` first if it has one. In Claude Code, [hooks](rule-hooks.md) check this for UI code, Canva, Figma, Google Slides, Docs and Sheets, and document or chart scripts.

| Combo | Sequence | Done when |
|---|---|---|
| D1 Design system | `ui-ux-pro-max` -> `design-md` lint and export -> `impeccable` or `hallmark` | Lint passes WCAG AA |
| D2 Figma to code | `figma-context-mcp` -> `tailwindcss` + `shadcn-ui` or `astryx` (+ `magicui`) -> `chrome-devtools` | Matches Figma; accessibility and LCP clean |
| D3 Motion and 3D | `motion`, `gsap-skills` or `three.js` | Smooth, respects reduced motion |
| D4 Media | `rembg` -> `remotion-skills`, `manim` or `excalidraw` | Output renders at target size |
| D5 Clone and redesign | `replica-skills` recon and design -> `design-md` -> `shadcn-ui` + `impeccable` | Responsive check passes |
| D6 Anything else people will see (slides, Canva, documents, posters, charts) | impeccable [craft floor](../design/impeccable/.agents/skills/impeccable/reference/craft-floor.md) -> make or edit -> image of the result | Readable at its real size, nothing cut off or overlapping |

## Check
View an image of each changed page or state before finishing, or say it was not checked by eye.
