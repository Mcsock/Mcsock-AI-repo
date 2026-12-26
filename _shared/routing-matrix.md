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

Select one row per step from the task goal and stack. Prefer the smallest useful set, usually 1–3 skills. Load only needed references. Check installed CLI capabilities before relying on a new flag. Use a plugin that covers the task, then an available CLI before enabling an optional MCP server.

| Goal | Start here | Verify |
|---|---|---|
| Quick fix | karpathy-guidelines, no-gold-plating, focused search | Reproduce and rerun the smallest check |
| Design | ui-ux-pro-max, one design guide, browser tools | Inspect the affected states and viewport sizes |
| Backend | tdd, Context7 for unfamiliar APIs, graphify in large projects | Run targeted tests and review the diff |
| Code performance | diagnosing-bugs, profiler for the project stack | Reproduce the slowdown and test the affected code path |
| Game & RE | game-recon for asset work, format-specific tools | Check a copy and verify the original stays intact |
| Research | research, first-party sources, relevant community evidence | Separate verified facts from hypotheses |
| Desktop automation | agent-desktop-windows or chrome-devtools for browser tasks | Observe current state and confirm the result |

Reference budgets per step range from 500–1,500 tokens for a question to 2,000–4,000 for a small edit and up to 8,000 for complex work. These are targets. Split broad investigations by phase.

## Extra picks by project

Add only what the active step needs. A single-track task loads only its Design or Backend side. Quick fixes skip `spec-kit` and `icm-architect`. Keep standard framework layouts.

| Project | Add |
|---|---|
| Web UI | `design-md`, `shadcn-ui`, `tailwindcss`, `impeccable` or `hallmark` |
| Design system | `astryx`, `design-md` |
| Figma to UI | `figma-context-mcp`, `tailwindcss`, `shadcn-ui` |
| Motion or 3D | one of `motion`, `gsap-skills`, `three.js` |
| Video and images | `remotion-skills`, `manim`, `excalidraw`, `rembg` |
| API or database | `tdd`, `context7`, `auto-ontology` for large SQL |
| Unfamiliar codebase | `graphify` (large projects), `codebase-design` |
| New app | `grill-me`, `spec-kit`, `tdd` |
| Quality and security | `code-review`, `ponytail`, `skillspector` |
| CLI, desktop, binaries | `cli-anything`, `agent-desktop`, `rea`, `universal-modder` |
