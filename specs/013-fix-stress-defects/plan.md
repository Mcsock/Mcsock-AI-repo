# Implementation Plan: Correct the defects of the stress cases

**Branch**: `013-fix-stress-defects` (not created, the work is on `main`) | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

## Summary

One function reads a command as the shell does, and all searches use it. The other defects are small changes of existing patterns and functions. Astra and Neon write the changes in two copies. Claude merges them and does all checks. [research.md](research.md) has the causes and the decisions R1 to R12.

## Technical Context

**Language/Version**: Python 3.12 or later with the standard library only

**Primary Dependencies**: None

**Storage**: No new file. The snapshot of a turn has more digests

**Testing**: The stress cases, the hook doctor, `unittest`, and a comparison of the earlier and the new version on the recorded sessions of this computer

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks and their checks

**Performance Goals**: SC-004 and SC-005 of the spec

**Constraints**: No comments in code. No change of the constitution. No edit of a vendored folder. No save to the live hook files before the copy passes

**Scale/Scope**: Four hook files, the doctor and the stress cases. Approximately 150 changed lines of hook code

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| New behavior needs the constitution first | Pass. Each case quotes a rule that exists |
| Write a test that shows the error, then change the code | Pass. The 35 cases fail now |
| The same scenarios for each agent | Pass. Only the cases for one agent have a reason in section VI or in the events of that agent |
| Do not make a rule weaker to get a pass | Pass. FR-003 forbids it, and Claude compares the cases with their first text |
| SAFE-SPEED | Measured at the end (SC-004) |
| LIVE-MATCH and LIVE-TRUST | Codex shows `WAIT` until the owner approves the new copy |
| The doctor writes only to its own temporary folder | Pass |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/013-fix-stress-defects/
├── spec.md
├── plan.md
├── research.md
├── quickstart.md
├── checklists/
└── tasks.md
```

There is no `data-model.md` and no `contracts/`, because the feature adds no stored data and no interface for other programs.

### Source Code (repository root)

```text
scripts/
├── rule_hooks.py      # Astra: commands, tests, deletions. Neon: names, text, comments, tokens
├── claude_hooks.py    # Astra: research. Neon: notes, snapshot, document check, labels
├── codex_hooks.py     # Astra: failed web requests
├── agy_hooks.py       # Neon: the Edits list
├── hook_doctor.py     # 35 cases and their breaks
└── hook_stress.py     # 39 cases that passed before
```

**Structure Decision**: No new script. Two agents change `rule_hooks.py` and `claude_hooks.py`, but in different functions and in different copies.

## Complexity Tracking

There is no violation to explain.
