# Implementation Plan: Complete the Claude Code hook

**Branch**: `001-complete-claude-hook` (not created, the work was on `main`) | **Date**: 2026-12-27 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command. Its definition describes the execution workflow.

## Summary

Remove the wrong refusals and reminders from the real Claude log. Make Claude read `spec.md` and `tasks.md`. Then show the result in a real Claude session. There are no new components. The plan has three changes: search file names in fewer places, ignore string content for design, and add the state `WAIT` to the doctor. The causes and decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12, standard library only

**Primary Dependencies**: No external packages. Git and Claude Code 2.1.139 or later are necessary (this computer has 2.1.358)

**Storage**: Marker files and log in `~/.local/state/mcsock-agent`. The format does not change

**Testing**: `unittest`, `scripts/hook_doctor.py`, and hooks that `scripts/test_hook_doctor.py` breaks on purpose

**Target Platform**: Windows 11

**Project Type**: Command line hook script

**Performance Goals**: The check before a command takes less than 3 seconds. The end of the turn takes less than 2 seconds if the hook did not change, and less than 30 seconds after a hook change

**Constraints**: No comments in code. No edits in upstream folders. No installation or approval of the Codex hook. The shared functions must keep the Codex and agy tests green

**Scale/Scope**: 15 requirements, 2 code files and 2 test files

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Before research | After design |
|---|---|---|
| I. Refuse what must be refused | Pass if each current refusal stays (FR-003) | Pass. The hook also asks for `tasks.md` and combines refusals. A name that is only mentioned passes, and `Stop` checks again |
| II. No wrong refusal | This is the goal of the feature | Pass for the real commands in the log |
| III. Accept only successful evidence | Pass | Pass. Parallel tests with a missing suite do not count |
| IV. A checked end of the turn | Pass | Pass. `WAIT` does not remind. `FAIL` and a timeout still remind |
| V. One rule set for three agents | Temporary difference at GATE-SPEC | Pass with a line in the exception table. See Complexity Tracking |
| VI. A failed hook does not stop the work | Pass | Pass. If the syntax analysis fails, the hook uses the current method |
| VII. The live hook is the tested hook | Codex waits for the sync | Pass. `WAIT` stays visible |

**The constitution must change before the code**, as its own procedure says. The version is 2.0.0, because the meaning of GATE-SPEC changes.

- GATE-SPEC: read `spec.md` and `tasks.md` if they exist.
- GATE-COMPACT: after compaction, also read these files again, not only the two skills.
- New codes **GATE-ONCE** (one refusal names all steps) and **PASS-RUN** (run tests, read, write to the temporary folder).
- GATE-DESIGN, PROOF-TEST, STOP-HIDDEN, STOP-DOCTOR: add strings, parallel tests, generated files and `WAIT`.
- LIVE-MATCH, LIVE-TRUST: define an item for the owner.
- Exception table: until the sync, Codex and agy do not ask for `tasks.md`. Codex does not ask for a new read of the feature documents after compaction. agy stays exempt from GATE-COMPACT.

## Project Structure

### Documentation (this feature)

```text
specs/001-complete-claude-hook/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/hook-and-doctor.md
├── checklists/requirements.md
├── tasks.md             # made by /speckit-tasks
└── sync.md              # made in US5
```

### Source Code (repository root)

```text
.specify/memory/constitution.md   # changes first
scripts/
├── rule_hooks.py                 # R1, R2, R4, R5, R6, R7
├── hook_doctor.py                # R3 and scenarios for the new codes
├── test_rule_hooks.py            # tests for each requirement
└── test_hook_doctor.py           # breaks each new behavior
_shared/
├── rule-hooks.md                 # new behavior and limits
└── agy-hooks.md                  # the part that changes for agy immediately
```

**Structure Decision**: Keep the current structure. This feature does not change `codex_hooks.py` or `agy_hooks.py`.

### Sequence of the work

1. Constitution 2.0.0 and doctor scenarios for the new codes. Run them and see them fail.
2. US2 (R3, R4, R5). This is first, so that the next steps get no wrong reminders.
3. US1 (R1, R2).
4. US3 (R6) and US6 (R7).
5. Documents, hooks broken on purpose, and the full doctor.
6. US4: a real Claude session. The owner must agree to start it.
7. US5: the sync table.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Claude asks for `tasks.md`, Codex and agy do not yet | The owner selected Claude first and a later sync | A change for the three agents now causes many installations and approvals of the Codex hook |
| agy gets R1, R2, R4 immediately | agy runs the shared code from the repo | A separate copy for agy doubles the code, against principle V |
