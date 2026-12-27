# Tasks: Complete the Claude Code hook

**Input**: [Design documents](./)

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Necessary. The constitution asks for a test or a doctor scenario that shows the error before the code changes.

**Organization**: By user story. US2 comes before US1, so that the next steps get no wrong reminders.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel, different files
- **[Story]**: user story in spec.md

## Phase 1: Setup

- [X] T001 Run the full doctor before the change. Write the number of passed items in `PROGRESS.md` for a comparison

## Phase 2: Foundational

**Purpose**: The constitution must change before the code

- [X] T002 Change `.specify/memory/constitution.md` to 2.0.0: GATE-SPEC, GATE-COMPACT, GATE-DESIGN, PROOF-TEST, STOP-HIDDEN, STOP-DOCTOR, LIVE-MATCH, LIVE-TRUST, the new codes GATE-ONCE and PASS-RUN, and the exception table

**Checkpoint**: The doctor reports exactly the two new codes without a scenario

## Phase 3: User Story 2 - The end of the turn reminds only about work for Claude (P1)

**Goal**: No wrong reminders because of the Codex sync, parallel tests or comments from a tool

**Independent Test**: If the doctor has only `WAIT`, it ends with exit code 0 and `Stop` does not remind

- [X] T003 [US2] Write a failing test in `scripts/test_hook_doctor.py`. `WAIT` does not cause exit code 1, but `FAIL` does. A different installation of Claude or agy is still `FAIL`
- [X] T004 [US2] Add the state `WAIT` in `scripts/hook_doctor.py`. Use "Result of a doctor item" in data-model.md and contracts/hook-and-doctor.md
- [X] T005 [US2] Write failing tests for parallel tests (variable, label, missing suite, one failed suite) in `scripts/test_rule_hooks.py`
- [X] T006 [US2] Accept parallel tests in `scripts/rule_hooks.py`. Use "Result of a test run" in data-model.md
- [X] T007 [US2] Write a failing test for files from a setup tool in `scripts/test_rule_hooks.py`. Include a later edit by Claude
- [X] T008 [US2] Ignore comments in `scripts/rule_hooks.py`. Use "Generated file" in data-model.md
- [X] T009 [US2] Add these cases to the scenarios `proof_test` and `stop_hidden` in `scripts/hook_doctor.py`

## Phase 4: User Story 1 - No wrong refusal of permitted work (P1)

**Goal**: A test run does not need graphify. A string with slide code does not need the design guide

**Independent Test**: Play the 3 wrongly refused commands from the log. All 3 pass, and the commands that must be refused are still refused

- [X] T010 [US1] Write failing tests for a file name in the script, on the start line and in another part of the command in `scripts/test_rule_hooks.py`
- [X] T011 [US1] Search for names only in the script and on its start line in `scripts/rule_hooks.py`. Use "Write target of a command" in data-model.md
- [X] T012 [US1] Write failing tests in `scripts/test_rule_hooks.py` for slide code in a string, a real run, a write to a file and the image reminder
- [X] T013 [US1] Remove the string content for the design detection in `scripts/rule_hooks.py`
- [X] T014 [US1] Add the scenario `pass_run` and the string case to `gate_design` and `stop_look` in `scripts/hook_doctor.py`

## Phase 5: User Story 3 - One refusal names all missing steps (P2)

**Goal**: Research for a new request is in the same list as the other steps

**Independent Test**: If the skills and the research for a new request are missing, there is only one refusal

- [X] T015 [US3] Write a failing test in `scripts/test_rule_hooks.py`
- [X] T016 [US3] Combine the refusal in `scripts/rule_hooks.py`. Use contracts/hook-and-doctor.md
- [X] T017 [US3] Add the scenario `gate_once` in `scripts/hook_doctor.py`

## Phase 6: User Story 6 - Claude knows the requirements and the open work (P2)

**Goal**: Read `spec.md` and `tasks.md`. Read them again after compaction

**Independent Test**: Read one file at a time. The edit passes only after each file that exists is read

- [X] T018 [US6] Write failing tests in `scripts/test_rule_hooks.py`: one file, the two files, no `tasks.md`, after compaction, only `plan.md`, only a speckit command
- [X] T019 [US6] Make each file a separate step in `scripts/rule_hooks.py`. Use "Missing step" in data-model.md
- [X] T020 [US6] Change the scenarios `gate_spec`, `gate_compact` and `stop_tasks` in `scripts/hook_doctor.py`

## Phase 7: User Story 4 - Evidence from a real Claude session (P2)

**Goal**: A real log for the four main results in FR-010

**Independent Test**: `scripts/hook_audit.py` reports no missing log and no failed hook for the sample session

- [X] T021 [US4] The owner agrees. Then run the sample session from section 3 of `specs/001-complete-claude-hook/quickstart.md`
- [X] T022 [US4] Write in `specs/001-complete-claude-hook/evidence.md` which codes are in the real log, which are not, and why

## Phase 8: User Story 5 - Ready for the sync to Codex and agy (P3)

**Goal**: A list of the changed behavior and the status of each agent

**Independent Test**: The list agrees with the doctor result

- [X] T023 [US5] Write `specs/001-complete-claude-hook/sync.md`

## Phase 9: Polish

- [X] T024 Break each new behavior in `scripts/test_hook_doctor.py`. The doctor must find it
- [X] T025 [P] Update `_shared/rule-hooks.md` and `_shared/agy-hooks.md`
- [X] T026 Play the real commands from the log. Measure the time for SC-006 and write it in `PROGRESS.md`
- [X] T027 Run `python -X utf8 scripts/hook_doctor.py` and `scripts/check-icm.ps1`. Read the full diff

## Dependencies & Execution Order

- T001 → T002 → the user stories.
- US2 is before US1, as plan.md says. US3 and US6 change `refusal` in `scripts/rule_hooks.py`, thus do them in sequence.
- US4 needs US1, US2, US3 and US6. US5 needs the full list of changed behavior.
- In each story: the failing test first, then the code.

### Parallel Opportunities

- Most tasks change `scripts/rule_hooks.py`, thus do them in sequence. T025 can run in parallel with T024.
- The four test suites can run in parallel.

## Implementation Strategy

- **MVP**: US2 and US1, because they remove each wrong refusal and reminder in the log.
- After each story, run all tests of the three agents to keep FR-013.
