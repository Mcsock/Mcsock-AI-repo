# Tasks: Faster hooks

**Input**: The documents in `specs/010-faster-hooks/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md)

**Tests**: Necessary. The constitution needs a test that shows the error before the change.

**Rule**: `claude_hooks.py` and `rule_hooks.py` are live. Prepare a change in a copy. Save it only when the copy passes the tests.

## Phase 1: Setup

- [X] T001 Measure the hooks, the check of the repo, the doctor and the log report before a change, and write the numbers in `specs/010-faster-hooks/research.md`

## Phase 2: User Story 1 - The end of a turn is faster (P1)

**Goal**: The check of the repo takes less time and finds the same defects.

**Independent Test**: Run the check with a vendored folder, a new document and a broken link.

- [X] T002 [US1] Write failing tests in `scripts/test_icm_structure.py`. The links check must not open a folder that it ignores, and it must report the same lines as `_tools/links.py`
- [X] T003 [US1] Add `scripts/icm_links.py` and use it in `scripts/check-icm.ps1`
- [X] T004 [US1] Write a test in `scripts/test_icm_structure.py` for the list of documents. It has a new file, a name with a space, a deleted file and an ignored file. Then change the list in `scripts/check-icm.ps1`

## Phase 3: User Story 2 - The first edit is faster in a long session (P1)

**Goal**: One read of a record in each run.

**Independent Test**: Count the reads for one edit. Add a line to the record and look again.

- [X] T005 [US2] Write failing tests in `scripts/test_rule_hooks.py`. They need one read for two searches and a new read after a new line. Failed calls must reach only the rules that count them
- [X] T006 [US2] Add the single read to `scripts/rule_hooks.py`, and use it in `finished_calls` in `transcript` of `scripts/codex_hooks.py` and in `replies` of `scripts/agy_hooks.py`
- [X] T007 [US2] Search for each named file one time in `scripts/claude_hooks.py`, and load `shutil` and `subprocess` only when a run needs them
- [X] T008 [US2] Compare the decisions, the messages and the log facts of the earlier and the new version on the recorded sessions

## Phase 4: User Story 3 - The doctor and the log report are faster (P2)

**Goal**: The same cases, tests and text in less time.

**Independent Test**: Compare the number of results and the text before and after.

- [X] T009 [US3] Write failing tests in `scripts/test_hook_doctor.py`. Two projects with the same files start Git one time, have the same commit and do not share a change
- [X] T010 [US3] Keep the Git data of a sample project in memory in `scripts/hook_doctor.py`, and delete the sample projects in parallel
- [X] T015 [US3] Write failing tests in `scripts/test_hook_doctor.py` for the fast mode: the same answer as a real start for the three agents. Add tests for no data of an earlier event, a hook that fails and a hook that does not stop
- [X] T016 [US3] Add the option `--fast` to `scripts/hook_doctor.py`
- [X] T011 [US3] Find each project one time in `scripts/hook_audit.py`, and compare the text of the report with the earlier version

## Phase 5: Polish

- [X] T012 [P] Update `_shared/rule-hooks.md`, `scripts/CONTEXT.md`, `specs/CONTEXT.md`, `todo.md` and `PROGRESS.md`
- [X] T013 Install the Codex and Antigravity copies one time with `scripts/codex_hooks.py` and `scripts/agy_hooks.py`
- [X] T014 Run all checks of `specs/010-faster-hooks/quickstart.md`, and write the new times in `specs/010-faster-hooks/research.md`

## Dependencies

The user stories are independent. Phase 5 comes after all of them. T002 is before T003, T005 is before T006, and T009 is before T010.

## Implementation strategy

User Story 1 alone removes the longest wait. Complete it first, then User Story 2 and User Story 3.

## Phase 6: Convergence

- [ ] T017 Get the decision of the owner about the time of `--fast` in `scripts/hook_doctor.py` per SC-007 (partial). It takes 67% of the time of the full run. The owner can accept this, or ask for fewer Git starts
