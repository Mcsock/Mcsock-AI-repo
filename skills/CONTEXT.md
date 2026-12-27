---
title: skills shelf
type: shelf
description: 9 vendored skill packs.
---

# skills shelf

## Inputs
- Reference: `../CONTEXT.md`

Open one pack at a time. The folder names must match `scripts/sync-upstream.ps1`.

The hooks read the names and the entries from this table. Each vendored repo of this folder must have a row.

| Name | Entry | Load when |
|---|---|---|
| `icm-architect` | [open](icm-architect/SKILL.md) | Build or restructure a workspace |
| `asd-ste100` | [open](asd-ste100/SKILL.md) | You write or change a document |
| `karpathy-skills` | [open](karpathy-skills/skills/karpathy-guidelines/SKILL.md) | Any code change |
| `fable-5-skills` | [open](fable-5-skills/SKILL.md) | Session discipline |
| `ui-ux-pro-max` | [open](ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) | Palette, typography, UI systems |
| `replica-skills` | [open](replica-skills/README.md) | Clone an app end to end |
| `spec-kit` | [open](spec-kit/README.md) | Multi-phase spec-driven build |
| `mattpocock-skills` | [open](mattpocock-skills/README.md) | TDD, review, diagnosis, specs |
| `universal-modder` | [open](universal-modder/README.md) | Reverse engineering and modding |

## Check
`scripts/check-icm.ps1` exits 0.
