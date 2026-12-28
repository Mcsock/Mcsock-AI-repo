---
title: Design combos
type: playbook
description: Design track sequences.
---

# Design combos

## Inputs
- Reference: `../design/CONTEXT.md`

- Use this guide for each step that changes how a result looks. The type of output and the tool are not important.
- If the project has a `DESIGN.md` or a `design-system/`, read it first.
- Select one combo. For one text, color or spacing, use D7 and not D1. Use one tool for each layer.
- Do not load backend tools.
- No hook does this check. You must do it.

| Combo | Sequence | Done when |
|---|---|---|
| D1 Design system | `ui-ux-pro-max` -> `design-md` lint and export -> `impeccable` or `hallmark` | Lint passes WCAG AA |
| D2 Figma to code | `figma-context-mcp` -> `tailwindcss` + `shadcn-ui` or `astryx` (+ `magicui`) -> `chrome-devtools` | The result matches Figma. The accessibility and LCP checks pass |
| D3 Motion and 3D | `motion`, `gsap-skills` or `three.js` | The motion is smooth. It obeys the reduced-motion setting |
| D4 Media | `rembg` -> `remotion-skills`, `manim` or `excalidraw` | Output renders at target size |
| D5 Clone and redesign | `replica-skills` recon and design -> `design-md` -> `shadcn-ui` + `impeccable` | Responsive check passes |
| D6 Anything else people will see (slides, Canva, documents, posters, charts) | impeccable [craft floor](../design/impeccable/.agents/skills/impeccable/reference/craft-floor.md) -> make or edit -> image of the result | Readable at its real size, nothing cut off or overlapping |
| D7 Small change to a page that exists | Read the styles and one similar component -> make the smallest edit -> `chrome-devtools` | Correct at a narrow and a wide viewport. Nothing else changed |
| D8 Work on one image | Copy the original -> `rembg` or the image tool that the user named -> image of the result | Correct size and format, clean edges. The original did not change |

## Check
Look at an image of each changed page or state before you finish. If you cannot, tell the user that you did not look at the result.
