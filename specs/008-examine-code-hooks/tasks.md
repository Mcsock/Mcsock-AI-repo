# Tasks: Examine the hooks for code work

**Input**: The documents in `specs/008-examine-code-hooks/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/hook-decisions.md](contracts/hook-decisions.md)

**Tests**: Necessary. The constitution needs a test that shows the error before the change.

**Rule**: `claude_hooks.py` and `rule_hooks.py` are live. Save only a state that works.

## Phase 1: Setup

- [X] T001 Save the number of `pyright` errors in `scripts/` and the results of the four hook test files as a baseline in the scratch folder

## Phase 2: Foundational

- [X] T002 Add the row of feature 008 to `specs/CONTEXT.md` (the owner approved it)

## Phase 3: User Story 1 - Each code has a result with evidence (P1)

**Goal**: The owner sees the result for each code and each agent.

**Independent Test**: Read the table in research R1.

- [X] T003 [US1] Compare the constitution, the hook code and the real sessions for the six codes, and write the table in `specs/008-examine-code-hooks/research.md`

## Phase 4: User Story 2 - Only real research opens the edit of code (P1)

**Goal**: D1 and D2 are corrected.

**Independent Test**: Give `looked_up` the calls of the contract.

- [X] T004 [US2] Write a failing test in `scripts/test_rule_hooks.py` with all rows of the table "Research" in `contracts/hook-decisions.md`
- [X] T005 [US2] Add a read of a routing file and a write through a variable to the case `gate_research_none` in `scripts/hook_doctor.py`. It runs for the three agents (FR-011) and must fail now
- [X] T006 [US2] Correct `reference` and `looked_up` in `scripts/claude_hooks.py` (`data-model.md`, `Lookup.Known value`, `Lookup.Shown path` and `Lookup.Result`)
- [X] T007 [US2] Add one break for each correction to `BREAKS` in `scripts/hook_doctor.py`
- [X] T008 [US2] Play all completed calls of the real session files again, and examine by hand each call that no longer counts. Write the numbers in `specs/008-examine-code-hooks/research.md`

## Phase 5: User Story 3 - A passed test is seen as passed (P2)

**Goal**: D3 and D4 are corrected.

**Independent Test**: Give `test_result` the output of the two real commands.

- [X] T009 [US3] Write failing tests in `scripts/test_rule_hooks.py` for the table "Test run" of the contract. One test reads the last line of `scripts/check-icm.ps1`, so that a new text there breaks the test
- [X] T010 [US3] Correct `TEST_FAILED` and `test_result` in `scripts/rule_hooks.py` (`data-model.md`, `Test run.Passes` and `Test run.Failure`)
- [X] T011 [US3] Play all real test runs again. Only wrong results can change. Write the numbers in `specs/008-examine-code-hooks/research.md`

## Phase 6: User Story 4 - A refusal tells the correct next step (P3)

**Goal**: The agent knows why its line did not count.

**Independent Test**: Read the refusal.

- [X] T012 [US4] Add the two sentences of the contract to the expected refusal in `scripts/test_claude_hooks.py`. The test must fail now
- [X] T013 [US4] Add the two sentences of the contract to `STEPS_BEFORE` in `scripts/claude_hooks.py`

## Phase 7: User Story 5 - A change of punctuation in a document is seen (P3)

**Goal**: D5 is corrected.

**Independent Test**: Compare two texts that are different only in punctuation.

- [X] T014 [US5] Add two punctuation cases to `test_what_adds_text` in `scripts/test_rule_hooks.py`. The test must fail now
- [X] T015 [US5] Give the first pattern the name `PIECE` in `scripts/rule_hooks.py` and use it in `words`

## Phase 8: Polish

- [X] T016 Call `LSP` one time on each changed file. Run `pyright` and compare with the baseline
- [X] T017 Run the hook test files and the doctor. Install the hooks for Codex one time with `scripts/codex_hooks.py`
- [X] T018 Update `_shared/rule-hooks.md`, `_shared/codex-hooks.md`, `todo.md` and `PROGRESS.md`
- [X] T019 Run all checks of the [quickstart](quickstart.md), `scripts/check-icm.ps1`, `scripts/test_agent_doctor.py`, `scripts/test_icm_structure.py` and `scripts/agent-doctor.ps1 -Check`

## Dependencies

- Phase 1 comes first. T002 and T003 need no other task.
- US2, US3, US4 and US5 are independent, but they use the same files. Do them in sequence.
- In each story, the test comes before the code.
- Phase 8 comes after all stories. T017 needs the final code.

## Parallel work

The hook test files can run at the same time. The doctor measures time, thus it runs alone.

## Strategy

The smallest useful result is US1 and US2: the evidence, and a GATE-RESEARCH that does not accept false research. Then add US3, US4 and US5.
