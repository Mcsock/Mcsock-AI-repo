---
title: Task Routing Matrix & Selective Loading
type: reference
description: Minimum per-project loading profiles (Core -> Design vs Backend) and Shelf jump pointers without duplicating weapon catalogs.
tags: [icm, l3, routing, selective-loading]
---

# Task Routing Matrix & Selective Loading

Execution priority: **ICM when applicable -> Global Rules -> Task Router -> Verification**.

## Inputs
- Reference: `../CONTEXT.md`

Do NOT load: both Design and Backend tracks for a single-track project; open only the target shelf `CONTEXT.md` below for individual weapon entrypoints.

## Task Router

Select one row per step from the task goal and stack. Prefer the smallest useful set, usually 1–3 skills. Load only needed references. Check installed CLI capabilities before relying on a new flag. Use a plugin that covers the task, then an available CLI before enabling an optional MCP server.

| Goal | Start here | Verify |
|---|---|---|
| Quick fix | karpathy-guidelines, no-gold-plating, focused search | Reproduce and rerun the smallest check |
| Design | ui-ux-pro-max, one design guide, browser tools | Inspect the affected states and viewport sizes |
| Backend | tdd, Context7 for unfamiliar APIs, graphify for large dependency questions | Run targeted tests and review the diff |
| System & performance | diagnosing-bugs, grounded-progress, platform profiler | Compare repeated runs with a fixed workload |
| Game & RE | game-recon for asset work, format-specific tools | Check a copy and verify the original stays intact |
| Research | research, first-party sources, relevant community evidence | Separate verified facts from hypotheses |
| Desktop automation | agent-desktop-windows or chrome-devtools for browser tasks | Observe current state and confirm the result |

For frame pacing, start with PresentMon. Hold scene, settings and duration fixed. Separate cold and warm runs. Avoid polling, screenshots and shell work during capture. Use a separate WPR trace for unexplained spikes. Report the 1% low formula, frame count, dropped events and measurement overhead. For local AI, compare the same model, prompt, context and backend.

Reference budgets per step range from 500–1,500 tokens for a question to 2,000–4,000 for a small edit and up to 8,000 for complex work. These are targets. Split broad investigations by phase.

## 1. Selective Project Loading Profiles

The following rows are menus. Pick only the tools needed for the active step.

### Core (Always First)
- **Structured Multi-Step Workspace / Knowledge Map / Vault:** `icm-architect` -> validate with `scripts/check-icm.ps1`.
- **Every Coding Task:** `personal-config` Global Rules + `karpathy-guidelines` + needed `fable-5` rules.

### Design Track Profiles (UI / Figma / Motion / 3D / Media)
| Project Profile | Load Now | Skip |
|---|---|---|
| **Web UI / Landing (Tailwind + React)** | `ui-ux-pro-max`, `design-md`, `shadcn-ui`, `tailwindcss`, `impeccable` (or `hallmark`), `chrome-devtools` | All Backend tools (`graphify`, `auto-ontology`, `rea`, `cli-anything`) |
| **Agent-Ready Design System** | `astryx`, `design-md`, `tailwindcss`, `impeccable` | `shadcn-ui`, `hallmark` |
| **Figma URL -> Production UI** | `figma-context-mcp`, `tailwindcss`, `shadcn-ui` (+ `magicui`) | `manim`, `remotion-skills`, `excalidraw` |
| **Motion & Interactive 3D** | Pick 1: `motion` (React UI) or `gsap-skills` (Scroll/Timeline) or `three.js` (3D) | Competing animation libraries |
| **Video, Diagrams & Cutouts** | `remotion-skills` (React video) / `manim` (Math) / `excalidraw` / `rembg` | `spec-kit`, `rea` |

### Backend & Systems Track Profiles (API / DB / Architecture / QA / RE)
| Project Profile | Load Now | Skip |
|---|---|---|
| **Quick Script / Bugfix (1-3 files)** | `karpathy-guidelines`, `no-gold-plating`, `diagnosing-bugs` | `spec-kit`, `icm-architect`, all `design/*` |
| **Backend API / Database Service** | `karpathy-guidelines`, `tdd`, `context7` (+ `auto-ontology` for large SQL DBs) | All `design/*`, `ui-ux-pro-max`, `figma-context-mcp` |
| **Large Codebase Onboarding** | `graphify`, `karpathy-guidelines`, `codebase-design` | All `design/*`, `spec-kit` |
| **New App Architecture (Multi-Phase)** | `grill-me`, `spec-kit`, `karpathy-guidelines`, `tdd` | `replica-skills`, `universal-modder` |
| **QA, Tech Debt & Security Scan** | `code-review`, `diagnosing-bugs`, `ponytail`, `skillspector` | All `design/*` |
| **CLI Harness / Desktop / RE** | `cli-anything` / `agent-desktop` / `rea` + `universal-modder` | All `design/*` |

## 2. Shelf Jump Table (Single Source of Truth)

| Domain / Layer | Shelf Catalog | Playbook |
|---|---|---|
| **Global Rules & Config Parity** | [personal-config/CONTEXT.md](../personal-config/CONTEXT.md) | [agent-install.md](agent-install.md) |
| **Design, UI, Motion, 3D & Media (16)** | [design/CONTEXT.md](../design/CONTEXT.md) | [design-guide.md](design-guide.md) |
| **Skills: ICM, Discipline, Spec & RE (8)** | [skills/CONTEXT.md](../skills/CONTEXT.md) | [backend-guide.md](backend-guide.md) |
| **MCP Servers (4) & CLI Tools (9)** | [mcp-servers/CONTEXT.md](../mcp-servers/CONTEXT.md) / [tools/CONTEXT.md](../tools/CONTEXT.md) | [synergy-pipelines.md](synergy-pipelines.md) |
