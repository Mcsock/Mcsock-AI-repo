---
title: Backend combos
type: playbook
description: Backend track sequences.
---

# Backend combos

## Inputs
- Reference: `../skills/CONTEXT.md`
- Reference: `../tools/CONTEXT.md`

Skip design tools.

| Combo | Sequence | Done when |
|---|---|---|
| B1 Specs | `grill-me` if unclear -> `spec-kit` (large) or `to-spec` + `tdd` (small) | Tests fail, then pass |
| B2 Knowledge | code: `graphify`; schema: `auto-ontology`; SDK docs: `context7` | Answers cite real sources |
| B3 Quality | `code-review` + `diagnosing-bugs`; debt: `ponytail`; untrusted skill: `skillspector` | Tests and scans clean |
| B4 Research and desktop | `agent-reach` -> `chrome-devtools` -> `agent-desktop` | Sources checked directly |
| B5 CLI | `cli-anything`; binary only: `rea` + `agent-desktop` | Real commands return JSON |
| B6 Reverse engineering | `universal-modder` -> `rea` | Findings match observed behavior |

## Check
Run the project's targeted tests and review the diff. In Claude Code, [hooks](rule-hooks.md) remind once if no test passed after the last code edit; in Codex and Antigravity also if the diff was not read.
