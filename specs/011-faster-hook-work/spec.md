# Feature Specification: Faster work on the hooks

**Feature Branch**: `011-faster-hook-work` (not created, the work is on `main`)

**Created**: 2026-12-28

**Status**: Complete

**Input**: User description: "Make work on the hooks faster: fast checks during the work, one complete check at the end, fewer program starts. No rule changes its decision, message or log line."

## Background

One piece of work on the hooks takes from 30 minutes to almost 2 hours. The owner finds that too long. Spec 010 made one hook event faster, but it did not measure the full piece of work.

We read the time data of the recorded sessions of specs 008, 009 and 010.

| Part of the session | Spec 008 | Spec 009 | Spec 010 |
|---|---|---|---|
| Full session | 62 min | 68 min | 134 min |
| A check of the hooks runs | 34 min | 40 min | 53 min |
| No tool runs, the agent thinks and writes | 15 min | 13 min | 25 min |
| The agent waits for an answer of the owner | 9 min | 3 min | 8 min |
| The hooks of the session itself | 0.4 min | 0.5 min | 0.7 min |

Thus the checks are the largest part, and the hooks of the session are less than 1%. Three causes make the checks slow:

- The same tests run again on the same code. The full doctor contains all hook tests, but the agent also ran all test files before it and after it.
- No command examines only the changed rule. In two sessions, the agent wrote its own script for that.
- Each check starts thousands of short programs. The [research](research.md) has the numbers.

## Clarifications

### Session 2026-12-28

- Q: How long can the checks of one piece of hook work take? → A: 15 minutes or less. One check of a rule takes less than 60 seconds, and the complete check takes less than 7 minutes.
- Q: Can the tests and the proof run use Python programs that stay open in the complete check? → A: Yes. The cases still start the real hook for each event. The tests that measure time also start real programs.
- Q: Does the run without an option also do the proof run and the other tests of `scripts/`? → A: Yes. One command does all checks before a commit.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Check only the changed rule (Priority: P1)

The agent changes one rule. One command examines the cases, the tests and the breaks of that rule for the three agents. The answer comes in less than a minute.

**Why this priority**: The agent does this step many times in one piece of work.

**Independent Test**: Select one rule and run the command. Compare the selected checks with the full lists.

**Acceptance Scenarios**:

1. **Given** the code of a rule, **When** the agent runs the check for it, **Then** only the cases, tests and breaks of that rule run.
2. **Given** a defect in that rule, **When** the check runs, **Then** it fails and shows how to repeat the failure.
3. **Given** a name that fits nothing, **When** the check runs, **Then** it fails and shows the correct names.
4. **Given** a partial check, **When** it ends, **Then** it tells that the full run is still necessary before a commit.

---

### User Story 2 - One complete check at the end (Priority: P1)

The agent completes the change. One command runs each necessary check one time. The owner gets one result for all of them.

**Why this priority**: The complete check is the longest wait, and each session did parts of it two to four times.

**Independent Test**: Run the command on unchanged code. Compare the list of cases, tests and breaks with the lists before this feature.

**Acceptance Scenarios**:

1. **Given** correct hooks, **When** the complete check runs, **Then** it does each earlier case, test and break, with the same results.
2. **Given** a defect in one part, **When** the complete check runs, **Then** it reports the defect and also completes the other parts.
3. **Given** a hook that cannot start as a separate program, **When** the complete check runs, **Then** it fails.

---

### User Story 3 - Fewer Git starts (Priority: P2)

The hooks and their checks start Git only for a question that is still open.

**Why this priority**: Git uses more than half of the hook time in the checks.

**Independent Test**: Count the Git starts for the same events before and after.

**Acceptance Scenarios**:

1. **Given** the same events, **When** the earlier and the new version run, **Then** the new version starts Git fewer times and gives equal results.
2. **Given** a sample project, **When** a check makes it, **Then** it is a real Git project with the same files and one commit.

### Edge Cases

- A rule has no break, or its name is a part of a different name, for example `STOP-ICM` and `STOP-ICM-LOAD`.
- A changed helper function belongs to many rules. The partial check cannot find all its effects. Only the full run can.
- A break puts a defect into the hook code. That code must not stay in memory for a different break.
- Two checks run at the same time, for example from two sessions. Each one must have its own projects.
- A test measures time. It must not share the processor with other checks.
- A sample project gets a second commit. The first commit must stay.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The owner MUST get the time of one full piece of hook work, divided into its parts, before and after.
- **FR-002**: The doctor MUST have a partial check for one or more rules. It MUST run each case, test and break of those rules for each agent that has them.
- **FR-003**: The partial check MUST tell that it does not replace the full run.
- **FR-004**: The doctor without an option MUST do all checks that a commit of hook code needs. It MUST do each of them one time. These are the cases, the breaks, all Python tests in `scripts/` and the check of this repo.
- **FR-005**: The complete check MUST do each case, test and break that the earlier commands did. No expected result MUST change.
- **FR-006**: The complete check MUST start the real registered command of each hook for each event of each case. The tests and the proof run can use programs that stay open. The tests that measure time MUST start real programs.
- **FR-007**: No rule MUST change its decision, message or log facts for the same event.
- **FR-008**: The guides MUST tell the agent which check to run at each step. The agent then does not run the same check again on the same code.
- **FR-009**: The research MUST show the number of Git starts for each type of event and for each check, before and after.
- **FR-010**: The work MUST NOT need a new program on the computer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The checks of one piece of hook work take 15 minutes or less. In the recorded sessions, they took 34 to 53 minutes.
- **SC-002**: The partial check of one rule takes less than 60 seconds.
- **SC-003**: The complete check takes approximately 7 minutes. The first goal was less than 7 minutes. The owner accepted 401 to 427 seconds on 2026-12-28. Before, the full run and the proof run together took approximately 10 minutes. The other tests were not part of that time.
- **SC-004**: The number of cases, tests and breaks is not smaller than before.
- **SC-005**: For the recorded sessions of this computer, the earlier and the new version give equal results.

## Assumptions

- The language of the hooks stays Python, as the owner decided for spec 010.
- The time of the agent and of the owner is not part of the goal. This feature cannot control it.
- The goal applies to work on one or two rules, as in specs 008 and 009.
