# Feature Specification: Load asd-ste100 before a document edit

**Feature Branch**: `003-enforce-ste-documents` (not created, the work is on `main`)

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Build the hooks for the constitution codes GATE-STE and STOP-STE in constitution 5.1.0 for Claude Code, Codex and Antigravity. An agent must load the skill asd-ste100 before it edits a document. The six other codes without a hook are out of scope."

## Background

[Constitution](../../.specify/memory/constitution.md) 5.1.0 has two new codes without a hook: `GATE-STE` and `STOP-STE`. The constitution defines "document", "load" and the permitted differences between the agents. This spec does not repeat the definitions.

The owner wrote the rule "load `asd-ste100` before you write a document" in the global rules and in `AGENTS.md`. Agents ignored the same type of rule for other skills. The linter in `check-icm.ps1` finds an incorrect document only in this repo. It does not find a document in another language.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The agent loads the skill before it edits a document (Priority: P1)

An agent starts to write a document. The hook stops the edit and names the skill. The agent loads the skill and sends the edit again. After that, the hook does not stop a document edit in the same session.

**Why this priority**: The owner wants agents to load a skill at the step that needs it. A written rule alone was not sufficient.

**Independent Test**: In a new session, edit an `.md` file of a Git project. Load the skill. Send the same edit again.

**Acceptance Scenarios**:

1. **Given** the session did not load the skill, **When** the agent edits a document, **Then** the hook refuses and names the skill.
2. **Given** a refused edit, **When** the agent sends the same edit again without a load, **Then** the hook refuses again.
3. **Given** the session loaded the skill, **When** the agent edits a document, **Then** the edit passes. This also applies to a later request of the same session.
4. **Given** the load failed, **When** the agent edits a document, **Then** the hook refuses.
5. **Given** the agent only read the `SKILL.md` in Claude Code, **When** it edits a document, **Then** the hook refuses.
6. **Given** the owner typed the `/` command of the skill in Claude Code, **When** the agent edits a document, **Then** the edit passes.
7. **Given** Codex or Antigravity read the full `SKILL.md`, **When** the agent edits a document, **Then** the edit passes. If it read only a part, the hook refuses.
8. **Given** one edit call changes code and a document, **When** research and the load are both missing, **Then** one refusal names the two steps. Only Codex has such a call, because the edit tools of the other two agents change one file.

---

### User Story 2 - The hook finds an incorrect document at the end of the turn (Priority: P1)

An agent changed a document with any method. At the end of the turn, the hook checks only the lines that changed. It names the errors one time, together with the other open items.

**Why this priority**: The first story does not see a shell command that writes a file. It also does not show that the agent obeyed the skill.

**Independent Test**: Change a document with a shell command and end the turn. Do this with a correct text, a text with a semicolon and a Vietnamese text.

**Acceptance Scenarios**:

1. **Given** the turn changed a document and the session did not load the skill, **When** the turn ends, **Then** the hook reminds. The method of the change is not important.
2. **Given** a changed line has a hard violation, **When** the turn ends, **Then** the hook names the file, the line and the rule.
3. **Given** an old violation is in a line that did not change, **When** the turn ends, **Then** the hook does not name it.
4. **Given** a changed line has Vietnamese text, **When** the turn ends, **Then** the hook names the file and the line.
5. **Given** the Vietnamese text is a quote, code or a fixed label, **When** the turn ends, **Then** the hook does not name it.
6. **Given** the session loaded the skill and the changed lines are correct, **When** the turn ends, **Then** the hook shows nothing.
7. **Given** the hook reminded one time, **When** the turn ends again, **Then** the hook shows nothing.
8. **Given** a change in this repo, **When** `STOP-ICM` and `STOP-STE` find the same violation, **Then** the reminder contains it only one time.

---

### User Story 3 - No interruption for other work (Priority: P2)

The agent marks a task as complete, removes a paragraph or edits a file that is not a document. The hook does not stop it.

**Why this priority**: The owner removed an earlier hook set because it refused too much.

**Independent Test**: In a session without the skill, do each edit in the list below. No refusal and no reminder must occur.

**Acceptance Scenarios**:

1. **Given** the skill is not loaded, **When** an edit only changes a checkbox, **Then** the edit passes and the hook does not remind.
2. **Given** the skill is not loaded, **When** an edit only removes text, **Then** the edit passes and the hook does not remind.
3. **Given** the skill is not loaded, **When** the agent edits an `.md` file that Git ignores, **Then** the edit passes.
4. **Given** the skill is not loaded, **When** the file is not in a Git project, **Then** the edit passes.
5. **Given** an upstream file, **When** the agent edits it, **Then** `GATE-STE` does not apply. `GUARD-UPSTREAM` still applies.
6. **Given** the skill is not installed, **When** the agent edits a document, **Then** the edit passes. The hook writes this to the log and tells the user one time.

### Edge Cases

- **A document moves to a new name, or a paragraph moves to another document**: no text is new. The hook does not remind.
- **The owner had changes in the same document before the request**: only the lines of this turn count.
- **The agent commits during the turn**: the hook still sees the changed lines.
- **A turn started with the older hook code**: the hook has no old lines for that document. It does not check the document in that turn.
- **The hook cannot read the transcript**: the edit passes, and the log shows `blind`.
- **The linter fails or is missing**: the hook does not remind about violations. The log shows the failure.
- **A run that Claude started in Antigravity**: the two codes apply if the run can edit files. In a read-only run, no STOP code applies.
- **A person with a Vietnamese name**: a name is not Vietnamese text.
- **A French or German word such as "café"**: this is not Vietnamese text.
- **The owner wants a document in another language**: the hook cannot know this. It reminds one time, and the agent gives the reason in the reply.

## Requirements *(mandatory)*

### Functional Requirements

**Before a file edit (`GATE-STE`)**

- **FR-001**: The system MUST refuse a document edit if the session did not load `asd-ste100`. The same call sent again MUST also be refused.
- **FR-002**: One load MUST be sufficient for the full session. A failed load MUST NOT count.
- **FR-003**: The refusal MUST name the skill and the way to load it. If research is also missing for the same call, one refusal MUST name the two steps.
- **FR-004**: An edit that only removes text or changes a checkbox MUST pass.
- **FR-005**: These files MUST NOT count: a file that Git ignores, an upstream file and a file outside a Git project. In this repo, a file that `check-icm.ps1` does not check MUST NOT count.
- **FR-006**: If the skill is not installed, the edit MUST pass. The hook MUST write this to the log and tell the user one time in each session.

**End of the turn (`STOP-STE`)**

- **FR-007**: The system MUST find each document that the turn changed, with any method, also in a commit. A change that FR-004 or FR-005 describes MUST NOT count.
- **FR-008**: If the turn changed a document and the session did not load the skill, the hook MUST remind and name the documents.
- **FR-009**: The hook MUST report a hard violation of the linter only if it is in a changed line. The rule `synonym-rotation` and the advisory rules MUST NOT count.
- **FR-010**: The hook MUST report a changed line that has Vietnamese text. Quotes, code and the fixed labels `Nguồn:`, `Nguồn cũ:` and `Chưa nạp:` MUST NOT count.
- **FR-011**: These items MUST be part of the one reminder of the turn. If `STOP-ICM` finds the same violation, the reminder MUST contain it one time.

**General**

- **FR-012**: The two codes MUST operate in Claude Code, Codex and Antigravity with the same scenarios. The only differences are the lines in section VI of the constitution.
- **FR-013**: The log MUST show which code refused or reminded. It MUST NOT contain text of a document.
- **FR-014**: The current codes MUST keep their behavior. Hook failures MUST NOT stop the work.
- **FR-015**: The hook guides MUST describe the two codes and their known limits.

### Key Entities

- **Document edit**: the path, the old text and the new text of one edit call.
- **Load**: the session and the skill. It is valid for the full session.
- **Changed line**: a line of a document that has text which was not in the changed documents at the start of the turn.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Each acceptance scenario has a test for each agent, except for the differences in the constitution.
- **SC-002**: If one new behavior is broken on purpose, a minimum of one test fails. This is true for 100% of the new behaviors.
- **SC-003**: A session that loads the skill at the start and writes correct documents gets 0 refusals and 0 reminders from the two codes.
- **SC-004**: The check before an edit takes less than 3 seconds.
- **SC-005**: The current documents of this repo cause 0 Vietnamese findings.
- **SC-006**: The check that each code has a test names only the six codes that are out of scope.

## Assumptions

- The skill in the user folder of each agent is the installed skill. The skill has its linter in its `scripts` folder.
- If the skill is not installed, `STOP-STE` does not ask for a load, because a load is not possible. It still finds Vietnamese text.
- A load by a subagent is a load in the session. The current research rule does the same.
- A quote is text between double quotation marks or in a block quote. A single quotation mark can be an apostrophe, thus it does not count.
- To keep names out, a Vietnamese word counts only if it starts with a lower case letter and has a letter that only Vietnamese uses. A line that has only words without such letters can stay hidden.
- Codex and Antigravity give the output of a read command to the hook. The hook compares it with the file to know if the read was full.
- A document in the temporary folder counts only if that folder is in a Git project, as the constitution says.

**Dependencies**

- Codex runs an installed copy of the hooks. After the work, the owner must install it again and approve it in `/hooks`.

**Out of scope**

- The codes START-NAMED, GATE-SKILL, GATE-ICM, GATE-NAMED, STOP-ICM-LOAD and STOP-NAMED.
- A change to the constitution, the linter or the skill.
- A check that the agent obeyed the lexical rules of ASD-STE100.
