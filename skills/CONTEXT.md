# skills - Vendored Agent Skills Shelf (8 Packs)

Ưu tiên nạp **`icm-architect`** trước nếu thiết kế workspace nhiều bước, sau đó nạp **`karpathy-skills`** + **`fable-5-skills`** cho kỷ luật viết code, rồi mới chọn các skill chuyên biệt theo nhánh Design hoặc Backend. Không nạp tất cả 8 pack cùng lúc.

## Inputs
- Reference: `../_shared/routing-matrix.md`
- Reference: `../_shared/agent-install.md`
- Reference: `../design/CONTEXT.md`

## Catalog (ICM -> Rules -> Domain)

| Priority / Pack | Path | Track | When to Load |
|---|---|---|---|
| `icm-architect` | [icm-architect](icm-architect/SKILL.md) | **1. ICM Core** | Build or restructure a multi-step workspace, knowledge bundle, context map, or vault into ICM. |
| `karpathy-skills` | [karpathy-guidelines](karpathy-skills/skills/karpathy-guidelines/SKILL.md) | **2. Code Rules** | Baseline coding discipline (minimal diff, surgical edits, verify every change). |
| `fable-5-skills` | [fable-5](fable-5-skills/SKILL.md) | **2. Agent Rules** | Session discipline (`act-when-ready`, `no-gold-plating`, `grounded-progress`, `scope-guard`). |
| `ui-ux-pro-max` | [ui-ux-pro-max](ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) | **3A. Design** | UI/UX style systems, palettes, typography, charts, accessibility (also indexed in [design/CONTEXT.md](../design/CONTEXT.md)). |
| `replica-skills` | [replica-skills](replica-skills/README.md) | **3A / 3B Split** | Clone an existing product end-to-end (`replica-design` in Design, `replica-backend`/`architect` in Backend). |
| `spec-kit` | [spec-kit](spec-kit/README.md) | **3B. Backend** | Multi-phase new app planning (`specify -> plan -> tasks -> implement`). |
| `mattpocock-skills` | [mattpocock-skills](mattpocock-skills/README.md) | **3B. Backend** | `grill-me`, `tdd`, `code-review`, `codebase-design`, `diagnosing-bugs`, `to-spec`. |
| `universal-modder` | [universal-modder](universal-modder/README.md) | **3B. RE / Mod** | Reverse engineering, game/app modding, binary & asset analysis playbooks. |

## Naming & Sync Rule
Keep subfolder names identical to [sync-upstream.ps1](../scripts/sync-upstream.ps1). Never move `ui-ux-pro-max/` out of `skills/`, and never copy ICM docs inside any upstream subfolder.

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root to verify all shelf links resolve.
