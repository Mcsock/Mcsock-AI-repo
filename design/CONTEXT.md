---
title: design shelf
type: shelf
description: 13 vendored design repos plus 3 cross-references.
---

# design shelf

## Inputs
- Reference: `../CONTEXT.md`
- Reference: `../_shared/design-guide.md`

Open one entry. Do not search all of a vendored repo. The folder names must match `scripts/sync-upstream.ps1`.

The hooks read the names and the entries from this table. Each vendored repo of this folder must have a row.

| Name | Entry | Load when |
|---|---|---|
| `impeccable` | [open](impeccable/.agents/skills/impeccable/SKILL.md) | Deep UI critique and polish |
| `hallmark` | [open](hallmark/skills/hallmark/SKILL.md) | Light anti-slop check |
| `ui-ux-pro-max` | [open](../skills/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) | Palette, typography, layout |
| `design-md` | [open](../tools/design-md/README.md) | `DESIGN.md` tokens, WCAG, Tailwind export |
| `astryx` | [open](astryx/plugins/astryx/skills/astryx/SKILL.md) | Complete design system |
| `shadcn-ui` | [open](shadcn-ui/skills/shadcn/SKILL.md) | React components |
| `tailwindcss` | [open](tailwindcss/README.md) | Utility CSS |
| `magicui` | [open](magicui/skills/magic-ui/SKILL.md) | Animated landing accents |
| `figma-context-mcp` | [open](../mcp-servers/figma-context-mcp/README.md) | Read a Figma layout |
| `motion` | [open](motion/AGENTS.md) | React micro-interactions |
| `gsap-skills` | [open](gsap-skills/skills/gsap-core/SKILL.md) | Timelines and ScrollTrigger |
| `remotion-skills` | [open](remotion-skills/skills/remotion-best-practices/SKILL.md) | Video in React |
| `manim` | [open](manim/README.md) | Math animation in Python |
| `three.js` | [open](three.js/docs/llms.txt) | 3D WebGL/WebGPU |
| `excalidraw` | [open](excalidraw/AGENTS.md) | Diagrams |
| `rembg` | [open](rembg/README.md) | Background removal |

## Broken on purpose
The route to this entry is longer than 8,000 tokens, because the upstream file is long:

- `rembg`: the README contains the full manual. Read the section about the command line or the library.

## Check
`scripts/check-icm.ps1` exits 0.
