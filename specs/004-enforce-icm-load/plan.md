# Implementation Plan: Load icm-architect before a new structure file

**Branch**: `004-enforce-icm-load` (not created, the work is on `main`) | **Date**: 2026-12-27 | **Spec**: [spec.md](./spec.md)

## Summary

Add `GATE-ICM` to the check before a file edit and `STOP-ICM-LOAD` to the check at the end of the turn. The mechanism for `asd-ste100` from spec 003 gets the skill name as a parameter. Thus the same functions serve the two skills. The only new check tells if a file is a structure file. [research.md](research.md) contains the decisions.

## Technical Context

**Language/Version**: Python 3.12 or later, standard library only

**Primary Dependencies**: Git

**Storage**: The current state folder of the hooks. No new file type

**Testing**: `unittest` with the simulated agents in `scripts/hook_doctor.py`

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks

**Performance Goals**: The check before an edit takes less than 3 seconds

**Constraints**: No comments in code. No text of a file in the log or in the state. The hook registration does not change. Each saved state of the live scripts works

**Scale/Scope**: Two codes, three agents, two skills

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| Enforce only a rule that a machine can check | Pass. The hook compares a path with a commit and looks for a load |
| Do not predict which files a shell command will write | Pass. `STOP-ICM-LOAD` reads Git at the end of the turn |
| Load content at the step that needs it | Pass. The refusal names the skill. The session start does not change |
| Remind a maximum of one time for each turn | Pass. The new item goes into the current reminder |
| One refusal names all missing steps | Pass. One function collects research and the two skills |
| SAFE-OUTPUT, SAFE-INPUT, SAFE-LOG | Pass. The JSON formats do not change. The reminder has file names, but no text of a file |
| SAFE-SPEED | Pass. The check adds one Git process of 0.07 seconds |
| LIVE-MATCH | Pass for Claude and Antigravity, because their registration does not change. Codex shows `WAIT` until the owner installs |
| Procedure: write a test that fails first | Pass. `tasks.md` puts each test before its code |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/004-enforce-icm-load/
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
├── rule_hooks.py          # the names of the two skills, the structure file check, a committed move
├── claude_hooks.py        # the gate, the notice and the reminder for the two skills
├── codex_hooks.py         # the load of the two skills, a file that a patch deletes
├── agy_hooks.py           # no change expected, the scenarios prove it
├── test_rule_hooks.py
├── test_claude_hooks.py   # the scenarios for the three agents
├── test_codex_hooks.py
├── test_agy_hooks.py
└── test_hook_doctor.py    # the scenario that only Claude Code has
_shared/
├── rule-hooks.md
├── codex-hooks.md
└── agy-hooks.md
```

**Structure Decision**: Keep the current files. The feature adds no script and no folder outside the spec. `scripts/hook_doctor.py` needs no change, because it already accepts the notice.

## Complexity Tracking

There is no violation of the constitution. This section is empty on purpose.
