# Implementation Plan: Load asd-ste100 before a document edit

**Branch**: `003-enforce-ste-documents` (not created, the work is on `main`) | **Date**: 2026-12-27 | **Spec**: [spec.md](./spec.md)

## Summary

Add `GATE-STE` to the check before a file edit and `STOP-STE` to the check at the end of the turn. The shared core does the work for the three agents. Each agent file only tells how to find a load and how to read an edit call. [research.md](research.md) contains the decisions.

## Technical Context

**Language/Version**: Python 3.12 or later, standard library only

**Primary Dependencies**: Git. The linter `ste-lint.py` of the installed skill

**Storage**: The current state folder of the hooks. No new file type

**Testing**: `unittest` with the simulated agents in `scripts/hook_doctor.py`

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks

**Performance Goals**: The check before an edit takes less than 3 seconds

**Constraints**: No comments in code. No text of a document in the log or in the state. The hook registration does not change

**Scale/Scope**: Two codes, three agents, 48 current documents in this repo

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| Enforce only a rule that a machine can check | Pass. The hook checks a load, changed lines and letters. It does not judge the style |
| Do not predict which files a shell command will write | Pass. `STOP-STE` reads Git at the end of the turn |
| Load content at the step that needs it | Pass. The refusal names the skill. The session start does not change |
| Remind a maximum of one time for each turn | Pass. The new items go into the current reminder |
| One refusal names all missing steps | Pass. One function collects research and the skill |
| SAFE-OUTPUT, SAFE-INPUT, SAFE-LOG | Pass. The output formats are in [the contract](contracts/hook-output.md). The reminder has file names, line numbers and rule names, but no text of the document |
| SAFE-SPEED | Pass. The check needs one Git command. A mark in the state folder makes a load permanent for the session |
| LIVE-MATCH | Pass for Claude and Antigravity, because their registration does not change. Codex shows `WAIT` until the owner installs |
| Procedure: write a test that fails first | Pass. `tasks.md` puts each test before its code |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/003-enforce-ste-documents/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/hook-output.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
scripts/
├── rule_hooks.py          # document filter, text comparison, changed lines, linter, Vietnamese check
├── claude_hooks.py        # the gate, the snapshot, the reminder, the load in Claude Code
├── codex_hooks.py         # the files of a patch, the load by a full read
├── agy_hooks.py           # the edit arguments, the notice, the delegated run
├── hook_doctor.py         # accept the notice as a correct output
├── test_rule_hooks.py
├── test_claude_hooks.py   # the scenarios for the three agents
├── test_codex_hooks.py
└── test_agy_hooks.py
_shared/
├── rule-hooks.md
├── codex-hooks.md
└── agy-hooks.md
```

**Structure Decision**: Keep the current files. The feature adds no script and no folder outside the spec.

## Complexity Tracking

There is no violation of the constitution. This section is empty on purpose.
