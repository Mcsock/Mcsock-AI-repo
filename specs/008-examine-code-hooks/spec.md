# Feature Specification: Examine the hooks for code work

**Feature Branch**: `008-examine-code-hooks` (not created, the work is on `main`)

**Created**: 2026-12-28

**Status**: Draft

**Input**: User description: "Examine the important hooks for code work: GATE-SKILL, START-SKILL, GATE-RESEARCH, STOP-TEST, STOP-COMMENT and STOP-SOURCE. Compare the constitution, the hook code of each agent and the log of real sessions. Correct only a defect that has evidence. Decide about a new rule for the code tools: the language server and `ast-grep`."

## Background

Six codes control code work. No spec examined them fully. The owner says that the hooks operate well, and that a correction needs evidence.

We compared the six codes with real sessions on commit `8e8833fad`. Refusals from before the evening of 2026-12-27 come from the older hook set, thus they are not evidence.

| Finding | Evidence |
|---|---|
| D1. A read of a routing file of this repo counts as research | On 2026-12-27 at 22:53:25, session `3d2c073c` edited `scripts/sync-upstream.ps1`. The only "research" for that request was a read of `tools/CONTEXT.md`. The constitution says that the code of the project itself is not research |
| D2. A shell command counts as research because its output has a path of a library | `cat > $S/file.py` writes a file. If the output of the command has a line of an error report with a library path, the hook counts a read of that library. In all session files on this computer, 53 commands counted in this way. One of them read a library |
| D3. A correct test run does not count if it runs in parallel with `check-icm.ps1` | On 2026-12-28 at 08:43:43, session `3d2c073c` got a reminder about tests. All 33 tests passed after the last edit |
| D4. A document in the output cancels a passed test | On 2026-12-28 at 09:43:29, session `d9751e5b` got a reminder about tests. One command ran a test and then showed a document with the text "188 errors of the type checker". The hook read that text as a failed test |
| D5. A change of only punctuation in a document is not seen (GATE-STE, not one of the six codes) | Feature 003 decided to compare words and punctuation. Commit `7fb9aedfe` gave the same name to a second pattern, which has no punctuation. The second pattern replaced the first one |
| L1. A line `Nguồn cũ:` in the same message as the edit does not count | On 2026-12-28 at 08:44:12, session `3d2c073c` got a refusal. Claude Code writes a message to the session file only when the full message is complete. In two measurements, this took 11 seconds and more than 20 seconds |
| L2. Stop reminds about files that another session changed | Session `bd9279dc` got four such reminders on 2026-12-28. In three of them, a command of that session ran at the same time as the change |

## Clarifications

### Session 2026-12-28

- Q: Which corrections are in this feature? → A: All defects with evidence: D1 to D4, and one more sentence in the refusal for research. The meaning of each code stays the same.
- Q: Is the new rule for the language server and `ast-grep` in this feature? → A: No. It is feature 009. It stays in `todo.md`.
- Q: When does that rule require `ast-grep`? → A: Only when the agent changes the same code pattern in many places.
- Q: Which other changes does the owner permit? → A: The row for 008 in `specs/CONTEXT.md` and the correction of D5. The constitution, `AGENTS.md` and `personal-config/` do not change.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Each code has a result with evidence (Priority: P1)

The owner wants to know if each of the six codes does what the constitution says, in each agent.

**Why this priority**: This is the request. "No defect found" with evidence is a good result.

**Independent Test**: Read the table in the research document. Each code has a result for each agent, and each result names its evidence.

**Acceptance Scenarios**:

1. **Given** a code, **When** the owner reads its row, **Then** the row shows the rule, the behavior in each agent and the evidence.
2. **Given** a code without a defect, **When** the feature is complete, **Then** its hook code did not change.
3. **Given** a result that has only a simulated event as evidence, **When** the owner reads the row, **Then** the row tells this.

---

### User Story 2 - Only real research opens the edit of code (Priority: P1)

The agent reads files of the project, or it writes its own script. Then it edits code. The hook refuses, because the agent looked up nothing outside the project.

**Why this priority**: This defect silently disables GATE-RESEARCH and a part of STOP-SOURCE. The owner sees no message.

**Independent Test**: Play the commands of the real sessions. Compare the result with a decision by hand.

**Acceptance Scenarios**:

1. **Given** a request with only a read of `tools/CONTEXT.md`, **When** the agent edits code, **Then** the hook refuses the edit.
2. **Given** a command that writes `$S/file.py` and shows an error report with a library path, **When** the agent edits code, **Then** the hook refuses the edit.
3. **Given** a command that reads a library file through a variable, **When** the agent edits code, **Then** the edit passes.
4. **Given** a read of a file in a vendored repo, or a search in its folder, **When** the agent edits code, **Then** the edit passes.

---

### User Story 3 - A passed test is seen as passed (Priority: P2)

The agent runs the tests after the last edit, and they pass. Stop does not remind about tests.

**Why this priority**: An incorrect reminder costs one more test run. It does not hide a defect.

**Independent Test**: Give the test check the output of the two real commands.

**Acceptance Scenarios**:

1. **Given** test suites and `check-icm.ps1` in parallel, **When** all of them pass, **Then** the run counts as passed.
2. **Given** the same command, **When** a suite or `check-icm.ps1` shows no pass, **Then** the run does not count as passed.
3. **Given** a passed test and the text "188 errors of the type checker" in one output, **When** the turn ends, **Then** the test is passed.
4. **Given** an output with "2 errors" from a test tool, **When** the turn ends, **Then** the test counts as failed.

---

### User Story 4 - A refusal tells the correct next step (Priority: P3)

The agent wrote the line `Nguồn cũ:` in the same message as the edit. The hook cannot see it. The refusal tells the agent to send the same edit again.

**Why this priority**: The agent already does this in most cases. The text removes a wrong conclusion.

**Independent Test**: Read the text of the refusal.

**Acceptance Scenarios**:

1. **Given** a refusal for research, **When** the agent reads it, **Then** it knows that a line in the same message is not visible yet.

### User Story 5 - A change of punctuation in a document is seen (Priority: P3)

The agent changes only punctuation in a document. The hook asks for the STE100 skill, as feature 003 decided.

**Why this priority**: The defect is small, but the behavior is different from the decision of the owner.

**Independent Test**: Compare two texts that are different only in punctuation.

**Acceptance Scenarios**:

1. **Given** a document, **When** an edit adds only a semicolon, **Then** the hook sees new text.
2. **Given** a document, **When** an edit only marks a checkbox, **Then** the hook sees no new text.

### Edge Cases

- A command sets a variable and reads a library file through it. The hook knows the value, thus it does not need the output.
- A command reads files through a variable of a loop. The hook does not know the value. Only an output path with the same end as the command counts.
- A `CONTEXT.md` that is in a vendored repo is not a routing file of this repo. A read of it counts.
- `check-icm.ps1` runs alone. Its result counts as before this feature.
- `check-icm.ps1` prints more than one line `[PASS]`. All of them together are one passed suite.
- Two sessions in one folder run commands at the same time. The hook cannot know which session changed a file.
- A message can contain a long edit after the line `Nguồn cũ:`. A longer wait does not help, because the check must take less than 3 seconds.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The research document MUST have one row for each of the six codes. Each row MUST show the text of the constitution, the behavior in each agent and the evidence from real sessions.
- **FR-002**: A code without a defect MUST keep its hook code and its text.
- **FR-003**: A read of a file that is directly in a shelf folder of this repo MUST NOT count as research. Examples are `tools/CONTEXT.md` and `skills/CONTEXT.md`.
- **FR-004**: A read or a search in a vendored repo MUST continue to count as research.
- **FR-005**: If a shell command names a file through a variable with a known value, the hook MUST use that value. It MUST NOT use the output of the command.
- **FR-006**: If the value is not known, a path in the output MUST count only if its end agrees with the word in the command.
- **FR-007**: A run of `check-icm.ps1` that shows its `[PASS]` lines MUST count as one passed suite in a parallel run.
- **FR-008**: The text "errors of" with a number before it MUST NOT count as a failed test.
- **FR-009**: The refusal for research MUST tell that a line `Nguồn cũ:` in the same message as the edit is not visible yet.
- **FR-010**: The guide to the hooks MUST describe L1 and L2 with their measured cause.
- **FR-011**: The corrections MUST apply to Claude Code, Codex and Antigravity, if the agent uses the same check.
- **FR-012**: Each correction MUST have a test that fails without it.
- **FR-013**: The check of a document MUST see a change of only punctuation. The search for names MUST NOT change.
- **FR-014**: The meaning of a code MUST NOT change without the approval of the owner.

### Key Entities

- **Code**: one rule of the constitution with a name, for example GATE-SKILL.
- **Research**: a completed call that looked at something outside the project.
- **Test run**: one command that starts one or more suites, with its result.
- **Session file**: the record that the agent keeps of a session.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of the six codes have a result with evidence for each agent.
- **SC-002**: In all session files on this computer, each command that counts as research only through a path was examined by hand. After the correction, no real research is lost, and a maximum of two incorrect commands stay.
- **SC-003**: The two real test runs of D3 and D4 count as passed.
- **SC-004**: Each defect D1 to D5 has a test that fails without the correction.
- **SC-005**: The check before an edit continues to take less than 3 seconds.
- **SC-006**: The hook doctor and its option `--prove` show no failure.

## Assumptions

- Session files and the log are data of the owner. We read them and do not change them.
- The removal of a rule because of its reminders is not in this feature. That review starts on 2027-01-03.
- The check of `demolab` is not in this feature.
- The rule for the language server and `ast-grep` is not in this feature. The answers of the owner are in `todo.md`.
