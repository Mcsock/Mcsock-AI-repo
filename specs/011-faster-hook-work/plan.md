# Implementation Plan: Faster work on the hooks

**Branch**: `011-faster-hook-work` (not created, the work is on `main`) | **Date**: 2026-12-28 | **Spec**: [spec.md](./spec.md)

## Summary

The hook doctor gets the option `--only <code>`, which checks one or more rules in less than a minute. The run without an option becomes the one complete check before a commit. Its cases start the real hooks. Its tests and breaks use Python programs that stay open. The hooks ask Git each question one time in a run. The guides tell which check to run at each step. [research.md](research.md) has the numbers and the decisions.

## Technical Context

**Language/Version**: Python 3.12 or later with the standard library only, and Windows PowerShell 5.1

**Primary Dependencies**: None

**Storage**: No new file

**Testing**: `unittest`, the hook doctor, and a comparison of the earlier and the new version on the recorded sessions of this computer

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks and their checks

**Performance Goals**: SC-001, SC-002 and SC-003 of the spec

**Constraints**: No comments in code. No change to a decision or message. No edit of a vendored folder. No check disappears

**Scale/Scope**: Two hook files, the doctor and its tests. Approximately 100 changed lines

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| New behavior needs the constitution first | Not applicable. No behavior of a hook changes |
| The same scenarios for each agent | Pass. The three agents use the same functions for Git |
| SAFE-LOG | Pass. The log lines do not change |
| LIVE-MATCH | Pass for Claude and Antigravity. Codex shows `WAIT` until the owner approves the new copy |
| The doctor writes only to its own temporary folder | Pass. A stored result of an earlier run would break this rule. Thus there is no such file |
| Do not make a rule weaker to get a pass | Pass. The owner approved the open programs for the tests and the breaks |
| Write a test that fails first | Pass. `tasks.md` puts each test before its code |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/011-faster-hook-work/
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
├── rule_hooks.py            # each question to Git one time in a run
├── claude_hooks.py          # one list of objects at the end of a turn, no question for a loaded skill
├── hook_doctor.py           # --only, one complete check, open programs for the tests and the breaks
├── test_claude_hooks.py     # tests of the Git questions, for the three agents
└── test_hook_doctor.py      # tests of --only and the complete check
```

**Structure Decision**: No new script. The doctor already has the cases, the breaks and the tests.

## Complexity Tracking

There is no violation to explain.
