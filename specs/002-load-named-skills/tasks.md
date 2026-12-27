---
description: "Tasks for START-NAMED, GATE-SKILL, GATE-NAMED, STOP-NAMED and START-SKILL"
---

# Tasks: Load the named items and the code skills

**Input**: [Design documents](./)

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts](contracts/hook-output.md)

**Tests**: The constitution needs a test that fails before each change to hook code.

**Rule for each code task**: `scripts/claude_hooks.py`, `scripts/rule_hooks.py` and `scripts/agy_hooks.py` are live in each open session. Save only a state that works. Run the tests of the file after each edit. Run `git status` first, because other sessions use the same folder.

## Phase 1: Setup

- [X] T001 Run the four hook suites and `scripts/hook_doctor.py`. Record the result as the baseline
- [X] T002 Give the simulated computer in `scripts/hook_doctor.py` a plugin, a CLI, an MCP server and a project skill for each agent. Let the format check accept the output at the start of a request ([contract](contracts/hook-output.md))

## Phase 2: Foundational

**Goal**: The shared module knows the items on the computer, and it finds their names in a request.

- [X] T003 Add unit tests that fail to `scripts/test_rule_hooks.py` for the search of names. Test common words, links, paths, pasted blocks and code blocks. Test names in names, the three separators, the full-width slash and a decomposed accent. Test a `/name` that is not installed and the commands of the agent program
- [X] T004 Add unit tests that fail to `scripts/test_rule_hooks.py` for the list of items of each agent. Test a source that the hook cannot read
- [X] T005 Add the list of items and the search to `scripts/rule_hooks.py`. Fill `Named item.name`, `Named item.kinds`, `Named item.here` and `Named item.file` as [data-model.md](data-model.md) defines them. Keep `COMMON` and `BUILTIN` as the only lists to edit (FR-001 to FR-005)
- [X] T006 Add the check of a `Chưa nạp:` line to `scripts/rule_hooks.py` with its unit test ("`Chưa nạp:` line" in [data-model.md](data-model.md), FR-010)

## Phase 3: User Story 1 - A named item is really started (Priority: P1)

**Goal**: The agent gets the name and how to load it. The hook refuses an edit until one item is loaded (FR-006, FR-007, FR-009, FR-011).

**Independent test**: Name a skill, edit before the load, load it, and edit again.

- [X] T007 [US1] Add tests that fail to `scripts/test_claude_hooks.py` for `START-NAMED`. Test one line for each name and no output without a name. Test a typed command, a second message and an automatic message
- [X] T008 [US1] Add tests that fail to `scripts/test_claude_hooks.py` for `GATE-NAMED`. Test two refusals, a partial read, a failed load, a load, a typed command and two items. Test a CLI, a plugin, an MCP server and an earlier request. Test one refusal for all missing steps
- [X] T009 [US1] Store the names in the turn state in `scripts/claude_hooks.py` and give the lines at the start of a request
- [X] T010 [US1] Add the check "Load of a named item" from [data-model.md](data-model.md) and the step `named` to the gate in `scripts/claude_hooks.py`
- [X] T011 [US1] Write the fields `named`, `unloaded` and `missing` as "Log" in [data-model.md](data-model.md) defines them, in `scripts/claude_hooks.py` (FR-017)

## Phase 4: User Story 2 - The code skills come at the first code edit (Priority: P1)

**Goal**: The start text is short. The hook refuses a code edit until the main session loads the two skills (FR-020 to FR-026).

**Independent test**: Start, edit code, load the two skills, edit, compact, and edit again.

- [X] T012 [US2] Change the `START-SKILL` tests in `scripts/test_claude_hooks.py`, `scripts/test_codex_hooks.py` and `scripts/test_agy_hooks.py` so that they fail. Test 2,000 characters and no content in the main session. Test the content in a subagent that can write code, and only names above 9,500 characters
- [X] T013 [US2] Add tests that fail to `scripts/test_claude_hooks.py` for `GATE-SKILL` before an edit. Test the two skills, one skill and a compaction. Test a load by a subagent, an edit by a subagent, and a skill that is not installed
- [X] T014 [US2] Add tests that fail to `scripts/test_claude_hooks.py` for `GATE-SKILL` at the end of the turn. Test a shell command before the load, after the load and by a subagent. Test a turn without code
- [X] T015 [US2] Give the short text at a session start in `scripts/claude_hooks.py` (FR-024, FR-025)
- [X] T016 [US2] Add the check "Load of a code skill" from [data-model.md](data-model.md) and the step to the gate in `scripts/claude_hooks.py`. Load the two skills in the other tests that edit code
- [X] T017 [US2] Add the open item `code-skills` ("Log" in [data-model.md](data-model.md)) to the reminder in `scripts/claude_hooks.py` (FR-026)

## Phase 5: User Story 3 - Tell the owner if a load is not possible (Priority: P2)

**Goal**: A `Chưa nạp:` line opens GATE-NAMED only, and the last reply must have it (FR-010, FR-013, FR-015).

**Independent test**: Name a skill that is not installed and edit with and without the line.

- [X] T018 [US3] Add tests that fail to `scripts/test_claude_hooks.py` for the line. Test no line, a correct line, no reason and a wrong name. Test a line for `ponytail` that does not open `GATE-SKILL`
- [X] T019 [US3] Add tests that fail to `scripts/test_claude_hooks.py` for `STOP-NAMED`. Test a name without a load, a line in the last reply and a line only in the middle. Test a shell command that changed a file, a turn without a change, and one reminder for all open items
- [X] T020 [US3] Use the line in the gate and add the open item `named` to the reminder in `scripts/claude_hooks.py`

## Phase 6: User Story 4 - No interruption for other work (Priority: P2)

**Goal**: No wrong refusal (FR-001, FR-003, FR-011).

**Independent test**: Play the old requests again and compare the names with the list that was made by hand.

- [X] T021 [US4] Add tests to `scripts/test_claude_hooks.py` for a common word, a path, a temporary file, a file outside a Git project, and an unreadable transcript. Test that a turn with all loads at the start gets no refusal and no reminder (SC-003). Make sure that the `GATE-ICM` tests stay the same (FR-012)
- [X] T022 [US4] Compare the names in the old requests on this computer with a list that was made by hand (SC-002). Correct `COMMON` in `scripts/rule_hooks.py` if necessary. Write only the numbers in `specs/002-load-named-skills/research.md`

## Phase 7: User Story 5 - The three agents obey the same rules (Priority: P3)

**Goal**: The same scenarios pass in Codex and Antigravity, with the differences of the constitution (FR-016, FR-023).

**Independent test**: Run the inherited scenarios of the five codes in the suites of Codex and Antigravity.

- [X] T023 [US5] Add tests that fail to `scripts/test_codex_hooks.py` and `scripts/test_agy_hooks.py` for the new tool filters, a run that Claude started, and a subagent in Antigravity
- [X] T024 [US5] Write the evidence kinds `load`, `compact`, `child` and `named` in `scripts/codex_hooks.py` ("Load of a code skill" and "Load of a named item" in [data-model.md](data-model.md)). Extend the tool filter to all MCP tools
- [X] T025 [US5] Give the text at the start of a request in `scripts/agy_hooks.py`. Stop the NAMED codes for a run that Claude started. Extend the tool filter

## Phase 8: Polish

- [X] T026 Add a case to `scripts/hook_doctor.py` for each rule of the five codes and of "Load" and "Name" in the constitution. Make `NO_HOOK` empty
- [X] T027 Add a break to `scripts/hook_doctor.py` for each new behavior. Run `--prove` (SC-001)
- [X] T028 Change `scripts/test_hook_doctor.py` for the empty `NO_HOOK`
- [X] T029 [P] Describe the new behavior and its limits in `_shared/rule-hooks.md`
- [X] T030 [P] Describe the differences in `_shared/codex-hooks.md`
- [X] T031 [P] Describe the differences in `_shared/agy-hooks.md`
- [X] T032 [P] Correct the old text about the start of a session in `_shared/hook-lean-design.md`
- [X] T033 [P] Correct the section "Code" in `personal-config/claude/CLAUDE.md`, `personal-config/codex/AGENTS.md` and `personal-config/antigravity/rules/pre-code-research-and-intake.md`
- [X] T034 Update `PROGRESS.md` and the rows in `specs/CONTEXT.md`
- [X] T035 Run all steps of `specs/002-load-named-skills/quickstart.md`, except the installation and the real session. Measure the time of the two checks (SC-005)

## Phase 9: User Story 6 - A vendored repo is found by its name (Priority: P2)

**Goal**: Each name in the four ICM tables counts in each project. A full read of the entry file is the load (FR-027 to FR-030).

**Independent test**: Name a table item that is not installed. Edit before the read, read the entry file, and edit again.

- [X] T036 [US6] Add unit tests that fail to `scripts/test_rule_hooks.py` for the ICM tables. Test the 35 names of the real tables for the three agents (SC-008). Test a row without a link, a missing entry file, a missing table and an installed skill with the same name. Test a library name with and without a sign, and a name with a dot
- [X] T037 [US6] Read the tables in `scripts/rule_hooks.py` and add the items to the list of names. Fill `Named item.kinds`, `Named item.file` and `Named item.skill` as [data-model.md](data-model.md) defines them. Add the library names to `COMMON` (FR-003, FR-027)
- [X] T038 [US6] Give the simulated repo in `scripts/hook_doctor.py` a table with two items that are not installed. One is in `mcp-servers/`. Add a third item that belongs to an installed skill
- [X] T039 [US6] Add tests that fail to `scripts/test_claude_hooks.py` for a table item. Test the line at the start and a refusal. Test a read of a part, a full read and a read in an earlier request. Test a load of the skill, a call of the server and the end of the turn
- [X] T040 [US6] Count the loads of `entry` and `server` ("Load of a named item" in [data-model.md](data-model.md)) and give the way to load in `scripts/claude_hooks.py` (FR-028, FR-029)
- [X] T041 [US6] Record a full read of an entry file in `scripts/codex_hooks.py`, also before a request names it. `scripts/agy_hooks.py` uses the same function
- [X] T042 [US6] Add a case to `scripts/hook_doctor.py` for each new rule in "Load" and "Name" of the constitution, and a break for each new behavior
- [X] T043 [P] [US6] Add a test that fails to `scripts/test_rule_hooks.py` for a vendored repo without a row. Then add the check to `scripts/check-icm.ps1` ([contract](contracts/hook-output.md), FR-030)
- [X] T044 [US6] Run all suites, the doctor and `--prove`. Measure the time of the two checks again (SC-005)
- [X] T045 [US6] Tell in `skills/CONTEXT.md`, `design/CONTEXT.md`, `mcp-servers/CONTEXT.md` and `tools/CONTEXT.md` that the hooks read the table

## Phase 10: Loose names (FR-031 to FR-033)

- [X] T046 [US6] Add tests that fail to `scripts/test_rule_hooks.py` and `scripts/test_claude_hooks.py` for a name without separators, a short form, an incorrect letter and a family. Test the words that must not count
- [X] T047 [US6] Change the search in `scripts/rule_hooks.py`. Fill `Named item.family` as [data-model.md](data-model.md) defines it
- [X] T048 [US6] Count a load of the family in `scripts/claude_hooks.py` and `scripts/codex_hooks.py`
- [X] T049 [US6] Add the cases and the breaks to `scripts/hook_doctor.py`. Compare the names in the old requests again (SC-002)
- [X] T050 [US6] Describe the loose names in `_shared/rule-hooks.md`
- [X] T051 [US4] Correct `prompt` in `scripts/claude_hooks.py`: a request after a note of the app is a new request. Add a test that fails to `scripts/test_claude_hooks.py` and a break to `scripts/hook_doctor.py`

## Dependencies

- Phase 1 comes first. Phase 2 blocks all stories.
- Story 1 and story 2 change the same gate. Story 1 comes first.
- Story 3 uses the gate of story 1 and the reminder of story 2.
- Story 4 uses the gate of story 1.
- Story 5 uses the scenarios of stories 1 to 4. Its hooks import the core. Thus save the core and its Codex part together if one does not work without the other.
- Story 6 uses the list of names of Phase 2 and the gate of story 1.
- T029 to T034 come after story 6, because the guides must describe the tables also.
- In a story, the test tasks come before the code tasks.

## Parallel work

T029 to T033 change different files. T043 can run with T039 to T042. All other tasks change shared files. Do them one after the other.

## Implementation strategy

1. **MVP**: Phase 1 to Phase 4. After that, an agent must load a named item and the two code skills before it edits.
2. Add story 3 and story 4. After that, a wrong name costs only one line.
3. Add story 5, then the proof that the tests can fail, then story 6 and the guides.
