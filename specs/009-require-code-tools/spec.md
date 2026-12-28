# Feature Specification: Require the code tools

**Feature Branch**: `009-require-code-tools` (not created, the work is on `main`)

**Created**: 2026-12-28

**Status**: Draft

**Input**: User description: "Make the hooks require the code tools before a code edit. The agent uses the language server of the edited file type. Codex and Antigravity have no `LSP` tool, so a run of `pyright`, `tsc` or `clangd` counts there. `ast-grep` is mandatory only for the same change in many places. The hook must not stop correct work."

## Background

The global rules ask for the code tools, but no hook examines this. The owner asked for a hook on 2026-12-28.

We counted the turns in the hook log and the session files of this computer. One row is one language in one turn that changed code.

| How the code changed | With the language server | With a run of the type checker | With no tool |
|---|---|---|---|
| A file edit tool | 6 | 0 | 2 |
| Only a shell command or a script | 4 | 1 | 11 |

- Two of three rows have no file edit tool. A check before an edit does not see them.
- Four of the 13 rows with no tool are from before the global rule of 2026-12-28 at 08:46. In that time, one more edit had no tool.
- Seven rows of the sample project and one row of this repo show files that another session changed at the same time.
- One of the rows is a session that had an instruction to edit immediately.
- After the global rule, we found no agent that changed code of this repo without a tool. Thus the evidence for a new code is the request of the owner, not a repeated error.
- No session has the same change in three or more places through a file edit tool. Agents make such changes with a script.

## Clarifications

### Session 2026-12-28

- Q: When is the language server necessary again? → A: One time for each request and each language. One call on a Python file is sufficient for all Python files of that request.
- Q: Does the hook remind about code that a shell command changed? → A: Yes, at the end of the turn, also for new files. A use before or after the change is sufficient.
- Q: Does a run of the type checker count in Claude Code? → A: Only if a call of the language server failed in this request, or if no language server is installed for that language.
- Q: When does "the same change in many places" start? → A: At the third place in one request. A replacement of all matches in one file is one place.

The task of the owner names three more cases. For each one we use the rule that the constitution already has for a skill that is not installed:

- A language without a tool in this rule: the rule does not apply.
- A tool that is not installed or cannot start: the edit passes, the log shows it, and the user gets one message for each session.
- A new file: the hook does not refuse it, because no other code uses it yet. The end of the turn still examines it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The agent knows the code before it edits (Priority: P1)

The agent wants to change a function in a Python, JavaScript, TypeScript, C or C++ file. It first asks the language server about the code. If it does not, the hook refuses the edit and tells the agent what to do.

**Why this priority**: This is the request. An edit without a look at the uses of a symbol can cause errors in other files.

**Independent Test**: Send an edit of a Python file with and without a call of the language server.

**Acceptance Scenarios**:

1. **Given** no use of the tool, **When** the agent edits an existing Python file, **Then** the hook refuses the edit and names the tool.
2. **Given** a successful call of the language server on a Python file, **When** the agent edits another Python file, **Then** the edit passes.
3. **Given** a call on a Python file only, **When** the agent edits a TypeScript file, **Then** the hook refuses the edit.
4. **Given** Codex or Antigravity and a run of the type checker that found errors, **When** the agent edits a file, **Then** the edit passes.
5. **Given** a new request, **When** the agent edits a Python file, **Then** a new call is necessary.

---

### User Story 2 - Correct work continues (Priority: P1)

The agent edits a file that no language server can examine, or the tool is not on this computer. The hook does not stop the work.

**Why this priority**: A refusal that the agent cannot resolve is worse than no rule.

**Independent Test**: Send an edit of each type of file below, and a tool that is not installed.

**Acceptance Scenarios**:

1. **Given** a file type without a tool, for example PowerShell, **When** the agent edits it, **Then** this rule does not apply.
2. **Given** a computer without the tool, **When** the agent edits a Python file, **Then** the edit passes. The user gets one message for each session, and the log shows the missing tool.
3. **Given** a file that does not exist, **When** the agent creates it, **Then** this rule does not refuse it.
4. **Given** a failed call of the language server, **When** the agent runs the type checker, **Then** the edit passes.
5. **Given** no call of the language server in Claude Code, **When** the agent runs only the type checker, **Then** the hook refuses the edit.

---

### User Story 3 - Code from a shell command is also seen (Priority: P2)

The agent changes code with a script and did not use the code tools. At the end of the turn, the hook reminds one time.

**Why this priority**: Most code changes on this computer come from shell commands.

**Independent Test**: Change a Python file with a shell command and end the turn.

**Acceptance Scenarios**:

1. **Given** a script that changed a Python file and no use of the tool, **When** the turn ends, **Then** the hook reminds one time.
2. **Given** the same change, **When** the agent used the tool before or after it, **Then** there is no reminder.
3. **Given** a new Python file and no use of the tool, **When** the turn ends, **Then** the hook reminds.

---

### User Story 4 - One tool for the same change in many places (Priority: P2)

The agent makes the same change again and again with single edits. The hook refuses the next one and names `ast-grep`.

**Why this priority**: Single edits can miss a place. The owner decided that `ast-grep` is mandatory only in this case.

**Independent Test**: Send the same change in different places, with and without a run of `ast-grep`.

**Acceptance Scenarios**:

1. **Given** the same change in two places, **When** the agent sends it for a third place, **Then** the hook refuses it and names `ast-grep`.
2. **Given** a run of `ast-grep` in this request, **When** the agent sends the same change for a third place, **Then** the edit passes.
3. **Given** three different changes, **When** the agent sends them, **Then** this rule does not apply.
4. **Given** an edit that failed, **When** the agent sends it again, **Then** it is the same place and does not count again.

### Edge Cases

- The type checker finds errors and ends with an error code. The tool operated, thus the run counts.
- The command only shows the version or the help. It does not count.
- The project has no configuration for the type checker. A run on one file counts.
- A subagent edits code. Its own calls and the calls of the main session count for the request.
- The user continues the work in a new request. The code can be different now, thus the tool is necessary again.
- One edit changes files of two languages (Codex). Each language needs its tool.
- An edit changes only spaces, or it inserts only punctuation. It is not "the same change".
- `ast-grep` cannot read the language, for example PowerShell. The rule for `ast-grep` does not apply.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The hook MUST refuse an edit of an existing file if the agent did not use the tool of its language in this request. The languages are Python, JavaScript and TypeScript (one group), and C and C++ (one group).
- **FR-002**: In Claude Code, a successful call of the language server on a file of that language MUST count. A call that finds no server MUST NOT count.
- **FR-003**: In Codex and Antigravity, a run of `pyright`, `tsc` or `clangd` MUST count for its language. A run that finds errors in the code MUST also count.
- **FR-004**: The hook MUST NOT refuse a file type without a tool in this rule. It MUST NOT refuse a new file, an upstream file, a temporary file or a deletion.
- **FR-005**: If the tool is not on this computer or cannot start, the edit MUST pass. The hook MUST write this to the log. It MUST tell the user one time for each session.
- **FR-006**: The agent MUST always have a way to continue. In Claude Code, a run of the type checker MUST count in two cases. A call of the language server failed, or no server is installed for that language.
- **FR-007**: At the end of a turn, the hook MUST remind about a changed file of these languages without a use of the tool. This includes new files and changes from a shell command.
- **FR-008**: The hook MUST refuse the same change in the third place of a request if the agent did not run `ast-grep` for this request.
- **FR-009**: A refusal MUST name these steps together with the other missing steps. It MUST tell which tool, for which language, and how to use it.
- **FR-010**: The three agents MUST have the same behavior, except for the differences that the constitution permits.
- **FR-011**: The constitution MUST contain the new rule before the hook code changes, and the owner MUST approve its text.
- **FR-012**: The check before an edit MUST stay below the time limit of the constitution.
- **FR-013**: The other codes MUST NOT change their decisions.

### Key Entities

- **Language**: a group of file types and its tool: language server and type checker.
- **Use of a tool**: a call in this request that operated, with its language.
- **Same change**: the words that an edit removes and adds, without the equal text around them.
- **Place**: a file and the text that the edit replaces.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Each acceptance scenario has a test that fails without the new behavior.
- **SC-002**: On the real sessions of this computer, each new refusal or reminder is correct after an examination by hand. Each wrong one has a known limit.
- **SC-003**: One step is sufficient to continue after each refusal.
- **SC-004**: The check before an edit takes less than 3 seconds.
- **SC-005**: All existing hook tests pass without a change of their expected decisions for the other codes.

## Assumptions

- The hook shows that the agent used the tool. It does not show that the agent read the result or found all uses.
- The languages are the three groups that the owner named. More languages need a new decision.
- File types that the hooks do not know as code today, for example `.cc` and `.mts`, stay out.
- The rule for bug corrections in the global rules does not change. It asks for more than a hook can check.
- A change of the same text with a script does not need `ast-grep`. The hook cannot see the places in it.
- The hook cannot separate two sessions in one folder. This limit is known from feature 008.
