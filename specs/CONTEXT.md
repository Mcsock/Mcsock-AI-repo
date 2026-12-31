---
title: specs shelf
type: shelf
description: One folder per Spec Kit feature.
---

# specs shelf

This folder tells what each Spec Kit feature must do, how to build it and which work is open.

## Inputs
- Working: the feature folder that `.specify/feature.json` names. That file is local and not in Git.
- Reference: `../.specify/memory/constitution.md`

Load the `speckit-*` skill of the phase first. It names the files to read. Do not read the other features.

## Outputs
Each feature has a folder `NNN-short-name/`:
- `/speckit-specify` writes `spec.md`.
- `/speckit-plan` writes `plan.md` and its related files.
- `/speckit-tasks` writes `tasks.md`.

The files show the status. If there is no `plan.md`, only the spec is complete. If `tasks.md` has open boxes, work is open.

| Feature | Note |
|---|---|
| [001-complete-claude-hook](001-complete-claude-hook/spec.md) | Closed. The [lean hook set](../_shared/hook-lean-design.md) replaced it |
| [002-load-named-skills](002-load-named-skills/spec.md) | Complete |
| [003-enforce-ste-documents](003-enforce-ste-documents/spec.md) | Complete |
| [004-enforce-icm-load](004-enforce-icm-load/spec.md) | Complete. It replaces the part of spec 002 about `icm-architect` |
| [005-independent-hook-doctor](005-independent-hook-doctor/spec.md) | Complete. It makes the hook doctor independent of the suites of the hooks |
| [006-fix-icm-defects](006-fix-icm-defects/spec.md) | Complete. It adds the structure check, the new step limit and the use of `LSP` |
| [007-correct-hook-log](007-correct-hook-log/spec.md) | Complete. It corrects the hook log and its audit |
| [008-examine-code-hooks](008-examine-code-hooks/spec.md) | Complete. It examines the six codes for code work and corrects five defects |
| [009-require-code-tools](009-require-code-tools/spec.md) | Complete. It makes the hooks require the code tools before a code edit |
| [010-faster-hooks](010-faster-hooks/spec.md) | Complete. It makes the hooks, the check of this repo, the hook doctor and the log report faster |
| [011-faster-hook-work](011-faster-hook-work/spec.md) | Complete. It makes the checks of hook work faster and decreases the Git starts |
| [012-faster-checks](012-faster-checks/spec.md) | Complete. It finds defects in lists and documents first, and removes work that checks nothing |
| [013-fix-stress-defects](013-fix-stress-defects/spec.md) | Complete. It corrects the 35 defects that the stress cases found |

## Broken on purpose
A Spec Kit step can use more than 8,000 tokens, also without its skill. The last phases need the constitution, the spec, the plan and the tasks together. Keep these files short.

Spec Kit makes the files in `.specify/` and `.claude/skills/speckit-*`. Do not edit them by hand. Only the constitution is ours. To update the other files, run `specify init --here --force --non-interactive --integration claude --script ps --ignore-agent-tools`.

## Check
`scripts/check-icm.ps1` exits 0. Each feature folder has a row above.
