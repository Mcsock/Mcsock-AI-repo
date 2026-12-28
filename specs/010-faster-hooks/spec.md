# Feature Specification: Faster hooks

**Feature Branch**: `010-faster-hooks` (not created, the work is on `main`)

**Created**: 2026-12-28

**Status**: Draft

**Input**: User description: "Make the hooks faster with small corrections. Read the session record one time in each hook run, skip vendored folders in the link check, and list the documents faster. No rule changes its decision, message or log line."

## Background

The owner asked to move the hooks to Rust and to measure first. We measured on 2026-12-28 in a clean copy of this repo. The session record had 18.8 MB.

| Event | Time | Where the time goes |
|---|---|---|
| End of a turn with changed code and documents | 9.4 s to 10.1 s | 6.3 s to 8.9 s for the check of this repo. The other parts are the session record and Git |
| First edit of a request, refused | 3.3 s | 1.8 s to read the same session record 18 times |
| Same edit again, refused | 2.4 s | The same cause, 12 times |
| Start of a request | 0.4 s | 0.34 s for Git |
| End of a turn with no change | 0.35 s | Git |

The full hook doctor took 450 seconds. It kept all 12 processor threads busy, because it starts some thousands of short programs. The report of the hook log took 4.3 seconds for 7 days.

In the hook log, the ends of turns in this repo use 607 of approximately 750 seconds of all hook time.

The [research](research.md) has the comparison with Rust. The owner selected the small corrections and not the port.

## Clarifications

### Session 2026-12-28

- Q: Which option do you select after the measurement? → A: The small corrections in the current language, not the port to Rust.
- Q: The hook doctor and the report of the hook log are also slow. Are they part of this feature? → A: Yes. The owner asked for it, because each change to a hook ends with a long wait.
- Q: Small corrections decrease the time of the doctor by only 10% to 15%. Do you want a fast mode that examines less? → A: Yes, for the time of a change. The full run stays necessary before a commit.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The end of a turn is faster (Priority: P1)

The agent changed a document of this repo and ends the turn. The owner waits for the checks. The wait becomes much shorter, and the checks find the same defects.

**Why this priority**: This wait is the largest part of all hook time.

**Independent Test**: End a turn with one changed code file and one changed document. Compare the time and the reminder with the earlier version.

**Acceptance Scenarios**:

1. **Given** a changed document without a defect, **When** the turn ends, **Then** the result is the same. The time is less than 60% of the earlier time.
2. **Given** a broken link in a document, **When** the check runs, **Then** it reports the same line as before.
3. **Given** a new document that is not in Git, **When** the check runs, **Then** it examines that document.
4. **Given** a document in a vendored folder, **When** the check runs, **Then** it does not examine that document, as before.

---

### User Story 2 - The first edit is faster in a long session (Priority: P1)

The agent sends the first edit of a request in a long session. The hook answers in the permitted time.

**Why this priority**: The hook now uses more than the 3 seconds that the constitution permits.

**Independent Test**: Send an edit with a session record of 18.8 MB. Measure the time.

**Acceptance Scenarios**:

1. **Given** a session record of 18.8 MB, **When** the agent sends the first edit, **Then** the hook answers in less than 2 seconds.
2. **Given** a step that enters the session record while the hook waits, **When** the hook looks again, **Then** the edit passes.
3. **Given** the same event, **When** the earlier and the new version examine it, **Then** the decision, the message and the log facts are equal.

---

### User Story 3 - The doctor and the log report are faster (Priority: P2)

The owner or the agent changed a hook and runs the hook doctor. The wait becomes shorter, and the doctor examines the same things.

**Why this priority**: It occurs only after a change to a hook. The owner asked for it.

**Independent Test**: Run the doctor and the report before and after the change on the same computer. Compare the times, the number of results and the text.

**Acceptance Scenarios**:

1. **Given** the same hooks, **When** the doctor runs, **Then** it plays the same cases and runs the same tests, with the same results.
2. **Given** the same log, **When** the report runs, **Then** its text is the same as before.
3. **Given** a break that the doctor puts into a hook, **When** the proof mode runs, **Then** the doctor finds that break, as before.
4. **Given** correct hooks, **When** the owner selects the fast mode, **Then** the doctor does the same cases and tests in less time.
5. **Given** the fast mode, **When** it ends, **Then** it tells that a full run is still necessary.

### Edge Cases

- Two cases of the doctor start with the same files. Each case must have its own project, and a change in one project must not enter the other one.
- In the fast mode, an event must not see data of an earlier event: variables, folders and modules.
- In the fast mode, a hook can fail or not stop. The doctor must report it and continue.
- A case starts with a project that is already in Git. The doctor must keep the Git data of that project.

- The session record becomes longer while the hook runs. The hook must read the new part.
- A test runs in the background and ends later. The result still counts.
- A failed call must count only for the rules that count failed calls.
- A subagent has its own session record. The hook reads each record one time.
- A document has a name with Vietnamese letters or a space. The check must do the same as before.
- A folder has a name that starts with a dot, or is a folder that the check skips. The check must not examine it, as before.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A hook run MUST read each session record only one time, if the record does not change during the run.
- **FR-002**: If the record changes during the run, the hook MUST read it again before its next decision.
- **FR-003**: The check of this repo MUST NOT examine the content of folders that it then ignores.
- **FR-004**: The check of this repo MUST examine the same documents as before, new documents included.
- **FR-005**: No rule MUST change its decision, message or log facts for the same event.
- **FR-006**: The three agents MUST get the same corrections.
- **FR-007**: The corrections MUST NOT need a new program on the computer.
- **FR-008**: The hook doctor MUST play each case and run each test that it had before. Without the fast mode, it MUST start the real registered command for each event.
- **FR-009**: The report of the hook log MUST give the same text for the same log.
- **FR-010**: The owner MUST get the times before and after, measured in the same conditions.
- **FR-011**: The doctor MUST have an optional fast mode. In this mode, a hook runs in a program that is already open. The mode MUST play the same cases and run the same tests. The tests that measure time and the examination of the installed hooks MUST still start real programs.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The end of a turn with one changed code file and one changed document takes less than 6 seconds. Before, it took 9.4 seconds or more.
- **SC-002**: The first edit with a session record of 18.8 MB takes less than 2 seconds. Before, it took 3.3 seconds.
- **SC-003**: All existing tests of the hooks and of the check pass, and no expected result in them changes.
- **SC-004**: For the recorded sessions of this computer, the earlier and the new version give equal results.
- **SC-005**: The report of the hook log for 7 days takes less than 70% of the earlier time.
- **SC-006**: The full hook doctor takes less than 400 seconds. Before, it took 450 seconds. The number of cases and tests does not become smaller.
- **SC-007**: The fast mode takes 70% or less of the time of the full run and gives the same result for each case and test. The first goal was less than 50%. The owner accepted the measured 67% on 2026-12-28.

## Assumptions

- The time of Git stays. A faster mode of Git was slower in the measurement.
- The wait of 0.5 seconds before a refusal stays, because the session record can be late.
- The rule for Rust files is a different change. The owner approved it in constitution 10.0.0. It is not part of the comparison in FR-005.
- The full doctor stays limited by the start time of programs. The fast mode does not examine the start of a hook. Thus it does not replace the full run.
- The vendored linter does not change, because nobody edits vendored folders.
