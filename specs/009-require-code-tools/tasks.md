# Tasks: Require the code tools

**Input**: The documents in `specs/009-require-code-tools/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/hook-decisions.md](contracts/hook-decisions.md)

**Tests**: Necessary. The constitution needs a test that shows the error before the change.

**Rule**: `claude_hooks.py`, `rule_hooks.py`, `codex_hooks.py` and `agy_hooks.py` are live for Claude Code and Antigravity. Prepare a change in a copy. Save it only when the copy passes the tests.

## Phase 1: Setup

- [X] T001 Save the number of `pyright` errors in `scripts/` and the results of the four hook test files as a baseline in the scratch folder

## Phase 2: Foundational

- [X] T002 In `scripts/hook_doctor.py`, remove the folders with the real tools from the `PATH` of each `Box`. Add a function that puts false tools and a plugin with a language server in a home folder. All existing tests must pass
- [X] T003 Write failing tests in `scripts/test_rule_hooks.py` for the small functions. They find the language of a file, a run of a tool and a run that did not start. They also find the words of a change and the types that `ast-grep` cannot read
- [X] T004 Add these functions to `scripts/rule_hooks.py` (`data-model.md`, `Language.Name`, `Language.Types` and `Language.Server`)

## Phase 3: User Story 1 - The agent knows the code before it edits (P1)

**Goal**: GATE-LANGUAGE refuses an edit before a use of the tool.

**Independent Test**: Send an edit of a Python file with and without a use.

- [X] T005 [US1] Write a failing test for GATE-LANGUAGE in `scripts/test_claude_hooks.py`. The Codex and Antigravity suites run it too
- [X] T006 [US1] Add the step to `gate`, `step_done` and `reason` in `scripts/claude_hooks.py` (`data-model.md`, `Tool state.State`)
- [X] T007 [US1] Record each run of a tool in `after` of `scripts/codex_hooks.py`, and connect it in `adopt`
- [X] T008 [US1] Add one line about the tools to the start text in `scripts/claude_hooks.py`

## Phase 4: User Story 2 - Correct work continues (P1)

**Goal**: No refusal without a way to continue.

**Independent Test**: Send the edits of the contract that must pass.

- [X] T009 [US2] Write failing tests in `scripts/test_claude_hooks.py` for a missing tool, a tool that does not start and a failed call of `LSP`. Add tests for a new file, a deletion, an upstream file and a temporary file. Add one for a type without a tool
- [X] T010 [US2] Add the absent state and its message to `scripts/claude_hooks.py` (`data-model.md`, `Tool state.State`)
- [X] T011 [US2] Write a failing test in `scripts/test_agy_hooks.py` for a run that Claude started. Then add the difference to `scripts/agy_hooks.py`

## Phase 5: User Story 3 - Code from a shell command is also seen (P2)

**Goal**: STOP-LANGUAGE reminds one time.

**Independent Test**: Change a Python file with a shell command and end the turn.

- [X] T012 [US3] Write a failing test for STOP-LANGUAGE in `scripts/test_claude_hooks.py` with the rows of the contract
- [X] T013 [US3] Add the item `language` to `open_problems` in `scripts/claude_hooks.py`

## Phase 6: User Story 4 - One tool for the same change in many places (P2)

**Goal**: GATE-PATTERN refuses the third place.

**Independent Test**: Send the same change three times, with and without a run of `ast-grep`.

- [X] T014 [US4] Write a failing test for GATE-PATTERN in `scripts/test_claude_hooks.py`, and one for a patch with three places in `scripts/test_codex_hooks.py`
- [X] T015 [US4] Divide a patch into its changes in `edits` of `scripts/codex_hooks.py`
- [X] T016 [US4] Add the record and the step to `scripts/claude_hooks.py` (`data-model.md`, `Record of a change.Change` and `Record of a change.Place`)

## Phase 7: Doctor

- [X] T017 Add cases for each rule of the three codes to `scripts/hook_doctor.py`, with quotes from the constitution
- [X] T018 Add one break for each behavior to `BREAKS`, and the three codes to `KINDS`, in `scripts/hook_doctor.py`

## Phase 8: Polish

- [X] T019 Play all real edits and turns of the session files again with the new code. Examine each new refusal and reminder by hand. Write the numbers in `specs/009-require-code-tools/research.md`
- [X] T020 Call `LSP` one time on each changed file. Run `pyright` and compare with the baseline
- [X] T021 Do the real session of the [quickstart](quickstart.md)
- [X] T022 Update `_shared/rule-hooks.md`, `_shared/codex-hooks.md`, `_shared/agy-hooks.md`, `specs/CONTEXT.md`, `todo.md` and `PROGRESS.md`
- [X] T023 Install the copy for Codex one time with `scripts/codex_hooks.py`. Make sure that the hooks of Claude Code and Antigravity are the same as the source
- [X] T024 Run all hook test files, `--prove`, the doctor and `scripts/check-icm.ps1`

## Dependencies

- Phase 2 comes before all stories.
- US1 comes first. US2 and US3 use its functions. US4 uses only the functions of phase 2 and the absent state of US2.
- In each story, the test comes before the code.
- Phase 8 comes after all stories. T023 needs the final code.

## Parallel work

The hook test files can run at the same time. The doctor measures time, thus it runs alone.

## Strategy

The smallest useful result is US1 and US2 together. US1 alone can stop correct work.
