---
description: "Tasks to fix the ICM defects and the other open defects"
---

# Tasks: Fix the ICM defects and the other open defects

**Input**: [Design documents](./)

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contract](contracts/repo-check.md)

**Tests**: FR-003 and SC-005 need a test that fails before each change.

**Rule for each code task**: `scripts/claude_hooks.py` and `scripts/rule_hooks.py` are live in each open Claude session. Save only a state that works. Run the tests of the file after each edit. Do not commit.

## Phase 1: Setup

- [X] T001 Run the suites `scripts/test_*.py` and `scripts/check-icm.ps1`. Record the result as the baseline

## Phase 2: Foundational

**Goal**: The constitution defines the new load before the code changes (FR-008).

- [X] T002 Change `.specify/memory/constitution.md` to version 8.0.0 with `/speckit-constitution`. Use the text that the owner approved in the clarifications of [spec.md](spec.md). Add the row to section VI

## Phase 3: User Story 1 - The repo check finds an incorrect structure (Priority: P1)

**Goal**: The check names each error of FR-001 (FR-001 to FR-004).

**Independent Test**: `python -X utf8 scripts/test_icm_structure.py`

- [X] T003 [US1] Write `scripts/test_icm_structure.py`. Make a correct sample repo with Git. Test each row of [the contract](contracts/repo-check.md), two errors in one run, and the edge cases of the spec. Also test that `scripts/check-icm.ps1` calls the script. See the tests fail
- [X] T004 [US1] Write `scripts/icm_structure.py` (research R1 to R3). The limit is `Route.Size` in [data-model.md](data-model.md)
- [X] T005 [US1] Call the script in `scripts/check-icm.ps1` with the list of our documents. Remove the fixed list of ten contracts. Keep the order of the contract
- [X] T006 [US1] Correct each error that the new check finds in our files. Add the row for this feature to `specs/CONTEXT.md` and the row for the script to `scripts/CONTEXT.md`

## Phase 4: User Story 2 - The rule about the size of a step can be obeyed (Priority: P1)

**Goal**: One text tells what counts (FR-005), and each exception is in the contract of its shelf (FR-006).

**Independent Test**: The check passes with the three exceptions and fails without one of them.

- [X] T007 [US2] Change the limit in `AGENTS.md`, `_shared/routing-matrix.md`, `personal-config/claude/CLAUDE.md`, `personal-config/codex/AGENTS.md` and `personal-config/antigravity/rules/icm-workspace-routing.md`
- [X] T008 [US2] Record the three long routes under `## Broken on purpose`. Use `tools/CONTEXT.md` for `graphify`, `mcp-servers/CONTEXT.md` for `rea`, and `design/CONTEXT.md` for `rembg`. The form is `Route.Exception` in [data-model.md](data-model.md). Change that section in `specs/CONTEXT.md`, because a skill does not count now

## Phase 5: User Story 3 - The hooks do not refuse correct work and do not miss a check (Priority: P1)

**Goal**: `LSP` counts (FR-007), the research check is fast (FR-009), and a moved config folder is used (FR-010).

**Independent Test**: `python -X utf8 scripts/test_claude_hooks.py` and `python -X utf8 scripts/test_rule_hooks.py`

- [X] T009 [US3] Add tests for a call of `LSP` to `scripts/test_claude_hooks.py` and `scripts/test_rule_hooks.py`. Test a correct file type, a different type, no server, and the three places of the declaration. See them fail
- [X] T010 [US3] Add `Named item.lsp` of [data-model.md](data-model.md) to `scripts/rule_hooks.py`. Count the call in `operated`. Ignore an answer without a server in `scripts/claude_hooks.py`. Name the `LSP` tool in the text that tells how to start such a plugin
- [X] T011 [US3] Add tests for a long word, 10,000 paths and a deep path to `scripts/test_claude_hooks.py`. See them fail. Then change the search for a source in `scripts/claude_hooks.py` (research R5)
- [X] T012 [US3] Add tests for `CLAUDE_CONFIG_DIR` to `scripts/test_rule_hooks.py` and `scripts/test_claude_hooks.py`: a value, an empty value and no value. See them fail. Then use `Config folder.Variable` of [data-model.md](data-model.md) in `scripts/rule_hooks.py`. The installer in `scripts/claude_hooks.py` must use the same settings file
- [X] T013 [US3] Add a case for `LSP` with its break to `scripts/hook_doctor.py`. Use the same config folder there. Remove the variable from the environment of the simulated agents

## Phase 6: User Story 4 - The rules tell the correct way to change this repo (Priority: P2)

**Goal**: Each kind of work has a route (FR-011 to FR-014).

**Independent Test**: Start at `AGENTS.md` and find each route in a maximum of two more files.

- [X] T014 [P] [US4] Write the steps to add a vendored repo in `_shared/agent-install.md`. Tell there how to use a moved config folder
- [X] T015 [P] [US4] Add the two routes to `_shared/design-guide.md`
- [X] T016 [US4] Change the rule about `links.py` in the three global rule files of `personal-config/`
- [X] T017 [P] [US4] Change `_shared/rule-hooks.md`. Tell the use of a language server plugin, the new errors of the check, the config folder and the limit of Vietnamese text

## Phase 7: User Story 5 - The tools of the repo report a failure and do not stop (Priority: P2)

**Goal**: One incorrect file does not hide the other results (FR-015).

**Independent Test**: `python -X utf8 scripts/test_hook_doctor.py` and `python -X utf8 scripts/test_agent_doctor.py`

- [X] T018 [US5] Add a test with a suite that cannot be imported to `scripts/test_hook_doctor.py`. See it fail. Then correct `suites` and `tests_in` in `scripts/hook_doctor.py`
- [X] T019 [US5] Add a test with a `setup.py` without a usual version to `scripts/test_agent_doctor.py`. See it fail. Then correct `expected` in `scripts/probe_tools.py`

## Phase 8: User Story 6 - The owner knows that `GATE-ICM` operates in real sessions (Priority: P3)

**Goal**: The evidence is in a document (FR-016).

**Independent Test**: Read the two log files that research R8 names.

- [X] T020 [US6] Start a real session of Codex and of Antigravity in a sample project. Record the result in `specs/006-fix-icm-defects/research.md`

## Phase 9: Polish

- [X] T021 Make one `LSP` call on each changed code file. Compare `pyright` with the baseline of 188 errors (SC-007)
- [X] T022 Run all suites, `scripts/check-icm.ps1` and `python -X utf8 scripts/hook_doctor.py --prove`
- [X] T023 Install the rules with `scripts/agent-doctor.ps1 -Sync` and the Codex copy with `scripts/codex_hooks.py install`. Then run `scripts/agent-doctor.ps1 -Check` and the hook doctor (SC-006)
- [X] T024 Update `PROGRESS.md`, `todo.md` and the note in `specs/CONTEXT.md`. Keep the hook log and `demolab` in `todo.md`

## Dependencies

- T002 comes before T010, because the constitution comes before the code.
- T004 comes before T007 and T008. The check then shows if they are correct.
- User Stories 3, 5 and 6 do not need User Story 1.
- T016 comes after T007, because the two tasks change the same files.
- Phase 9 comes last. T023 comes after T022.

## Parallel work

T014, T015 and T017 change different documents. One agent does all other tasks in sequence, because the hook files are live.

## Implementation strategy

The smallest useful part is User Story 1: the check then protects all later document changes. Do the stories in the sequence of this file. Run the check after each story.

## Phase 10: Convergence

- [X] T025 Correct the three new errors of the type checker in `scripts/icm_structure.py`, `scripts/test_rule_hooks.py` and `scripts/test_claude_hooks.py` per SC-007 (partial)
