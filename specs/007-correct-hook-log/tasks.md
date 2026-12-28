# Tasks: Correct the hook log and its audit

**Input**: The documents in `specs/007-correct-hook-log/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/log-and-audit.md](contracts/log-and-audit.md)

**Tests**: Necessary. The constitution needs a test that shows the error before the change.

**Rule**: `claude_hooks.py` and `rule_hooks.py` are live. Save only a state that works.

## Phase 1: Setup

- [X] T001 Save the output of `scripts/hook_audit.py 60`, the result of the doctor cases and the number of `pyright` errors as a baseline in the scratch folder

## Phase 2: Foundational

- [X] T002 Change SAFE-LOG in `.specify/memory/constitution.md`: a failed log write MUST tell the user one time for each session. Set version 9.0.0 (the owner approved it)
- [X] T003 Add the row of feature 007 to `specs/CONTEXT.md` (the owner approved it)

## Phase 3: User Story 1 - Each missing step has its correct count (P1)

**Goal**: The log and the audit show each missing step.

**Independent Test**: Give the audit a log with the four formats of research R2. Compare the counts.

- [X] T004 [US1] Write failing tests in `scripts/test_rule_hooks.py` for the four formats of a refusal, the project line and the research line of the audit
- [X] T005 [US1] Write a failing test in `scripts/test_hook_doctor.py`: refusals and reminders of the older hook set do not count as seen
- [X] T006 [US1] Change the tests in `scripts/test_claude_hooks.py` that read `rule`, so that they need `missing` and no `rule`. The three agents run them
- [X] T007 [US1] Add `steps` to `scripts/hook_audit.py` and use it in `outcomes` and `main` (`data-model.md`, `Refusal.missing` and `Refusal.rule`)
- [X] T008 [US1] Use `steps` in `unseen` of `scripts/hook_doctor.py`, and ignore reminders without `files`
- [X] T009 [US1] Write only `missing` in `gate` of `scripts/claude_hooks.py` (`data-model.md`, `Refusal.missing`)

## Phase 4: User Story 2 - A loop in the audit is a real loop (P1)

**Goal**: LOOP shows each real loop and no false one.

**Independent Test**: Give `suspects` the sequences of the spec.

- [X] T010 [US2] Write failing tests in `scripts/test_rule_hooks.py` for the four scenarios of the story
- [X] T011 [US2] Count each step separately in `suspects` of `scripts/hook_audit.py` (`data-model.md`, Step sequence)

## Phase 5: User Story 3 - The owner sees that the log has a gap (P2)

**Goal**: One message for each session after a failed write.

**Independent Test**: Put a file where the log folder must be. Play a session of each agent.

- [X] T012 [US3] Add the case `safe_log_failed_write` for the three agents and one break to `scripts/hook_doctor.py`. The case must fail now
- [X] T013 [US3] Write failing tests in `scripts/test_rule_hooks.py`: the message merges with a different message and has no secret. It shows again if the mark fails, and it shows if only the end line fails
- [X] T014 [US3] Keep the error in `logged` and add the message in `answer` of `scripts/rule_hooks.py`

## Phase 6: User Story 4 - The audit finds a session or a turn without its hooks (P2)

**Goal**: NOSTART and the new case of NOSTOP.

**Independent Test**: Make session files and a log with one gap of each type.

- [X] T015 [US4] Write failing tests in `scripts/test_rule_hooks.py` for NOSTART: no line, lines without a start, an older session, a subagent, an agent without a log
- [X] T016 [US4] Write failing tests in `scripts/test_rule_hooks.py` for NOSTOP. The cases are a later request, one hour, an active request and no session file. Two more cases are an interruption in Claude Code and in Codex, and a filter for one project
- [X] T017 [US4] Give the start of each session in the three `*_edits` functions of `scripts/hook_audit.py` (`data-model.md`, `Session.Start`). Report NOSTART in `unlogged`
- [X] T018 [US4] Report a request without Stop in `suspects`, and apply the project filter to its result in `main` of `scripts/hook_audit.py`

## Phase 7: User Story 5 - The audit reads the folder that the agent uses (P3)

**Goal**: The audit reads moved folders and the usual folders.

**Independent Test**: Put a session file in a moved folder. Run the audit with the variable.

- [X] T019 [US5] Write a failing test in `scripts/test_rule_hooks.py` for the two variables, with sessions in the two folders and with the same folder
- [X] T020 [US5] Read the two folders in `claude_edits` and `codex_edits` of `scripts/hook_audit.py`

## Phase 8: Polish

- [X] T021 Compare the output of the audit on the real log with the baseline and with the log files by hand. Measure the time that one log call takes (SC-006). Record the results in `specs/007-correct-hook-log/research.md`
- [X] T022 Change "Log and audit" and "Limits" in `_shared/rule-hooks.md` (FR-013)
- [X] T023 Run `pyright` on `scripts/` and the `LSP` tool on each changed script. There must be no new error
- [X] T024 Install the hooks of Codex one time with `scripts/codex_hooks.py install`. Make sure that the installed hooks of the three agents are the same as the repo
- [X] T025 Run `scripts/hook_doctor.py`, then `--prove`, `scripts/check-icm.ps1`, `scripts/test_agent_doctor.py`, `scripts/test_icm_structure.py` and `scripts/agent-doctor.ps1 -Check`
- [X] T026 Remove the section about the hook log from `todo.md` and write the result in `PROGRESS.md`

## Dependencies

- T002 is before T012, because a case quotes the constitution.
- Story 2 needs `steps` from T007. The other stories do not need each other.
- T021 to T026 are after all stories.
- Most tasks change the same two files. Thus one agent does them in sequence, and no task has the mark `[P]`.

## Implementation strategy

Stories 1 and 2 are the smallest useful result. They correct the numbers for the review on 2027-01-03. Then do stories 3, 4 and 5 in this order. Run the tests after each story.
