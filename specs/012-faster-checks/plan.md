# Implementation Plan: Faster hooks, doctor and tests, third round

**Branch**: `012-faster-checks` (not created, the work is on `main`) | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

## Summary

The doctor examines the lists and the documents first, and it stops if one of them has a defect. It removes its temporary files during the work. The document check starts its three parts at the same time. The hooks compile a search pattern at its first use. [research.md](research.md) has the numbers and the decisions.

## Technical Context

**Language/Version**: Python 3.12 or later with the standard library only, and Windows PowerShell 5.1

**Primary Dependencies**: None

**Storage**: No new file

**Testing**: `unittest`, the hook doctor, and a comparison of the earlier and the new version on the recorded sessions of this computer

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks and their checks

**Performance Goals**: SC-001 to SC-004 of the spec

**Constraints**: No comments in code. No change to a decision or message. No edit of a vendored folder. No check disappears

**Scale/Scope**: Four hook files, the document check, the doctor and its tests. Approximately 100 changed lines

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| New behavior needs the constitution first | Not applicable. No behavior of a hook changes |
| The same scenarios for each agent | Pass. The three agents use the same patterns |
| SAFE-LOG | Pass. The log lines do not change |
| LIVE-MATCH | Pass for Claude and Antigravity. Codex shows `WAIT` until the owner approves the new copy |
| The doctor writes only to its own temporary folder | Pass |
| Do not make a rule weaker to get a pass | Pass. A method that decreases the checks waits for the owner |
| Write a test that fails first | Pass. `tasks.md` puts each test before its code |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/012-faster-checks/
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
├── rule_hooks.py            # the class for late patterns, the digest without OpenSSL
├── claude_hooks.py          # late patterns
├── codex_hooks.py           # late patterns
├── agy_hooks.py             # late patterns
├── check-icm.ps1            # three checks at the same time, fewer names from Git
├── hook_doctor.py           # first checks, removal during the work
├── test_rule_hooks.py       # tests of the patterns
├── test_icm_structure.py    # tests of the document check
└── test_hook_doctor.py      # tests of the first checks and of the removal
```

**Structure Decision**: No new script. Each change is in the file that has the slow part.

## Complexity Tracking

There is no violation to explain.
