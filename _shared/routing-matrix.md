---
title: Task routing matrix
type: reference
description: Which tools to load per task.
---

# Task routing

ICM when applicable -> Global Rules -> Task Router -> Verification

## Inputs
- Reference: `../CONTEXT.md`

## Task Router

- Use one row for each step. Select it from the goal and the stack.
- Use the minimum number of skills, usually 1 to 3. Load only the references that the step needs.
- Before you use a CLI or a flag, make sure that it is available.
- Use a plugin first. If there is no plugin, use a CLI. Use an optional MCP server last.

| Goal | Use first | Verify |
|---|---|---|
| Quick fix | karpathy-guidelines, no-gold-plating, LSP or a type checker, focused search | Reproduce and rerun the smallest check |
| Design | ui-ux-pro-max, one design guide, browser tools | Inspect the affected states and viewport sizes |
| Backend | tdd, Context7 for unfamiliar APIs, graphify in large projects | Run targeted tests and review the diff |
| Code performance | diagnosing-bugs, `fast-anything` or the profiler for the project stack | Reproduce the slowdown and test the affected code path |
| Game & RE | game-recon for asset work, format-specific tools | Check a copy and verify the original stays intact |
| Research | research, first-party sources, relevant community evidence | Separate verified facts from hypotheses |
| Desktop automation | agent-desktop-windows or chrome-devtools for browser tasks | Observe current state and confirm the result |

Reference budgets for each step: 500–1,500 for a question, 2,000–4,000 for a small edit, 8,000 maximum for complex work. The mandatory skills do not count: `karpathy-guidelines`, `ponytail`, `icm-architect`, `asd-ste100` and the `speckit-*` skill of the phase. If a workspace with ICM always needs more for a step, write the reason in the nearest `CONTEXT.md` under `## Broken on purpose`. Divide a broad investigation into phases.

## Extra picks by project

- Add only the items that the current step needs.
- For a design task, do not load backend tools. For a backend task, do not load design tools.
- For a quick fix, do not load `spec-kit` or `icm-architect`.
- Do not change the standard folder layout of a framework.

| Project | Add |
|---|---|
| Web UI | `design-md`, `shadcn-ui`, `tailwindcss`, `impeccable` or `hallmark` |
| Design system | `astryx`, `design-md` |
| Figma to UI | `figma-context-mcp`, `tailwindcss`, `shadcn-ui` |
| Motion or 3D | one of `motion`, `gsap-skills`, `three.js` |
| Video and images | `remotion-skills`, `manim`, `excalidraw`, `rembg` |
| API or database | `tdd`, `context7`, `auto-ontology` for large SQL |
| Unfamiliar codebase | `graphify` (large projects), `codebase-design` |
| New app | `grill-me`, `tdd`. Add `spec-kit` only if the user asks for it |
| Quality and security | `code-review`, `ponytail`, `skillspector` |
| Same change in many places | `ast-grep` |
| CLI, desktop, binaries | `cli-anything`, `agent-desktop`, `rea`, `universal-modder` |
