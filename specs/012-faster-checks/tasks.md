# Tasks: Faster hooks, doctor and tests, third round

**Input**: The documents in `specs/012-faster-checks/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md)

**Tests**: Necessary. The constitution needs a test that shows the error before the change.

**Rule**: `claude_hooks.py`, `rule_hooks.py` and `agy_hooks.py` are live. Prepare a change in a copy. Save it only when the copy passes the tests.

## Phase 1: Setup

- [X] T001 Measure the complete check, the real hooks, the document check and the start of a hook, and write the numbers in `specs/012-faster-checks/research.md`

## Phase 2: User Story 1 - The complete check ends sooner (P1)

**Goal**: The complete check takes 390 seconds or less with the same results.

**Independent Test**: Run the complete check and compare the time and the number of results.

- [X] T002 [US1] Write a failing test in `scripts/test_hook_doctor.py`: after a break, its folder is gone. This also applies to a break that does not fit and to a file that permits only reading
- [X] T003 [US1] Remove the folder of each break and the homes of the cases during the work in `scripts/hook_doctor.py`

## Phase 3: User Story 2 - A defect in a list or a document shows immediately (P1)

**Goal**: Such a defect shows in 15 seconds or less, and the long parts do not start.

**Independent Test**: Put a defect of each type into the lists and start the complete check.

- [X] T004 [US2] Write failing tests in `scripts/test_hook_doctor.py`: a rule without a case, a break that does not fit and a document with a defect. The run shows all of them and does not start the cases
- [X] T005 [US2] Examine these three items first in `main` of `scripts/hook_doctor.py`, and stop if one of them fails

## Phase 4: User Story 3 - A turn with a changed document ends sooner (P2)

**Goal**: The document check takes 2.5 seconds or less with the same text and the same findings.

**Independent Test**: Compare the output of the earlier and the new script for correct documents and for each type of defect.

- [X] T006 [P] [US3] Add a test in `scripts/test_icm_structure.py` for defects in more than one document. It compares the text of each defect and includes names with letters that are not ASCII
- [X] T007 [US3] Exclude the vendored folders in the Git command and start the checks at the same time in `scripts/check-icm.ps1`

## Phase 5: User Story 4 - Each hook starts sooner (P3)

**Goal**: The start takes 70 ms or less with equal answers.

**Independent Test**: Measure 30 starts of each version, and compare the answers on the recorded sessions.

- [X] T008 [P] [US4] Write a failing test in `scripts/test_rule_hooks.py`: the start of the hooks compiles no pattern of ours and does not load OpenSSL. All patterns are correct at the first use
- [X] T009 [US4] Add the class for late patterns and the small digest module to `scripts/rule_hooks.py`. Use the class in `scripts/claude_hooks.py`, `scripts/codex_hooks.py` and `scripts/agy_hooks.py`
- [X] T010 [US4] Compare the decisions, the messages and the log facts of the earlier and the new version on the recorded sessions

## Phase 6: User Story 5 - The owner decides about checks with little value (P3)

**Goal**: The owner gets a list with a measured gain and a risk for each method.

**Independent Test**: Each row of the list has a time, a risk and a recommendation.

- [X] T011 [US5] Measure each method and write the list in `specs/012-faster-checks/research.md`
- [X] T014 [US5] Apply method A after the approval of the owner. First write a failing test in `scripts/test_hook_doctor.py`, then change `breaks` in `scripts/hook_doctor.py`

## Phase 7: Polish

- [X] T012 Run all checks of `specs/012-faster-checks/quickstart.md`, and write the new times in `specs/012-faster-checks/research.md`
- [X] T013 Correct the numbers and the text about the complete check in `_shared/rule-hooks.md`. Then update `specs/CONTEXT.md` and `PROGRESS.md`

## Dependencies

The user stories are independent. T003 and T005 change `scripts/hook_doctor.py`, thus do them in sequence. In each phase, the test is before the code. Phase 7 comes after all of them.

## Parallel work

T006 and T008 change different files. All other tasks run in sequence, because a time measurement needs a computer without other work.

## Implementation strategy

User Story 1 and User Story 2 give the largest gain. Complete them first.
