# Implementation Plan: Fix the ICM defects and the other open defects

**Branch**: `006-fix-icm-defects` (not created, the work is on `main`) | **Date**: 2026-12-28 | **Spec**: [spec.md](./spec.md)

## Summary

A new script finds the structure errors, and `check-icm.ps1` calls it. The hooks count a call of `LSP`, use a moved config folder and stay fast after long output. Two tools report a failure and do not stop. The documents get the new limit, the new routes and the steps to add a repo. [research.md](research.md) contains the decisions.

## Technical Context

**Language/Version**: Python 3.12 or later, standard library only. Windows PowerShell 5.1

**Primary Dependencies**: Git

**Storage**: The current state folder of the hooks. One new field in a named item

**Testing**: `unittest` with temporary Git repos, and the simulated agents in `scripts/hook_doctor.py`

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line checks and hooks

**Performance Goals**: The check before an edit takes less than 3 seconds. The structure check adds less than 1 second to `check-icm.ps1`

**Constraints**: No comments in code. No change to a vendored folder. The hook log does not change. The registration of the hooks does not change

**Scale/Scope**: 34 vendored repos, approximately 90 documents, three agents

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| New behavior needs the constitution first | Pass. The owner approved version 8.0.0 for the `LSP` tool. `tasks.md` changes the constitution before the code |
| Enforce only a rule that a machine can check | Pass. Each structure rule compares files. The hook compares a file extension with a list |
| The same scenarios for each agent | Pass. Section VI gets a row, because Codex and Antigravity have no `LSP` tool |
| SAFE-SPEED | Pass. The slow inputs of research R5 get tests |
| SAFE-LOG | Pass. The log does not change |
| SAFE-INSTALL | Pass. The installer changes only the hooks of this repo, in the folder of the variable |
| LIVE-MATCH | Pass for Claude and Antigravity. Codex shows `WAIT` until the owner installs and approves the new copy |
| Procedure: write a test that fails first | Pass. `tasks.md` puts each test before its code |
| Do not make a rule weaker to get a pass | Pass. GATE-NAMED still needs a real use of the plugin |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/006-fix-icm-defects/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/repo-check.md
├── checklists/
└── tasks.md
```

### Source Code (repository root)

```text
scripts/
├── check-icm.ps1            # calls the structure check, loses the fixed list
├── icm_structure.py         # new: the rules of FR-001 and FR-006
├── test_icm_structure.py    # new
├── rule_hooks.py            # config folder, languages of a plugin, use of LSP
├── claude_hooks.py          # answer of LSP, fast search for a source
├── hook_doctor.py           # config folder, a suite that cannot be imported, one case for LSP
├── probe_tools.py           # a manifest without a version
└── test_*.py
.specify/memory/constitution.md
_shared/, personal-config/, the contracts of the shelves, AGENTS.md
```

**Structure Decision**: Add one script and its test. All other changes are in current files.

## Complexity Tracking

There is no violation of the constitution. This section is empty on purpose.
