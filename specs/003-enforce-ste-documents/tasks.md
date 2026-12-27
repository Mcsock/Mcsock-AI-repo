---
description: "Tasks for GATE-STE and STOP-STE"
---

# Tasks: Load asd-ste100 before a document edit

**Input**: [Design documents](./)

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts](contracts/hook-output.md)

**Tests**: The constitution needs a test that fails before each change to hook code.

**Rule for each code task**: `scripts/claude_hooks.py` and `scripts/rule_hooks.py` are live in each open Claude session. Save only a state that works. Run the tests of the file after each edit.

## Phase 1: Setup

- [X] T001 Make sure that no other session edits `scripts/claude_hooks.py` or `scripts/test_claude_hooks.py`. Record the current result of the test suites as the baseline
- [X] T002 Add test helpers to the `Player` classes in `scripts/test_claude_hooks.py`, `scripts/test_codex_hooks.py` and `scripts/test_agy_hooks.py`. The helpers load the skill, read a part of it and replace text in a file

## Phase 2: Foundational

- [X] T003 Add unit tests that fail for the document filter, the text comparison and the Vietnamese check to `scripts/test_rule_hooks.py`. Include the comparison of the folder pattern with `scripts/check-icm.ps1` (research R2, R5, R8)
- [X] T004 Add the document filter, the text comparison and the Vietnamese check to `scripts/rule_hooks.py`

## Phase 3: User Story 1 - The agent loads the skill before it edits a document (Priority: P1)

**Goal**: The hook refuses a document edit until the session loads the skill (FR-001 to FR-003, FR-012).

**Independent Test**: `python -X utf8 scripts/test_claude_hooks.py -k gate_ste`, and the same for Codex and Antigravity.

- [X] T005 [US1] Add the scenarios `test_gate_ste*` for story 1 to `scripts/test_claude_hooks.py`. Add the patch with code and a document to `scripts/test_codex_hooks.py`. Include a failed load, an unreadable transcript, a later request and the `/` command of the owner. See them fail
- [X] T006 [US1] Change `pre` in `scripts/claude_hooks.py` to a gate that collects all missing steps of all files. Write `missing` and `rule` as "New fields in the log" in `data-model.md` defines
- [X] T007 [US1] Add the load check for Claude Code to `scripts/claude_hooks.py` (`Load` in `data-model.md`)
- [X] T008 [US1] Read the old and new text of each file of a patch in `scripts/codex_hooks.py` (`Edit.old_string` and `Edit.new_string` in `data-model.md`). Record a full read of `SKILL.md` as a load
- [X] T009 [US1] Pass `Edit.content`, `Edit.old_string` and `Edit.new_string` of `data-model.md` from the Antigravity tools in `scripts/agy_hooks.py`

## Phase 4: User Story 2 - The hook finds an incorrect document at the end of the turn (Priority: P1)

**Goal**: The reminder names a missing load, a hard violation and Vietnamese text in the changed lines (FR-007 to FR-011, FR-013).

**Independent Test**: `python -X utf8 scripts/test_claude_hooks.py -k stop_ste`, and the same for Codex and Antigravity.

- [X] T010 [US2] Add the scenarios `test_stop_ste*` for the acceptance scenarios and edge cases of story 2 to `scripts/test_claude_hooks.py`. Include a commit, a linter failure, a second stop, a snapshot of the older code and the content of the log. See them fail
- [X] T011 [US2] Store the old lines of a document in the snapshot in `scripts/claude_hooks.py` ("Snapshot of a turn" in `data-model.md`)
- [X] T012 [US2] Add the changed lines and the linter run to `scripts/rule_hooks.py` (research R3, R4)
- [X] T013 [US2] Add the items `ste-load`, `ste-lint` and `ste-language` ("Items at the end of the turn" in `data-model.md`) to `open_problems` in `scripts/claude_hooks.py`. Remove their findings from the result of `check-icm.ps1` (research R7)
- [X] T014 [US2] Add a run that Claude started and a read-only run to `scripts/test_agy_hooks.py`. Change `scripts/agy_hooks.py` if a test fails

## Phase 5: User Story 3 - No interruption for other work (Priority: P2)

**Goal**: Small edits and other files pass. A missing skill does not stop the work (FR-004 to FR-006, FR-014).

**Independent Test**: The scenarios of story 3 pass for the three agents.

- [X] T015 [US3] Add the acceptance scenarios 1 to 5 of story 3 and a moved document to `scripts/test_claude_hooks.py`
- [X] T016 [US3] Add the scenario for a skill that is not installed to `scripts/test_claude_hooks.py`. Accept the notice of `contracts/hook-output.md` in `scripts/hook_doctor.py`. See the test fail
- [X] T017 [US3] Add the notice and the log field `absent` to `scripts/claude_hooks.py`, and its Antigravity format to `scripts/agy_hooks.py`

## Phase 6: Polish & Cross-Cutting Concerns

**Goal**: Proof and guides (FR-015, SC-001 to SC-006).

- [X] T018 Break each new behavior one time in a temporary copy of `scripts/`. Make sure that a test fails for each one
- [X] T019 [P] Describe the two codes and their limits in `_shared/rule-hooks.md`
- [X] T020 [P] Describe the differences in `_shared/codex-hooks.md`
- [X] T021 [P] Describe the differences in `_shared/agy-hooks.md`
- [X] T022 Update `PROGRESS.md`: verified results, open uncertainties and next actions
- [X] T023 Run all steps of `specs/003-enforce-ste-documents/quickstart.md`. Measure the time of the check before an edit. Run the Vietnamese check on the current documents (SC-004, SC-005)

## Dependencies

- Phase 1 comes first. Phase 2 blocks all stories.
- Story 2 uses the load check of story 1 (T007, T008).
- Story 3 uses the gate of story 1 and the reminder of story 2.
- In a story, the test task comes before the code tasks.

## Parallel work

T019, T020 and T021 change different files. All other tasks change shared files. Do them one after the other.

## Implementation strategy

1. **MVP**: Phase 1 to Phase 3. After that, an agent must load the skill before it edits a document.
2. Add story 2. After that, the hook also sees shell commands and incorrect text.
3. Add story 3, then the proof that the tests can fail, then the guides.

## Phase 7: Convergence

- [X] T024 Add a test to `scripts/test_claude_hooks.py` that the refusal tells how to load the skill in each agent per FR-003, SC-002 (partial)
- [X] T025 Add a test to `scripts/test_claude_hooks.py` that a reminder names a maximum of five documents or lines per `contracts/hook-output.md`, SC-002 (partial)
