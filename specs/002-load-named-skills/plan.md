# Implementation Plan: Load the named items and the code skills

**Branch**: `002-load-named-skills` (not created, the work is on `main`) | **Date**: 2026-12-27 | **Spec**: [spec.md](./spec.md)

## Summary

Add START-NAMED, GATE-SKILL, GATE-NAMED and STOP-NAMED to the hooks of the three agents. Remove the content of the two code skills from the session start. The gate from spec 003 and spec 004 gets two more types of missing steps. The start of a request finds the names and keeps them in the state of the turn. [research.md](research.md) contains the decisions.

**Second part** (FR-027 to FR-030): the list of names also reads the four ICM tables. A table item that is not an installed skill is loaded by a full read of its entry file. `check-icm.ps1` reports a vendored repo without a row.

## Technical Context

**Language/Version**: Python 3.12 or later, standard library only

**Primary Dependencies**: Git

**Storage**: The current state folder of the hooks. The evidence file of Codex and Antigravity gets three new kinds of rows

**Testing**: `unittest` with the simulated agents in `scripts/hook_doctor.py`, and the cases of the doctor

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks

**Performance Goals**: The start of a request and the check before an edit each take less than 3 seconds

**Constraints**: No comments in code. No text of a request in the log or in the state. Each saved state of the live scripts works, because Claude Code and Antigravity run them from this folder

**Scale/Scope**: Five codes, three agents, approximately 200 names on this computer

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| Enforce only a rule that a machine can check | Pass. The hook compares names and looks for a load |
| Do not predict which files a shell command will write | Pass. STOP-NAMED and the second part of GATE-SKILL read Git at the end of the turn |
| At session start, give only the catalog | Pass. This change removes the content of the skills |
| Remind a maximum of one time for each turn | Pass. The two new items go into the current reminder |
| One refusal names all missing steps | Pass. One function collects the steps |
| SAFE-OUTPUT, SAFE-INPUT | Pass. One new output, in the format that each agent documents |
| SAFE-SPEED | Pass. The list of names is made at the start of the request, not at each edit. The four tables add four small files |
| SAFE-LOG | Pass. The log gets names of items, not the text of the request |
| LIVE-MATCH | Claude Code passes. Antigravity and Codex need an installation by the owner, because the tool filters change |
| Section VI, differences | Pass. GATE-SKILL has no compaction rule in Antigravity, and the NAMED codes do not apply to a run that Claude started |
| Name and Load of version 6.0.0 | Pass. The tables are a source of names, and an installed skill keeps its rule |
| Procedure: write a test that fails first | Pass. `tasks.md` puts each test before its code |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/002-load-named-skills/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/hook-output.md
├── checklists/requirements.md
├── checklists/hook-behavior.md
└── tasks.md
```

### Source Code (repository root)

```text
scripts/
├── rule_hooks.py          # the list of names, the ICM tables, the search in a request
├── check-icm.ps1          # a vendored repo without a row
├── claude_hooks.py        # session start, request start, gate, reminder
├── codex_hooks.py         # evidence for loads, compaction, subagents and tools
├── agy_hooks.py           # text at the start of a request, no NAMED codes for a run from Claude
├── hook_doctor.py         # new cases, new breaks, an empty NO_HOOK
├── test_rule_hooks.py
├── test_claude_hooks.py   # the scenarios for the three agents
├── test_codex_hooks.py
├── test_agy_hooks.py
└── test_hook_doctor.py
_shared/
├── rule-hooks.md
├── codex-hooks.md
├── agy-hooks.md
├── hook-lean-design.md
└── rule-adherence.md
personal-config/           # the source of the global rules, section "Code"
```

**Structure Decision**: Keep the current files. The feature adds no script.

## Complexity Tracking

There is no violation of the constitution. This section is empty on purpose.
