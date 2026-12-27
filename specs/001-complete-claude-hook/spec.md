# Feature Specification: Complete the Claude Code hook

**Feature Branch**: `001-complete-claude-hook` (not created, the work was on `main`)

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Thôi hoàn thiện Claude hook đi rồi đồng bộ qua không muộn"

## Background

[Constitution](../../.specify/memory/constitution.md) 1.1.0 passed in the simulated Claude session. The logs of real Claude sessions on 2026-12-27 show that the hook still causes problems in real use:

| Observation in the log | Number | Result |
|---|---|---|
| Refusal because of missing graphify, for a command that only ran tests and wrote to the temporary folder | 2 of 6 refusals | Wrong refusal |
| Refusal because of a missing design guide, for an edit of a test script. The script had the name of a slide library in a string | 1 of 6 | Wrong refusal |
| Reminder "no passed test", although the tests passed. The doctor failed because Codex was not installed again | 2 of 4 reminders at the end of a turn | Wrong about the tests. One of the two was correct about a diff that was not read |
| Reminder to remove 219 comments in scripts that the official tool made for Spec Kit | 1 reminder, after this table was written | Wrong reminder |
| Reminder "no passed test" when the test suites ran in parallel. The results went to files before the summary line | The same reminder | Wrong reminder |
| The end of the turn took 26 to 27 seconds after a hook change | 2 | Slow, but in the limit |

## Clarifications

### Session 2026-12-27

- Q: What must the hook do if it is not sure that a command changes project code? → A: Refuse if the name of a code file is in a script that writes files, or on the line that starts that script. If the name is in another part of the command, let it pass. Check again at the end of the turn.
- Q: After compaction, must Claude read `spec.md` and `tasks.md` again before it edits code? → A: Yes. Read the two files again after each compaction.
- Q: What evidence from a real Claude session is necessary to call the Claude hook complete? → A: One sample session for the main rules. For the other rules, use the log of daily work.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - No wrong refusal of permitted work (Priority: P1)

The owner gives work to Claude. Claude runs tests, reads files, writes temporary files or edits code with a design name in a string. The hook does not ask for steps that do not apply.

**Why this priority**: The constitution says that a wrong refusal is as bad as a missed error. Half of the refusals in the real log were wrong. Each time, Claude had to send a long command again.

**Independent Test**: Play the commands from the log that were wrongly refused. They must pass. Then play the commands that were correctly refused. The hook must still refuse them.

**Acceptance Scenarios**:

1. **Given** no graphify query in a large project, **When** Claude runs tests, **Then** the command passes immediately. Claude writes only to the temporary folder.
2. **Given** the design guide was not read, **When** Claude edits a script, **Then** the hook does not ask for the guide. The script has a slide library name in a string.
3. **Given** the design guide was not read, **When** Claude really runs a slide script, **Then** the hook still refuses the command.
4. **Given** no graphify query in a large project, **When** a shell command changes project code, **Then** the hook still refuses it.
5. **Given** no graphify query in a large project, **When** a script writes to an unknown file, **Then** the hook looks for code file names. If a name is in the script or on the line that starts it, the hook refuses.

---

### User Story 2 - The end of the turn reminds only about work for Claude (Priority: P1)

The owner completes the Claude hook first and syncs Codex later, on purpose. If the tests passed and Claude read the full diff, the turn can end. Work for the owner, such as the installation and approval of the Codex hook, is in a separate report.

**Why this priority**: Until the sync, each hook change makes the doctor fail for Codex. Without a correction, Claude gets a wrong reminder in each turn with a hook change.

**Independent Test**: Change the hook code while the Codex installation is old. Run all tests, read the diff and end the turn.

**Acceptance Scenarios**:

1. **Given** only items for the owner are open, **When** Claude completed the tests and the diff, **Then** the turn ends without a reminder.
2. **Given** an item about hook behavior fails, **When** Claude ends the turn, **Then** the hook reminds and names the item.
3. **Given** a project setup tool made files with comments, **When** Claude ends the turn, **Then** the hook does not remind about those comments.
4. **Given** parallel suites print a pass for each suite, **When** Claude ends the turn, **Then** the run counts as a passed test. If a suite fails, it does not count.
5. **Given** the owner runs the doctor, **When** the Codex installation is old, **Then** the doctor still shows that item and who must do what.

---

### User Story 3 - One refusal names all missing steps (Priority: P2)

After a refusal, Claude does all steps and sends the command again exactly one time.

**Why this priority**: At this time, the hook reports research for a new request separately, after the other steps. One edit can get two consecutive refusals for two different reasons.

**Independent Test**: Make a session without the skills and without research for a new request. Edit code and count the refusals.

**Acceptance Scenarios**:

1. **Given** a new request without research after compaction, **When** Claude edits code, **Then** one refusal names the two skills and the research.
2. **Given** Claude did all these steps, **When** it sends the command again, **Then** the command passes.

---

### User Story 4 - Evidence from a real Claude session (Priority: P2)

The owner has evidence from a real Claude Code session, not only from a simulated session.

**Why this priority**: The doctor simulates the events. Thus it does not see a change in the data that Claude Code sends to the hook. This was the largest open uncertainty of the earlier work.

**Independent Test**: Run a real Claude session on a temporary sample project. Compare the hook log with the work of that session.

**Acceptance Scenarios**:

1. **Given** the sample project, **When** a real Claude session does the four actions below, **Then** the log shows four results in sequence. They are a refusal, a pass, a refusal because of a comment and a reminder about tests.
   - It edits code while a step is missing.
   - It does the steps and edits again.
   - It adds a comment.
   - It ends the turn without a test.
2. **Given** that session is complete, **When** the owner reads the audit of the log, **Then** each call has its log lines and no hook failed.

---

### User Story 5 - Ready for the sync to Codex and agy (Priority: P3)

When the Claude part is complete, the owner has a short list of the changed behavior. The list shows if Codex and agy have each change.

**Why this priority**: The owner wants one sync, not many installations and approvals of the Codex hook.

**Independent Test**: Compare the list with the doctor result of each agent.

**Acceptance Scenarios**:

1. **Given** the Claude part is complete, **When** the owner opens the list, **Then** each changed behavior has a separate status for Codex and agy.

### User Story 6 - Claude knows the requirements and the open work of the feature (Priority: P2)

Before Claude edits code of a Spec Kit feature, it reads the requirements and the task list.

**Why this priority**: The owner selected the strictest level on 2026-12-27. Codex and agy follow at the sync.

**Independent Test**: Make a sample project with a feature. Try a code edit after each file is read.

**Acceptance Scenarios**:

1. **Given** the feature has the two files, **When** Claude read only one file and edits code, **Then** the hook refuses and names the missing file.
2. **Given** Claude read the two files, **When** it edits code, **Then** the edit passes.
3. **Given** the feature has no `tasks.md`, **When** Claude read `spec.md` and edits code, **Then** the edit passes.
4. **Given** Claude read the two files, **When** it edits code after compaction, **Then** the hook refuses. The edit passes after Claude reads the two files again.

### Edge Cases

- One command runs tests and changes project code: the hook must still refuse if a step is missing.
- A script writes to an unknown file: look for the name of a project code file. If it is in the script or on its start line, refuse. If the name is only in another part of the command, let it pass. If code really changes, the end of the turn must find it.
- A new feature has `spec.md` but no `tasks.md`: ask only for `spec.md`. When `tasks.md` appears later, the next code edit also needs that file.
- One command writes a slide script to a file, and the next command runs it. One of the two commands must still need the design guide.
- An item for the owner and a behavior item fail together: remind about the behavior item.
- The doctor takes too much time or fails: remind. This is not a pass.
- Compaction occurs during a request: Claude must read the two skills, `spec.md` and `tasks.md` again. The request does not become a new request.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The hook MUST let a command pass if it runs tests, reads, or writes to the temporary folder. This also applies if the command contains the name of a project code file. There is one exception, for a script that writes to an unknown file. The name of a code file can be in the script or on its start line. If a step is then missing, the hook MUST refuse.
- **FR-002**: The hook MUST ask for the design guide only if a user interface or a presentation document is really made or changed. A library name in a string is not sufficient.
- **FR-003**: Each code edit and each design task that the hook correctly refused MUST still be refused after FR-001 and FR-002.
- **FR-004**: If a command that passed because of FR-001 changes project code, the hook MUST find this at the end of the turn.
- **FR-005**: The doctor result MUST show behavior failures separately from items that wait for the owner.
- **FR-006**: If only items for the owner are open, the hook MUST NOT remind at the end of the turn. The full doctor run MUST count as a passed test.
- **FR-014**: The hook MUST NOT ask for the removal of comments in files that a project setup tool made. It MUST still remind about comments that Claude wrote.
- **FR-015**: Parallel tests MUST count as passed if the command prints a pass for each suite. They MUST NOT count if a suite fails or a result is missing.
- **FR-007**: The doctor result MUST still show the items for the owner, with the necessary action.
- **FR-008**: If more than one step is missing, also research for a new request, the hook MUST name all of them in one refusal.
- **FR-009**: If the project has a Spec Kit feature, Claude MUST read `spec.md` and `tasks.md` of the active feature before a code edit. The hook does not ask for a file that does not exist. A read of `plan.md` alone or a speckit command alone is not sufficient. After each compaction, Claude MUST read these files again before the next code edit.
- **FR-010**: One real Claude session on a sample project MUST show four results. They are a refusal for a missing step and a pass after the steps. The other two are a refusal because of a comment and a reminder about tests. If one is missing, the feature is not complete. The other GATE, PASS, PROOF, STOP, START and SAFE codes MUST be compared with the log of daily work. If a code was not seen, write the reason.
- **FR-011**: There MUST be a sync list with each changed behavior and its status in Codex and agy.
- **FR-012**: Each new or changed behavior MUST be in the constitution and have a scenario in the doctor before it is complete.
- **FR-013**: This work MUST NOT install or approve the Codex hook. It MUST NOT break an item that passes for Codex and agy.

### Key Entities

- **Refusal**: a command that the hook stopped, the missing steps, and if the refusal was correct.
- **Reminder at the end of the turn**: the open checks when Claude wants to end the turn.
- **Item for the owner**: an open item that only the owner can complete, for example an installation or approval.
- **Sync list**: the changed behavior and the status of each agent.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Play the 3 wrong refusals from the log. All 3 pass. Each scenario that must be refused is still refused.
- **SC-002**: If only items for the owner are open, there are 0 reminders at the end of the turn.
- **SC-003**: An edit with more than one missing step gets exactly 1 refusal. It passes after the steps.
- **SC-004**: All doctor items about behavior pass for the three agents. For Claude, the item about the live installation also passes.
- **SC-005**: The real Claude session has 0 calls without a log line and 0 failed hooks.
- **SC-006**: The check before a command takes less than 3 seconds. The end of the turn takes less than 2 seconds if the hook did not change, and less than 30 seconds after a hook change.
- **SC-007**: The sync list has each behavior that changed in this feature.

## Assumptions

- "Complete" means that the wrong refusals and reminders in the log are gone, and that there is evidence from a real session. There are no new rules for Claude, except FR-009, which the owner selected.
- The sync is separate work after this feature. The shared code can change the behavior of agy immediately, because agy runs from the repo. Codex keeps its installed copy until the sync.
- The real Claude session runs on a temporary sample project. It uses a small part of the usage limit of the Claude account.
- Out of scope: mouse actions in a design app, the quality of research sources, and a refusal before a script file changes code. The end of the turn still finds the last case.
- A change to the constitution for FR-012 is part of this request of the owner.
