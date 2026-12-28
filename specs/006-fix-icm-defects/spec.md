# Feature Specification: Fix the ICM defects and the other open defects

**Feature Branch**: `006-fix-icm-defects` (not created, the work is on `main`)

**Created**: 2026-12-28

**Status**: Draft

**Input**: User description: "Fix the ICM defects and the other open defects before the hook log work. The scope is the two ICM sections of `todo.md`, the `LSP` tool, the timeout after `cat "$f"`, `CODEX_HOME` and `CLAUDE_CONFIG_DIR`, the limit of Vietnamese text and the 188 errors of `pyright`."

## Background

We examined each defect again on commit `62287a0d5`:

| Defect | Evidence on 2026-12-28 |
|---|---|
| D1. The repo check accepts an incorrect structure | The check has a fixed list of ten contracts. `anti-claudex/` is not in it. The check has no rule for the other nine defects in `todo.md`. The repo itself has none of these ten errors now |
| D2. Many steps are longer than 8,000 tokens | `icm-architect` and `asd-ste100` use 7,538 tokens together. The entry of `graphify` uses 13,272, and the entry of `rea` uses 9,046. The entry of `rembg` (7,432) is longer than the limit only together with `AGENTS.md` and the contract of the shelf. The entry of `auto-ontology` (6,985) is longer only together with a skill |
| D3. The rules name a link check that cannot pass here | `links.py` stops with an error at the folder `sitemap.md` in `tools/agent-desktop/` |
| D4. The `LSP` tool does not count as a use of its plugin | If the owner names `pyright-lsp`, the hook refuses each edit until the agent writes a `Chưa nạp:` line |
| D5. A long word stops the research check | After `cat "$f"`, a word of 20,000 characters takes 3 seconds. A word of 80,000 characters takes 49 seconds. The time limit of the hook is 20 seconds, and then the edit passes without a check. Two related inputs are also slow: 2,000 paths take 4 seconds, and one path with 400 folders takes 10 seconds |
| D6. The hooks do not use a moved config folder | With `CLAUDE_CONFIG_DIR`, Claude Code keeps its settings, skills, plugins and `.claude.json` in that folder. The hooks still read the home folder. The Codex hooks already use `CODEX_HOME` |
| D7. The type checker reports 188 errors in `scripts/` | Two of them are real defects. The other 186 are noise |

The two real defects of D7:
- If a test file cannot be imported, the hook doctor stops with an error and shows no report.
- If a `setup.py` has its version in an unusual form, the probe of the tools stops with an error. It then shows no result for any tool.

## Clarifications

### Session 2026-12-28

- Q: How does the limit of 8,000 tokens for a step count? → A: Keep 8,000 tokens. The mandatory skills do not count. Each longer entry is a recorded exception in the contract of its shelf.
- Q: Can the constitution change, so that a call of `LSP` counts as a use of its plugin? → A: Yes, version 8.0.0. It counts only if a language server of that plugin handles the type of file and the call finds a server. Codex and Antigravity have no such tool.
- Q: Is it a defect that the hooks find only Vietnamese text? → A: No. The owner uses only Vietnamese and English. It is a permitted limit, and the code does not change.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The repo check finds an incorrect structure (Priority: P1)

The owner or an agent changes the structure of the repo and makes an error. The repo check names the error and the file. It fails.

**Why this priority**: The hook runs this check at the end of each turn that changes a document. An error that the check accepts stays in the repo.

**Independent Test**: Make a correct sample repo. Add one of the errors. Run the check on the sample.

**Acceptance Scenarios**:

1. **Given** a correct repo, **When** the check runs, **Then** it passes.
2. **Given** a repo with one error from FR-001, **When** the check runs, **Then** it fails and names the file and the error.
3. **Given** a repo with two different errors from FR-001, **When** the check runs, **Then** it names the two errors in one run.

---

### User Story 2 - The rule about the size of a step can be obeyed (Priority: P1)

An agent selects a route and loads its files. The limit tells what counts. If a route is longer, the agent finds the reason in the nearest contract.

**Why this priority**: Agents break the current rule in each new document. A rule that nobody can obey makes the other rules weak.

**Independent Test**: Measure each entry in the ICM tables. Compare it with the limit and the recorded exceptions.

**Acceptance Scenarios**:

1. **Given** the new limit, **When** an agent does a usual step, **Then** the step is below the limit or has a recorded exception.
2. **Given** a new entry with a route longer than the limit, **When** the check runs, **Then** it fails until the contract records it.

---

### User Story 3 - The hooks do not refuse correct work and do not miss a check (Priority: P1)

The owner names a language server plugin. The agent uses the `LSP` tool on a file of that language. The hook counts this as a use of the plugin. Long output and a moved config folder do not stop a check.

**Why this priority**: The first defect stops correct work. The other two let an edit pass without a check.

**Independent Test**: Play the events of a session against the hook in a temporary home folder.

**Acceptance Scenarios**:

1. **Given** a request that names `pyright-lsp`, **When** the agent calls `LSP` on a `.py` file, **Then** the hook accepts an edit.
2. **Given** the same request, **When** the agent calls `LSP` on a `.ts` file, **Then** `pyright-lsp` is still not started.
3. **Given** the same request, **When** the `LSP` tool answers that it has no server for the file, **Then** the call does not count.
4. **Given** a command `cat "$f"` whose output has a word of 1,000,000 characters, **When** the agent edits code, **Then** the check ends in less than 3 seconds.
5. **Given** `CLAUDE_CONFIG_DIR` names a folder, **When** the hooks run or the owner installs them, **Then** they use the settings, skills, plugins and servers of that folder.
6. **Given** no such variable, **When** the hooks run, **Then** nothing changes.

---

### User Story 4 - The rules tell the correct way to change this repo (Priority: P2)

An agent adds a vendored repo, makes a small change to a page or works on one image. It finds a route for that work. After a structure change in this repo, the global rules send it to the repo check.

**Why this priority**: Without a route, the agent guesses. A command that always fails teaches agents to ignore a rule.

**Independent Test**: Start at `AGENTS.md` and find each route in a maximum of two more files.

**Acceptance Scenarios**:

1. **Given** the steps to add a vendored repo, **When** an agent does only those steps, **Then** the repo check passes.
2. **Given** a request for a small change to a page, **When** the agent reads the design guide, **Then** one row fits.
3. **Given** a request for work on one image, **When** the agent reads the design guide, **Then** one row fits.
4. **Given** the global rules of each agent, **When** the agent changes the structure of this repo, **Then** the rules name the repo check and not `links.py`.

---

### User Story 5 - The tools of the repo report a failure and do not stop (Priority: P2)

The owner runs the hook doctor or the probe of the tools while one file is incorrect. The tool reports that file as a failure and shows the other results.

**Why this priority**: The two defects occur only when a different error exists. But they hide that error.

**Independent Test**: Break one test file or one manifest in a copy. Run the tool.

**Acceptance Scenarios**:

1. **Given** a test file that cannot be imported, **When** the doctor runs its suites, **Then** it reports that file as a failure. It also shows the other suites.
2. **Given** a manifest without a version, **When** the probe runs, **Then** it reports a failure for that tool and the results of the other tools.

---

### User Story 6 - The owner knows that `GATE-ICM` operates in real sessions (Priority: P3)

The owner sees the evidence that a real session of Codex and of Antigravity refuses a new structure file before the load of `icm-architect`.

**Why this priority**: The simulated tests pass for the two agents. Only the evidence from a real session is missing.

**Independent Test**: Give each agent a sample project and ask for a new `CONTEXT.md`. Then read the hook log.

**Acceptance Scenarios**:

1. **Given** a sample project, **When** the agent makes a `CONTEXT.md` without the skill, **Then** the hook log shows a refusal that names `icm-architect`.

### Edge Cases

- **A link to a heading in a vendored repo**: the check examines it, because the link is in our document.
- **Two headings with the same text**: the second anchor has the suffix `-1`.
- **A heading in a code block**: it is not an anchor.
- **A top-level folder that Git ignores**: it needs no contract.
- **A number in an old spec or in `PROGRESS.md`**: these files tell about the past. The check of the count does not read them.
- **A vendored repo that is in the sync script but not on the disk**: this is also an error.
- **`CLAUDE_CONFIG_DIR` with an empty value**: the hooks use the home folder.
- **A plugin without a language server**: a call of `LSP` never counts for it.
- **An agent without an `LSP` tool**: Codex and Antigravity have no change in behavior.

## Requirements *(mandatory)*

### Functional Requirements

**The repo check**

- **FR-001**: The repo check MUST fail for each of these errors:
  1. A top-level folder has no `CONTEXT.md`, or its contract has no `## Inputs` or no `## Check`. This includes `anti-claudex/`. It does not include a hidden folder or a folder that Git ignores.
  2. A guide in `_shared/` has no row in `_shared/CONTEXT.md`.
  3. A feature folder has no row in `specs/CONTEXT.md`.
  4. The constitution or a guide in `_shared/` is longer than 8,000 tokens.
  5. The vendored folders and the list in the sync script are not the same.
  6. The routing table in `AGENTS.md` has no link to the contract of the MCP servers or of another shelf. A link through the root contract does not count for the MCP servers.
  7. An anchor in a link of our documents does not exist.
  8. The number of vendored repos in `AGENTS.md`, `README.md` or the contract of a shelf is incorrect.
  9. `CLAUDE.md` or `GEMINI.md` contains more than the pointer to `AGENTS.md`.
- **FR-002**: The check MUST show all errors of FR-001 in one run.
- **FR-003**: Each error of FR-001 MUST have a test that fails without the change.
- **FR-004**: The repo MUST pass the new check.

**The size of a step**

- **FR-005**: The files that a step reads MUST be less than 8,000 tokens. The mandatory skills MUST NOT count: `karpathy-guidelines`, `ponytail`, `icm-architect`, `asd-ste100` and the `speckit-*` skill of the phase. The rule MUST tell this and how to record an exception.
- **FR-006**: The route to an entry in an ICM table is `AGENTS.md`, the contract of the shelf and the entry. If a route is longer than the limit, that contract MUST record the entry as an exception. If not, the repo check MUST fail. It MUST also fail for a recorded exception that is not necessary.

**The hooks**

- **FR-007**: A call of `LSP` on a file MUST count as a use of each enabled plugin whose language server handles that type of file. An answer that no server is available MUST NOT count.
- **FR-008**: The constitution MUST define this load before the code changes. The owner approved the text for version 8.0.0.
- **FR-009**: The research check MUST take less than 3 seconds for output with a long word, many paths or a very deep path. The set of paths that it finds in usual output MUST NOT become smaller.
- **FR-010**: If `CLAUDE_CONFIG_DIR` has a value, the Claude Code hooks, their installer and the doctor MUST use that folder. If it has no value, they MUST use the home folder.
- **FR-011**: The hooks MUST find only Vietnamese text, as now. The documents MUST record this as a permitted limit and not as a defect.

**Routes and rules**

- **FR-012**: `_shared/agent-install.md` MUST have the steps to add a vendored repo. They MUST include the sync script, the table of the shelf, the license, the scan of the skills and the numbers in the documents.
- **FR-013**: `_shared/design-guide.md` MUST have a route for a small change to a page and a route for work on one image.
- **FR-014**: The global rules of the three agents MUST tell the agent to run the repo check if the workspace has one. They MUST name `links.py` only for a workspace without a repo check.

**Tools and evidence**

- **FR-015**: Each of the 188 errors of the type checker MUST be sorted as a real defect or as noise. The real defects MUST be corrected and have a test. Code MUST NOT change only to make the type checker quiet.
- **FR-016**: The hook log MUST show a refusal by `GATE-ICM` in a real session of Codex and of Antigravity. If this is not possible, the document MUST give the exact reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The check finds 10 of the 10 defects in `todo.md`. It reports 0 errors in the repo at the end of the work.
- **SC-002**: Each entry in the ICM tables is below the limit or has a recorded exception.
- **SC-003**: The research check takes less than 3 seconds for a word of 1,000,000 characters, for 10,000 paths and for a path with 400 folders.
- **SC-004**: An agent that uses the `LSP` tool for a named plugin gets 0 refusals because of that plugin.
- **SC-005**: Each new behavior has a test that fails without it. All suites and the hook doctor pass.
- **SC-006**: The rules and hooks on this computer are the same as the repo for the three agents. An approval of the Codex hooks by the owner can be open.
- **SC-007**: The type checker finds no new error in a changed file.

## Assumptions

- The hook log, `scripts/hook_audit.py` and `demolab` are not in this feature. They stay in `todo.md` and `PROGRESS.md`.
- One token is approximately four bytes. The current check uses this estimate.
- The documentation of Claude Code tells that `CLAUDE_CONFIG_DIR` moves settings, session history, plugins and `.claude.json`. We ran version 2.1.358 with this variable, and it made `.claude.json` in that folder.
- Agent Doctor and `sync-personal-config.ps1` install into the usual folders. A moved config folder for these two tools is not in the scope.
- A change of the Codex hook code needs a new approval by the owner in `/hooks`.
