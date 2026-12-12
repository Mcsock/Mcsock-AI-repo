---
title: Synergy Pipelines & Execution Order
type: reference
description: High-level flow ordering ICM Architect -> Global Rules -> Design Track vs Backend Track combos.
tags: [icm, l3, pipelines, combos]
---

# Synergy Pipelines & Execution Order (ICM -> Rules -> Design | Backend)

## Inputs
- Reference: `../CONTEXT.md`

```mermaid
flowchart TD
    Req["1. User Request"] --> ICM["Step 1: ICM Architect<br/>skills/icm-architect + CONTEXT.md (< 8k tok/step)"]
    ICM --> Rules["Step 2: Global Rules & Discipline<br/>personal-config + karpathy + fable-5"]

    Rules --> Router["Select one task profile from routing-matrix.md"]
    Router --> DesignTrack["Step 3A: DESIGN Track<br/>_shared/design-guide.md + design/CONTEXT.md"]
    Router --> BackendTrack["Step 3B: BACKEND & SYSTEMS Track<br/>_shared/backend-guide.md + skills/tools/mcp"]

    DesignTrack --> D["D1 Anti-Slop | D2 Figma-to-Code | D3 Motion/3D | D4 Video/Media | D5 Redesign"]
    D --> Verify["Verify and record results"]
    B --> Verify
    BackendTrack --> B["B1 Specs/TDD | B2 Code/DB/Docs | B3 QA/Debt/Sec | B4 Web/Desktop | B5 CLI | B6 RE"]
```

## Dispatch Table

| Step | Layer | Reference | When Used |
|---|---|---|---|
| **1** | **ICM Architect** | [icm-architect/SKILL.md](../skills/icm-architect/SKILL.md) | First: structure repeatable workspaces, knowledge maps, or multi-stage trees. |
| **2** | **Global Rules** | [personal-config/CONTEXT.md](../personal-config/CONTEXT.md) | Resolve open questions, research relevant sources, preserve No-Comments and 400k hygiene. |
| **3A** | **Design Combos (`D1`-`D5`)** | [design-guide.md](design-guide.md) | Frontend, UI/UX, `DESIGN.md`, Figma, Motion, GSAP, Three.js, Remotion, Manim, Excalidraw, Rembg. |
| **3B** | **Backend Combos (`B1`-`B6`)** | [backend-guide.md](backend-guide.md) | Planning, Graphify AST, DB Ontology, Context7, QA/Debt, Automation, CLI Harness, RE. |

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root.
