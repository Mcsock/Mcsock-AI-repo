# Implementation Plan: Independent hook doctor

**Branch**: `005-independent-hook-doctor` (not created, the work is on `main`) | **Date**: 2026-12-27 | **Spec**: [spec.md](./spec.md)

## Summary

The doctor gets its own cases. Each case quotes the constitution and plays events against the installed hooks in a temporary home. The report names the rules without a case and the codes without a hook. An option breaks the hook code on purpose and shows that a case finds each break. The doctor also compares its events with the real sessions on this computer.

## Technical Context

**Language/Version**: Python 3.12 or later

**Primary Dependencies**: The standard library and Git. No new dependency

**Storage**: Only the temporary folder of the run. The doctor reads the session files and the hook log

**Testing**: `unittest` in `scripts/test_hook_doctor.py`

**Target Platform**: Windows 11. The code uses no Windows function in the new parts

**Project Type**: Command line script

**Performance Goals**: A usual run of approximately two minutes. One case in less than 15 seconds

**Constraints**: No change to the hook code or its suites. No comments in the code. No session text in the output

**Scale/Scope**: Approximately 100 cases for three agents

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| The doctor writes only to its temporary folder | Pass. Each player has a project in that folder. The breaks use a copy of the hook code there |
| No change to `trusted_hash`, no approval | Pass. The new parts do not start Codex |
| `WAIT` only for Codex | Pass. No change |
| Change the constitution first if a behavior has no code | Pass. The hooks do not change. The new statuses are about the report |
| "The result MUST have no `FAIL` about behavior" | Pass. `GAP` is separate, and the end status 2 is not a pass |
| Each code has a test in `scripts/test_claude_hooks.py` | Pass. No change to that rule or that file |

After Phase 1, the result is the same.

## Project Structure

### Documentation (this feature)

```text
specs/005-independent-hook-doctor/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cases.md
│   └── doctor-output.md
└── tasks.md
```

### Source Code (repository root)

```text
scripts/
├── hook_doctor.py        # cases, rules, breaks, real events, statuses
├── hook_audit.py         # reused: the reader of the log and of the session files
└── test_hook_doctor.py   # tests of the new parts
_shared/rule-hooks.md     # guide: "Hook doctor" and "Log and audit"
PROGRESS.md
```

**Structure Decision**: The cases are in `scripts/hook_doctor.py`, because the classes that simulate the agents are there. The scope of the task names no new file.

## Design

1. **Players**: The classes `Claude`, `Codex` and `Agy` get the actions that the cases need: load a skill, read a part of it, edit, and run a shell command. The suites have their own versions of these actions and keep them.
2. **Cases**: A function with a decorator. The decorator gets the quotes and the agents. The name of the function gives the code.
3. **Homes**: For each agent, there is one home with the four skills and one home without the two document skills. A case about this repo gets its own copy of the hook code.
4. **Coverage**: One function reads the rules from the constitution. It compares them with the quotes.
5. **Breaks**: A list of replacements. The proof copies the hook code, does one replacement, installs the copy and plays the cases of that code.
6. **Real events**: Each player keeps the names of the fields that it sent. The doctor compares them with the session files and the log.
7. **Report**: The statuses and the end status of the [contract](contracts/doctor-output.md).

## Complexity Tracking

There are no violations.
