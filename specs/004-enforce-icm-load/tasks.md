---
description: "Tasks for GATE-ICM and STOP-ICM-LOAD"
---

# Tasks: Load icm-architect before a new structure file

**Input**: [Design documents](./)

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts](contracts/hook-output.md)

**Tests**: The constitution needs a test that fails before each change to hook code.

**Rule for each code task**: `scripts/claude_hooks.py` and `scripts/rule_hooks.py` are live in each open Claude session. Save only a state that works. Run the tests of the file after each edit. Run `git status` first, because other sessions use the same folder.

## Phase 1: Setup

- [X] T001 Run `scripts/test_rule_hooks.py`, `scripts/test_claude_hooks.py`, `scripts/test_codex_hooks.py` and `scripts/test_agy_hooks.py`. Record the current result as the baseline
- [X] T002 Change the helpers of the `Player` classes in `scripts/test_claude_hooks.py`, `scripts/test_codex_hooks.py` and `scripts/test_agy_hooks.py`. The partial read and the installation of a skill must accept a skill name

## Phase 2: Foundational

**Goal**: The shared module knows a structure file, and it sees a committed move.

- [X] T003 Add unit tests that fail to `scripts/test_rule_hooks.py`. Test each condition of "Structure file" in `data-model.md` and a repo with no commit (research R1). Test names with a space and Vietnamese letters, and a Git failure. Test a committed move of an `.md` file and of a code file (research R3)
- [X] T004 Add the names of the two skills and the structure file check to `scripts/rule_hooks.py` ("Structure file" in `data-model.md`). Count a committed move of an `.md` file in `changed_code`

## Phase 3: User Story 1 - The agent loads the skill before it creates a structure file (Priority: P1)

**Goal**: The hook refuses a structure file until the session loads the skill (FR-001 to FR-004, FR-010, FR-011).

**Independent Test**: `python -X utf8 scripts/test_claude_hooks.py -k gate_icm`, and the same for Codex and Antigravity.

- [X] T005 [US1] Add the scenarios `test_gate_icm*` for story 1 to `scripts/test_claude_hooks.py`. See them fail. Include these cases:
  - The real failure with the edit tool: a new spec folder, also after `mkdir` (SC-003)
  - A routing file in an old folder and any new `.md` file in this repo
  - A file that is on the disk but not in the commit
  - A failed load, a partial read, a different skill and a `Chưa nạp:` line
  - A load, a later request, the `/` command and a load by a subagent
  - One refusal that names the two skills, and an unreadable transcript
- [X] T006 [US1] Add a patch that needs research and the two skills to `scripts/test_codex_hooks.py`. Add a run that Claude started to `scripts/test_agy_hooks.py`. See them fail
- [X] T007 [US1] Change the gate, the load check and the refusal text in `scripts/claude_hooks.py` to take the skill name. Write `missing` and `rule` as "Fields in the log" in `data-model.md` defines
- [X] T008 [US1] Change `after` and `adopt` in `scripts/codex_hooks.py` to record and name the two skills ("Load" in `data-model.md`)

## Phase 4: User Story 2 - The hook finds a structure file at the end of the turn (Priority: P1)

**Goal**: The one reminder of the turn names the structure files (FR-007 to FR-009).

**Independent Test**: `python -X utf8 scripts/test_claude_hooks.py -k stop_icm_load`, and the same for Codex and Antigravity.

- [X] T009 [US2] Add the scenarios `test_stop_icm_load*` for story 2 to `scripts/test_claude_hooks.py`. See them fail. Include these cases:
  - The two real failures: documents that a shell command made (SC-003)
  - A commit, a move with and without a commit, and a project with no commit
  - A load, a file of the owner between two requests, and a second stop
  - More than five files: the reminder has the number, five names and the instruction to check the files
  - The log has no text of a file
- [X] T010 [US2] Add the item `icm-load` ("Items at the end of the turn" in `data-model.md`) to `open_problems` in `scripts/claude_hooks.py`. Use the same function for the load item of `asd-ste100`
- [X] T011 [US2] Add the STOP item to the run from Claude and to the read-only run in `scripts/test_agy_hooks.py`. Change `scripts/agy_hooks.py` only if a test fails

## Phase 5: User Story 3 - No interruption for other work (Priority: P2)

**Goal**: Other edits pass. A skill that is not installed does not stop the work (FR-005, FR-006, FR-012, FR-013).

**Independent Test**: The scenarios of story 3 pass for the three agents.

- [X] T012 [US3] Add the acceptance scenarios 1 to 4 and 6 of story 3 to `scripts/test_claude_hooks.py`. Test them before the edit and at the end of the turn. Add a patch that deletes or moves an uncommitted document to `scripts/test_codex_hooks.py`. See the patch test fail
- [X] T013 [US3] Set `Edit.gone` of `data-model.md` in `edits` in `scripts/codex_hooks.py`. Use it in the gate in `scripts/claude_hooks.py`
- [X] T014 [US3] Add the scenario for one or two skills that are not installed to `scripts/test_claude_hooks.py`. See it fail
- [X] T015 [US3] Change the notice and the log field `absent` ("Fields in the log" in `data-model.md`) in `scripts/claude_hooks.py` to a list of skills

## Phase 6: Polish & Cross-Cutting Concerns

**Goal**: Proof and guides (FR-014, SC-001 to SC-006).

- [X] T016 Set the number of codes in `test_every_code_has_a_test` in `scripts/test_claude_hooks.py` to the number in the constitution. The test must still fail. It must name only the four codes that are out of scope
- [X] T017 Break each new behavior one time in a temporary copy of `scripts/`. Make sure that a test fails for each one
- [X] T018 [P] Describe the two codes and their limits in `_shared/rule-hooks.md`
- [X] T019 [P] Describe the differences in `_shared/codex-hooks.md`
- [X] T020 [P] Describe the differences in `_shared/agy-hooks.md`
- [X] T021 Update `PROGRESS.md` and the row in `specs/CONTEXT.md`. Remove the statement that no hook makes an agent load `icm-architect`
- [X] T022 Run all steps of `specs/004-enforce-icm-load/quickstart.md`. Measure the time of the check before an edit (SC-005)

## Dependencies

- Phase 1 comes first. Phase 2 blocks all stories.
- Story 2 uses the load check of story 1 (T007, T008).
- Story 3 uses the gate of story 1 and the reminder of story 2.
- In a story, the test task comes before the code tasks.

## Parallel work

T018, T019 and T020 change different files. All other tasks change shared files. Do them one after the other.

## Implementation strategy

1. **MVP**: Phase 1 to Phase 3. After that, an agent must load the skill before it creates a structure file with an edit tool.
2. Add story 2. After that, the hook also sees shell commands and commits.
3. Add story 3, then the proof that the tests can fail, then the guides.

## Phase 7: Convergence

- [X] T023 Add a test to `scripts/test_claude_hooks.py` that the turn changes an uncommitted structure file from before the request per FR-007, SC-002 (partial)
- [X] T024 Add a test to `scripts/test_claude_hooks.py` that the refusal says that the same call stays refused per `contracts/hook-output.md`, FR-003 (partial)
