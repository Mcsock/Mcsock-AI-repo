# Implementation Plan: Faster hooks

**Branch**: `010-faster-hooks` (not created, the work is on `main`) | **Date**: 2026-12-28 | **Spec**: [spec.md](./spec.md)

## Summary

The hooks stay in Python. Each run reads a session record one time and loads fewer modules. The check of this repo skips the vendored folders before it opens them, and it gets the list of documents from a faster Git command. The hook doctor makes the Git data of a sample project one time and copies it. The log report finds each project one time. [research.md](research.md) has the numbers, the comparison with Rust and the decisions.

## Technical Context

**Language/Version**: Python 3.12 or later with the standard library only, and Windows PowerShell 5.1

**Primary Dependencies**: None

**Storage**: No new file. The data that a run keeps is in memory, and it goes away when the run ends

**Testing**: `unittest`, the hook doctor, and a comparison of the earlier and the new version on the recorded sessions of this computer

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks

**Performance Goals**: SC-001, SC-002, SC-005 and SC-006 of the spec

**Constraints**: No comments in code. No change to a decision, message or log line. No edit of a vendored folder

**Scale/Scope**: Four hook files, two files of the repo check (one is new), the doctor and the log report. Approximately 40 changed lines

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| New behavior needs the constitution first | Not applicable. No behavior changes |
| The same scenarios for each agent | Pass. The three agents use one function for the single read |
| SAFE-SPEED | Pass. The first edit in a long session took 3.3 seconds, which is more than the limit. The new time is less than 2 seconds |
| SAFE-LOG | Pass. The log lines do not change |
| LIVE-MATCH | Pass for Claude and Antigravity. Codex shows `WAIT` until the owner approves the new copy |
| Write a test that fails first | Pass. `tasks.md` puts each test before its code |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/010-faster-hooks/
├── spec.md
├── plan.md
├── research.md
├── quickstart.md
├── checklists/
└── tasks.md
```

There is no `data-model.md` and no `contracts/`, because the feature adds no stored data and no interface.

### Source Code (repository root)

```text
scripts/
├── rule_hooks.py            # one read of a record for each run
├── claude_hooks.py          # modules that only some runs need, one search for each name
├── codex_hooks.py           # the same single read for its record
├── agy_hooks.py             # the same single read for its record
├── hook_audit.py            # one search for each project folder
├── hook_doctor.py           # Git data of a sample project from memory, and the option --fast
├── check-icm.ps1            # the faster list of documents
├── icm_links.py             # new: starts _tools/links.py and skips a folder before it is opened
├── test_icm_structure.py    # tests of the links check and the list
├── test_rule_hooks.py       # tests of the single read
└── test_hook_doctor.py      # tests of the sample projects and the fast mode
```

**Structure Decision**: One small new script. `_tools/links.py` must stay an exact copy of the upstream file, thus `icm_links.py` changes only how that script lists the files.

## Complexity Tracking

No violation to justify.
