---
title: Backend combos
type: playbook
description: Backend track sequences.
---

# Backend combos

## Inputs
- Reference: `../skills/CONTEXT.md`
- Reference: `../tools/CONTEXT.md`

Do not load design tools.

| Combo | Sequence | Done when |
|---|---|---|
| B1 Specs | If the request is not clear, `grill-me`. Then `to-spec` + `tdd`. Use `spec-kit` only if the user asks for it | Tests fail, then pass |
| B2 Knowledge | For code, `graphify`. For a schema, `auto-ontology`. For SDK documentation, `context7` | Answers cite real sources |
| B3 Quality | `code-review` + `diagnosing-bugs`. For technical debt, `ponytail`. For an untrusted skill, `skillspector` | The tests and scans pass |
| B4 Research and desktop | `agent-reach` -> `chrome-devtools` -> `agent-desktop` | You opened each source |
| B5 CLI | `cli-anything`. If you have only a binary, `rea` + `agent-desktop` | Real commands return JSON |
| B6 Reverse engineering | `universal-modder` -> `rea` | Findings match observed behavior |
| B7 Bug fix | `LSP` or a type checker to find all uses -> a test that fails -> the correction -> `LSP` again | The test passes. The edit caused no new type error |
| B8 Slow code | `fast-anything` or a profiler -> `diagnosing-bugs` -> measure again | The same measurement is faster, and the tests pass |
| B9 Same change in many places | `ast-grep` search -> read the matches -> `ast-grep` with `-U` | The diff has only the intended changes, and the tests pass |

## Check
Run the targeted tests of the project. Then read the diff. [Hooks](rule-hooks.md) remind you one time if no test passed after the last code edit. No hook makes sure that you read the diff.
