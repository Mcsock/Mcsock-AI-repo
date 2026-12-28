# Tasks: Faster work on the hooks

**Input**: The documents in `specs/011-faster-hook-work/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md)

**Tests**: Necessary. The constitution needs a test that shows the error before the change.

**Rule**: `claude_hooks.py` and `rule_hooks.py` are live. Prepare a change in a copy. Save it only when the copy passes the tests.

## Phase 1: Setup

- [X] T001 Measure the checks, the program starts and the recorded sessions, and write the numbers in `specs/011-faster-hook-work/research.md`

## Phase 2: User Story 1 - Check only the changed rule (P1)

**Goal**: One command examines one rule in less than 60 seconds.

**Independent Test**: Run `--only` for one rule and compare the selection with the full lists.

- [X] T002 [US1] Write failing tests in `scripts/test_hook_doctor.py` for `--only`. They cover the selected checks, a longer name with the same start, a wrong name, and the message about the full run
- [X] T003 [US1] Add `--only` to `scripts/hook_doctor.py`, with open programs and a selection by the code of the rule

## Phase 3: User Story 2 - One complete check at the end (P1)

**Goal**: One command does each check one time in less than 7 minutes.

**Independent Test**: Compare the numbers of cases, tests and breaks with the earlier commands.

- [X] T004 [US2] Write failing tests in `scripts/test_hook_doctor.py` for the run without an option. It does all parts. Only its cases start real programs. A failure in one part does not stop the other parts
- [X] T005 [US2] Change `main`, `suites` and `prove` in `scripts/hook_doctor.py`: add the breaks, `test_agent_doctor.py`, `test_icm_structure.py` and `check-icm.ps1` to the run without an option
- [X] T006 [US2] Use an open program for the installation of a sample home in the fast parts of `scripts/hook_doctor.py`

## Phase 4: User Story 3 - Fewer Git starts (P2)

**Goal**: The same answers with fewer Git starts.

**Independent Test**: Count the Git starts for the same events, and compare the answers on the recorded sessions.

- [X] T007 [US3] Turn off the maintenance of Git in the sample projects in `scripts/hook_doctor.py`
- [X] T008 [US3] Write a failing test in `scripts/test_claude_hooks.py` for the number of Git questions at the end of a turn. A run asks for `log` and `diff` one time. One `cat-file` reads the code, the documents and the structure files. The three agents use this test
- [X] T009 [US3] Write a failing test in `scripts/test_claude_hooks.py`: after the load of the skill, an edit of a document starts no Git
- [X] T010 [US3] Change `changed_code`, `committed` and `structure_files` in `scripts/rule_hooks.py`, and `skills_for` and `open_problems` in `scripts/claude_hooks.py`. Correct the breaks in `scripts/hook_doctor.py` that no longer fit
- [X] T011 [US3] Compare the decisions, the messages and the log facts of the earlier and the new version on the recorded sessions

## Phase 5: Polish

- [X] T012 Install the Codex copy one time with `scripts/codex_hooks.py`, and tell the owner to approve it in `/hooks`
- [X] T013 Run all checks of `specs/011-faster-hook-work/quickstart.md`, and write the new times and counts in `specs/011-faster-hook-work/research.md`
- [X] T014 Correct the commands and numbers in `_shared/rule-hooks.md`, `_shared/codex-hooks.md`, `_shared/agy-hooks.md`, `scripts/CONTEXT.md` and `AGENTS.md`. Then update `specs/CONTEXT.md`, `todo.md` and `PROGRESS.md`

## Dependencies

The user stories are independent, but the three change `scripts/hook_doctor.py`. Thus do them in sequence. In each phase, the test is before the code. Phase 5 comes after all of them.

## Implementation strategy

User Story 1 alone removes the repeated long waits during a change. Complete it first. Then use it for the work on User Story 2 and User Story 3.

## Phase 6: Convergence

- [X] T015 Do not keep the list of commits in `scripts/rule_hooks.py` when `git log` or `git diff` failed. Write the failing test first in `scripts/test_rule_hooks.py`. The three agents share this code. Then install the Codex copy again per FR-007 (contradicts)
- [X] T016 Decide if 401 to 427 seconds is sufficient for the complete check, or remove work from it in `scripts/hook_doctor.py`. The owner decides this per SC-003 (partial). The owner accepted the time on 2026-12-28
- [X] T017 Keep the row of a failed install in the function `only` of `scripts/hook_doctor.py`. Now `--only LIVE-MATCH` hides it and exits 0 per US1/AC2 (contradicts)
- [X] T018 Remove `MCSOCK_DOCTOR_FAST` from the environment at the start of `main` in `scripts/hook_doctor.py`. A value from the shell makes the cases use open programs per FR-006 (partial)
- [X] T019 Make `--only` in `scripts/hook_doctor.py` also select a test with two rules in its name, and the tests `test_named_*` per FR-002 (partial)
- [X] T020 Compare only the new log rows in the second loop of `test_stop_ste_asks_git_each_question_once` in `scripts/test_claude_hooks.py` per US3/AC1 (partial)
- [X] T021 In `breaks` of `scripts/hook_doctor.py`, do not count a failed install as a found break. In `run_program`, make sure that tests ran per FR-005 (partial)
