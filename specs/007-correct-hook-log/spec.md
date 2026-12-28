# Feature Specification: Correct the hook log and its audit

**Feature Branch**: `007-correct-hook-log` (not created, the work is on `main`)

**Created**: 2026-12-28

**Status**: Complete

**Input**: User description: "Correct the hook log and its audit. A refusal that has more than one missing step is recorded under only the first step. The owner decides on the other log defects in `PROGRESS.md`. Old log files stay readable. Do not change the decision of any rule."

## Background

The hooks refuse an edit if a step is missing. They record each run in a log. The audit reads the log, and the owner uses its result to keep, correct or remove a rule. Thus an incorrect label in the log can cause an incorrect decision about a rule.

We examined each defect on commit `0f84ad09c`, with simulated records and with the real log of this computer (888 events):

| Defect | Evidence on 2026-12-28 |
|---|---|
| D1. The log names only the first missing step as the rule | Three real refusals have more than one missing step: one of Claude Code, one of Codex and one of Antigravity. The one of Claude Code has the label `named`, but `icm-architect` and `asd-ste100` were also missing. The three agents use the same code |
| D2. The audit counts a refusal under that one label | The counts for each project do not show the other missing steps |
| D3. The audit does not find some loops | Three refusals in sequence for `named` give no LOOP if `research` was also missing in the first one |
| D4. The audit reports a loop that is not there | Three requests, each with one refusal and then a permitted edit of a document, give a LOOP |
| D5. The hook doctor says that GATE-SKILL refused in a real session | That refusal came from the older hook set, which had other rules. The current GATE-SKILL never refused in a real session |
| D6. A failed log write shows no message | With a log folder that cannot be made, the hook operates as usual. The owner sees nothing, and the log has a gap |
| D7. The audit does not find a missing SessionStart | A real session of Antigravity on 2026-12-27 has no log line at all. It has no edits, thus the audit does not name it |
| D8. The audit does not find a missing Stop in a turn without code edits | Three real turns had no Stop: one that the owner interrupted, one that still ran, and one of the internal memory session of Codex. The audit names none of them, and it cannot tell them from a real gap |
| D9. The audit does not read a moved config folder | With `CLAUDE_CONFIG_DIR`, the audit finds zero edits in a session that has one. The hooks use that variable |

## Clarifications

### Session 2026-12-28

- Q: Must a failed log write show a message? → A: Yes, one message for each session. SAFE-LOG of the constitution gets this rule.
- Q: Must the audit find a missing SessionStart, and a missing Stop in a turn without code edits? → A: Yes, the two. It does not name a turn that the user interrupted.
- Q: Must the audit read a moved config folder? → A: Yes. It reads the folder of the variable and also the usual folder.
- Q: Which protected documents can change? → A: SAFE-LOG in the constitution (version 9.0.0) and the row for this feature in `specs/CONTEXT.md`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Each missing step has its correct count (Priority: P1)

The owner reads the audit to judge a rule. Each refusal counts for each step that was missing, not only for the first one.

**Why this priority**: The review of the rules starts on 2027-01-03. An incorrect count can keep a bad rule or remove a good one.

**Independent Test**: Give the audit a log that has a refusal with three missing steps. Compare the counts with the log.

**Acceptance Scenarios**:

1. **Given** a refusal with three missing steps, **When** the audit runs, **Then** it shows one refusal and one count for each step.
2. **Given** the same edit, **When** Claude Code, Codex or Antigravity refuses it, **Then** the log has the same steps in the same form.
3. **Given** a refusal for an upstream file, **When** the audit runs, **Then** it counts the refusal under `upstream`.
4. **Given** a log file from before this feature, **When** the audit runs, **Then** it counts each missing step of that file also.
5. **Given** a log file from the older hook set, **When** the audit runs, **Then** it shows the label of that time. The hook doctor does not count that refusal for a current code.

---

### User Story 2 - A loop in the audit is a real loop (Priority: P1)

The owner opens each LOOP by hand, because it can be a false refusal. The audit names a loop if the same step stopped the agent three times in sequence, and only then.

**Why this priority**: A loop that the audit does not show is a defect that the owner does not find. A false loop wastes the time of the owner.

**Independent Test**: Give the audit a sequence of refusals and permitted edits. Compare the result with the expected loop.

**Acceptance Scenarios**:

1. **Given** three refusals in sequence that all have the missing step `named`, **When** the first one also has `research`, **Then** the audit shows one LOOP for `named`.
2. **Given** three refusals in sequence with the same two missing steps, **When** the audit runs, **Then** it shows one LOOP that names the two steps.
3. **Given** three requests with one refusal for `named` in each, **When** the audit runs, **Then** it shows no LOOP.
4. **Given** a permitted edit of a document between two refusals for `research`, **When** the audit runs, **Then** the count for `research` continues.

---

### User Story 3 - The owner sees that the log has a gap (Priority: P2)

The hook cannot write to the log, for example because the disk is full. The owner sees one message. The hook still makes its decision.

**Why this priority**: Without the message, the owner thinks that the data is complete. The defect is rare.

**Independent Test**: Put a file where the log folder must be. Play the events of a session.

**Acceptance Scenarios**:

1. **Given** a log that cannot be written, **When** a hook runs, **Then** the user sees one message for the session. The message names the log folder and the error.
2. **Given** the same log, **When** a hook refuses, permits or reminds, **Then** its decision and its text are the same as with a good log.
3. **Given** a log that can be written, **When** a hook runs, **Then** there is no new message.

---

### User Story 4 - The audit finds a session or a turn without its hooks (Priority: P2)

A session started while the hooks were installed, but the log has no SessionStart for it. Or a request has no Stop. The audit names the session and the time.

**Why this priority**: The review needs complete data. Now the audit finds a gap only if the turn has edits.

**Independent Test**: Make session files and a log with one gap of each type. Run the audit.

**Acceptance Scenarios**:

1. **Given** a session that started after the first log line of its agent, **When** the log has no SessionStart, **Then** the audit names it.
2. **Given** a session that started before the first log line of its agent, **When** the audit runs, **Then** it does not name the session.
3. **Given** a request without a Stop and one hour without a new event, **When** the audit runs, **Then** it names the request.
4. **Given** a request that the user interrupted, **When** the session file shows the interruption, **Then** the audit does not name a missing Stop for it.
5. **Given** a request that still runs, **When** the audit runs, **Then** it does not name a missing Stop.

---

### User Story 5 - The audit reads the folder that the agent uses (Priority: P3)

The owner moves the config folder of Claude Code or Codex with its variable. The audit finds the sessions there and also those in the usual folder.

**Why this priority**: This computer does not use the variables now.

**Independent Test**: Put a session file in a moved folder. Run the audit with the variable.

**Acceptance Scenarios**:

1. **Given** `CLAUDE_CONFIG_DIR` or `CODEX_HOME` names a folder, **When** the audit runs, **Then** it compares the edits of the sessions there with the log.
2. **Given** the same variable, **When** the usual folder also has sessions, **Then** the audit compares them also, and it counts no edit two times.
3. **Given** no such variable, **When** the audit runs, **Then** the result is the same as before.

### Edge Cases

- A refusal that has no list of missing steps (older files, or an upstream file) counts under its label.
- A subagent of Codex or Antigravity can have its own session file. Its log lines are in the session of its parent. Then it has no missing SessionStart.
- Codex starts an internal session for its memory. It has no session file, thus the audit does not name its missing Stop.
- A session can change its folder. A filter for one project MUST NOT cause a false missing Stop.
- A fork of a session copies old records. Its start is the time of its oldest record.
- The log keeps 60 days. A session whose first log lines are older than that has no false report.
- If the start line is written and the end line is not, the message shows and the audit names a CUT.
- If the hook cannot record that it showed the message, the message can show again. This is better than no message.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A refusal in the log MUST name all missing steps. It MUST NOT name one step as the only cause if there are more.
- **FR-002**: The three agents MUST write refusals in the same form.
- **FR-003**: The audit MUST count a refusal one time in the total, and one time for each missing step.
- **FR-004**: The audit MUST count sequential refusals for each step separately. It MUST show a maximum of one LOOP for one refusal, with all steps that reached three.
- **FR-005**: A permitted code edit MUST end the sequence of all steps. The step `named` applies to one request. Thus a new request MUST start a new sequence for `named`.
- **FR-006**: The hook doctor MUST count only refusals and reminders of the current rules as seen in a real session.
- **FR-007**: The audit and the hook doctor MUST read log files from before this feature. This feature MUST NOT change or remove a log file.
- **FR-008**: The decision and the text of each rule MUST NOT change.
- **FR-009**: If a log write fails, the user MUST see one message for each session. The message MUST have the log folder and the error. It MUST NOT have content of a file or a command.
- **FR-010**: The audit MUST name each session that started after the first log line of its agent and has no SessionStart in the log. If the audit already names that session for edits without a hook record, one line is sufficient.
- **FR-011**: The audit MUST name each request of a main session that has a session file and no Stop after the request. This applies if the session had no event for one hour, or if it has a later request. The audit MUST NOT name a request that the session file shows as interrupted.
- **FR-012**: The audit MUST read the sessions of the folder in `CLAUDE_CONFIG_DIR` and `CODEX_HOME`, and also those of the usual folders.
- **FR-013**: The guide to the hooks MUST describe the new fields, the new suspects and the limits that stay.

### Key Entities

- **Refusal**: one event before an edit with the decision "refused", its list of missing steps, and the evidence.
- **Step**: one thing that must be complete before an edit, for example `research`, `named` or a skill.
- **Suspect**: one line of the audit that a person must examine, with its type, time, session and detail.
- **Session file**: the record that the agent itself keeps. The audit compares it with the log.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the real log of this computer, the count of each step is equal to a count by hand, for 100% of the refusals.
- **SC-002**: Each defect D1 to D9 has a test that fails without the correction.
- **SC-003**: The result of each case of the hook doctor about the decision of a rule is the same before and after the feature.
- **SC-004**: 100% of the events of the real log that the audit could read before the feature stay readable.
- **SC-005**: A person examined each new suspect in the real log. Each one shows a real gap, or the guide tells why it can appear.
- **SC-006**: The time that the log adds to a usual call stays less than 5 ms.

## Assumptions

- The owner is the only user of the log and the audit.
- The review of the rules is not in this feature. It starts on 2027-01-03.
- `agent-doctor` and `sync-personal-config.ps1` with moved config folders are not in this feature.
- The log stays in the home folder, also with a moved config folder.
