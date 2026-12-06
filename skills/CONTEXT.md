# skills - Vendored Agent Skills Shelf (8 Packs)

Read only the specific skill pack needed for the current project; do not load all eight into context.

## Inputs
- Reference: `../_shared/routing-matrix.md`
- Reference: `../_shared/agent-install.md`

## Catalog

| Pack | Path | When to Load |
|---|---|---|
| `karpathy-skills` | [karpathy-guidelines](karpathy-skills/skills/karpathy-guidelines/SKILL.md) | Baseline coding discipline (minimal diff, surgical edits, verify). |
| `fable-5-skills` | [fable-5](fable-5-skills/SKILL.md) | Session discipline (`act-when-ready`, `no-gold-plating`, `grounded-progress`, `scope-guard`). |
| `spec-kit` | [spec-kit](spec-kit/README.md) | Multi-phase new app planning (`specify -> plan -> tasks -> implement`). |
| `ui-ux-pro-max` | [ui-ux-pro-max](ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) | UI/UX style systems, palettes, typography, charts, accessibility. |
| `replica-skills` | [replica-skills](replica-skills/README.md) | Clone an existing product end-to-end (`recon -> build -> deploy`). |
| `mattpocock-skills` | [mattpocock-skills](mattpocock-skills/README.md) | `grill-me`, `tdd`, `code-review`, `codebase-design`, `diagnosing-bugs`, `to-spec`. |
| `universal-modder` | [universal-modder](universal-modder/README.md) | Reverse engineering, game/app modding, binary & asset analysis playbooks. |
| `icm-architect` | [icm-architect](icm-architect/SKILL.md) | Build or restructure a multi-step workspace, knowledge bundle, or vault into ICM. |

## Naming & Sync Rule
Keep subfolder names identical to [sync-upstream.ps1](../scripts/sync-upstream.ps1). Never copy `icm-architect` or shelf docs inside any upstream subfolder.

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root to verify all shelf links resolve.
