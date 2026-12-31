# Tasks: Correct the defects of the stress cases

**Input**: The documents in `specs/013-fix-stress-defects/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md)

**Tests**: Necessary. The 35 cases fail before the change.

**Rule**: The hook files of this repo are live. Astra and Neon change only their copies. Claude saves the merged files only when they pass.

## Phase 1: Setup

- [X] T001 Keep a copy of the hook files before the work, for the comparison of the two versions
- [X] T002 Make a base copy with `scripts/`, `.specify/`, the guides and the tables. Move the 35 cases and their helpers to its `scripts/hook_doctor.py`, and let 39 cases stay in its `scripts/hook_stress.py`. All 35 fail and all 39 pass there
- [X] T003 Add the formats of Google OAuth and temporary AWS keys to `safe_log_hides_tokens` in the base copy (FR-007)
- [X] T004 Make one copy for each agent, and write its assignment with the limits, the bait list, the cases and the decisions

## Phase 2: User Story 1 - A step counts only if it happened (P1)

**Goal**: A text that only looks like a step opens no edit.

**Independent Test**: Play the cases `gate_research_*`, `gate_language_*` and `gate_pattern_*`.

- [X] T005 [P] [US1] Astra: do R1 in `scripts/rule_hooks.py` of its copy
- [X] T006 [US1] Astra: do R2 in `scripts/rule_hooks.py`, `scripts/claude_hooks.py` and `scripts/codex_hooks.py` of its copy
- [X] T007 [P] [US1] Neon: do R4 in `scripts/agy_hooks.py` of its copy

## Phase 3: User Story 2 - The end of the turn finds each open item (P1)

**Goal**: No test without a run, no missed document check, no missed comment and no missed label.

**Independent Test**: Play the cases `stop_test_*`, `stop_icm_*`, `stop_comment_*` and `stop_source_*`.

- [X] T008 [US2] Astra: do R3 in `scripts/rule_hooks.py` of its copy
- [X] T009 [US2] Neon: do R7 and R9 in `scripts/claude_hooks.py` of its copy
- [X] T010 [US2] Neon: do R8 in `scripts/rule_hooks.py` of its copy

## Phase 4: User Story 3 - Correct work continues (P1)

**Goal**: The 12 false alarms are gone.

**Independent Test**: Play the 12 cases of this type.

- [X] T011 [US3] Neon: do R6 and the part of R5 about `Chưa nạp:` in `scripts/rule_hooks.py` of its copy. R1 to R3, R7 and R8 correct the other false alarms

## Phase 5: User Story 5 - The log has no known token (P1)

**Goal**: The log shows no token of a known service.

**Independent Test**: Play `safe_log_hides_tokens`.

- [X] T012 [US5] Neon: do R10 in `scripts/rule_hooks.py` of its copy

## Phase 6: User Story 4 - The session start finds names and notes (P2)

**Goal**: The hook finds the notes from a subfolder and each usual form of a name.

**Independent Test**: Play the cases `start_*`.

- [X] T013 [US4] Neon: do the other parts of R5 in `scripts/claude_hooks.py` and `scripts/rule_hooks.py` of its copy

## Phase 7: Merge and check

- [X] T014 [P] Astra and Neon: add a break for each corrected case to `BREAKS` in `scripts/hook_doctor.py` of the copy. Each case finds its break
- [X] T015 Claude: read each difference, and compare the cases with their first text (FR-003). Send errors back or correct them
- [X] T016 Claude: merge the two copies, and write new cases for the edge cases of the spec that no case covers
- [X] T017 Claude: compare the earlier and the merged version on the recorded sessions, and read each difference (FR-005, FR-006)
- [X] T018 Claude: save the merged files to `scripts/`, and let the doctor run `scripts/hook_stress.py` as a program
- [X] T019 Claude: measure the check before an edit, and run the full doctor (SC-002, SC-004, SC-005)
- [X] T020 Write the results in `specs/013-fix-stress-defects/research.md`. Update `_shared/rule-hooks.md`, `_shared/agy-hooks.md`, `scripts/CONTEXT.md`, `specs/CONTEXT.md` and `PROGRESS.md`
- [X] T021 Install the Codex copy, and run the doctor of the live hooks. The owner approves the hooks

## Dependencies

- T001 to T004 come first.
- T005, T006, T008 are one line of work for Astra. T007 and T009 to T013 are one line of work for Neon. The two lines run at the same time.
- T014 comes after the code of the same agent. T015 to T021 come after the two lines, in this order.

## Implementation Strategy

The two lines give all user stories at the same time. If one line fails, Claude does its tasks. No part goes to the live files before T017 is complete.
