---
description: "Tasks for the independent hook doctor"
---

# Tasks: Independent hook doctor

**Input**: [Design documents](./)

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [cases](contracts/cases.md), [output](contracts/doctor-output.md)

**Tests**: The task demands a test that fails before the code.

**Rule for each code task**: Do not change the hook code or the suites of the hooks. The suites import `scripts/hook_doctor.py`, thus the current names in it must stay.

## Phase 1: Setup

- [X] T001 Run the four hook suites and `scripts/test_hook_doctor.py`. Record the number of passes and failures as the baseline for FR-018
- [X] T002 Do the research that the hook for code edits asks for. Record the sources in `specs/005-independent-hook-doctor/research.md`

## Phase 2: Foundational

**Goal**: A player can do each action of the cases, and a case has a result.

- [X] T003 Add tests that fail to `scripts/test_hook_doctor.py`: a case with an incorrect answer gives `FAIL` with the parts of [doctor-output.md](contracts/doctor-output.md) (FR-005). A quote that is not in the constitution gives `FAIL` (FR-002)
- [X] T004 Add the actions of the players to `scripts/hook_doctor.py`: load, partial read, edit, shell change, new session and a trace of events. Each player keeps its own list of format errors
- [X] T005 Add the decorator for a case, the homes and the function that plays the cases to `scripts/hook_doctor.py`. Check `Case.Quotes` as [data-model.md](data-model.md) defines. Add quotes to the current checks of the SAFE codes

## Phase 3: User Story 1 - The doctor finds a hook that does not obey the constitution (Priority: P1)

**Goal**: Independent cases for the four codes, for the three agents (FR-001 to FR-006).

**Independent Test**: `python -X utf8 scripts/test_hook_doctor.py`

- [X] T006 [US1] Add a test that fails to `scripts/test_hook_doctor.py`. It breaks each of the four codes in a copy, and the suites pass. The result is `FAIL` for that code and each agent (FR-012, SC-001)
- [X] T007 [US1] Write the cases of `GATE-ICM` and `GATE-STE` from [cases.md](contracts/cases.md) in `scripts/hook_doctor.py`. Write them before you read the decision code of the hooks
- [X] T008 [US1] Write the cases of `STOP-ICM-LOAD` and `STOP-STE` from [cases.md](contracts/cases.md) in `scripts/hook_doctor.py`. Obey the same rule
- [X] T009 [US1] Add `--case <name> <agent>` to `scripts/hook_doctor.py` with a test in `scripts/test_hook_doctor.py` (FR-006)
- [X] T010 [US1] Examine each failure of a case. Decide if the case or the hook is incorrect. Use only the constitution. Record the defects of the hooks for the final report

## Phase 4: User Story 2 - The owner sees which conditions have no case (Priority: P1)

**Goal**: Rules without a case and codes without a hook are visible (FR-004, FR-007 to FR-010).

**Independent Test**: Change a rule in a copy of the constitution and read the report.

- [X] T011 [US2] Add tests that fail to `scripts/test_hook_doctor.py`: a new rule is in the list. The four codes have no rule without a case (SC-002). The statuses `GAP`, `FAIL` and the end status obey [doctor-output.md](contracts/doctor-output.md). An old list of known gaps gives `FAIL`
- [X] T012 [US2] Add the function that reads the rules to `scripts/hook_doctor.py` ("Rule" in [data-model.md](data-model.md))
- [X] T013 [US2] Add the cases of the four codes without a hook, the status `GAP` and the end status 2 to `scripts/hook_doctor.py` ("Known gap" in [data-model.md](data-model.md)). Use the same status for the coverage test of the suites, but only if it names exactly these codes (FR-009)
- [X] T014 [US2] Add the smaller set of cases for the other codes to `scripts/hook_doctor.py` (FR-004)

## Phase 5: User Story 3 - The owner can repeat the proof that the cases find errors (Priority: P2)

**Goal**: `--prove` breaks the hooks and shows the result (FR-011).

**Independent Test**: `python -X utf8 scripts/hook_doctor.py --prove`

- [X] T015 [US3] Add tests that fail to `scripts/test_hook_doctor.py`: a break that no case finds gives `FAIL`, and a break that does not fit gives `FAIL`
- [X] T016 [US3] Read the decision code of the hooks. Add the list of breaks and `--prove` to `scripts/hook_doctor.py`. Check `Break.Old text` as [data-model.md](data-model.md) defines. Each condition of the four codes gets a break
- [X] T017 [US3] Run `--prove`. If no case finds a break, correct the case from the constitution (SC-003)

## Phase 6: User Story 4 - The owner sees what real sessions confirm (Priority: P2)

**Goal**: The simulated events agree with real events (FR-013 to FR-016).

**Independent Test**: Change a field name in a simulated event and run the doctor.

- [X] T018 [US4] Add tests that fail to `scripts/test_hook_doctor.py`: an unknown field gives `FAIL`, a type with no real record gives only information, and no data gives `SKIP`. The output has no text of a session
- [X] T019 [US4] Add the comparison to `scripts/hook_doctor.py` ("Type of event" in [data-model.md](data-model.md)). Use `load` and `records` of `scripts/hook_audit.py`
- [X] T020 [US4] Add the list of codes that never refused or reminded in a real session to `scripts/hook_doctor.py` (FR-015)

## Phase 7: Polish

- [X] T021 Measure the usual run (SC-004) and one case (SC-005). Make the run shorter if it is necessary
- [X] T022 Compare the real settings, state and log before and after a run (FR-017, SC-007)
- [X] T023 [P] Update the parts "Hook doctor" and "Log and audit" in `_shared/rule-hooks.md` (FR-019)
- [X] T024 Run the four hook suites again and compare them with the baseline (FR-018, SC-006)
- [X] T025 Do the steps of [quickstart.md](quickstart.md). Run `scripts/check-icm.ps1`
- [X] T026 Update `PROGRESS.md` and the row in `specs/CONTEXT.md`

## Phase 8: Git worktrees and other projects

**Goal**: The cases also apply "in this repo" to a worktree of this repo (FR-003). [R8](research.md) gives the decision.

- [X] T027 [US1] Add the cases for a worktree below `.claude/worktrees/` and for a worktree out of the repo folder to `scripts/hook_doctor.py`. Add the cases for a clone and a different project. The cases for the worktree must fail before the hook code is corrected
- [X] T028 [US3] After the correction of the hook code, add breaks for these cases to `BREAKS` in `scripts/hook_doctor.py`. Correct each entry that does not fit
- [X] T029 Run the full doctor, `--prove` and `scripts/test_hook_doctor.py` again. Update `PROGRESS.md`

## Dependencies

- Phase 2 is necessary for all stories.
- Story 1 is necessary for story 3, because the proof plays the cases. T006 needs one break for each of the four codes. T016 adds the others.
- Stories 2 and 4 need only phase 2.
- Most tasks change `scripts/hook_doctor.py`. Do them in sequence.

## Parallel example

T023 changes a different file. You can do it while T021 runs.

## Strategy

The first useful version is story 1. It finds defects in the hooks. Then add stories 2, 3 and 4.
