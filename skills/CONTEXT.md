---
title: skills Shelf
type: shelf
description: 8 vendored agent skill packs ordered by execution priority (ICM Core -> Coding/Agent Rules -> Backend/Clone Specs).
tags: [icm, shelf, skills, core, backend]
---

# skills - Vendored Agent Skills Shelf (8 Packs)

## Inputs
- Reference: `../CONTEXT.md`
- Reference: `../_shared/routing-matrix.md`

Do NOT load: all 8 packs together; skip `design/*` during pure Backend tasks and skip `spec-kit`/`universal-modder` during UI-only edits.

## Catalog (ICM -> Rules -> Domain)

| Priority / Pack | Entrypoint | Track | When to Load |
|---|---|---|---|
| **1. `icm-architect`** | [icm-architect](icm-architect/SKILL.md) | **ICM Core** | Build or restructure a multi-step workspace, knowledge bundle, context map, or vault. |
| **2. `karpathy-skills`** | [karpathy-guidelines](karpathy-skills/skills/karpathy-guidelines/SKILL.md) | **Code Rules** | Baseline coding discipline (surgical edits, minimal diff, verify behavior). |
| **2. `fable-5-skills`** | [fable-5](fable-5-skills/SKILL.md) | **Agent Rules** | Session discipline (`act-when-ready`, `no-gold-plating`, `grounded-progress`, `scope-guard`). |
| **3A. `ui-ux-pro-max`** | [ui-ux-pro-max](ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) | **Design** | Color palettes WCAG, typography & UI systems (indexed in [design/CONTEXT.md](../design/CONTEXT.md)). |
| **3A/3B. `replica-skills`** | [replica-skills](replica-skills/README.md) | **Split Clone** | Clone an app end-to-end (`replica-design` -> Design track; `replica-architect`/`backend` -> Backend track). |
| **3B. `spec-kit`** | [spec-kit](spec-kit/README.md) | **Backend / App** | Multi-phase specification-driven builds (`specify -> plan -> tasks -> implement`). |
| **3B. `mattpocock-skills`** | [mattpocock-skills](mattpocock-skills/README.md) | **Backend / TS** | `grill-me`, `tdd`, `code-review`, `codebase-design`, `diagnosing-bugs`, `to-spec`. |
| **3B. `universal-modder`** | [universal-modder](universal-modder/README.md) | **RE / Mod** | Reverse engineering, game/app modding, binary & asset modification playbooks. |

## Naming & Sync Rule
Keep subfolder names identical to [sync-upstream.ps1](../scripts/sync-upstream.ps1). Never write inside upstream folders.

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root.
