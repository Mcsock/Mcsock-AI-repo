# Feature Specification: Independent hook doctor

**Feature Branch**: `005-independent-hook-doctor` (not created, the work is on `main`)

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Improve the hook doctor so that it gives independent evidence that each hook does what the constitution says. Use it to examine the new hooks for `asd-ste100` and `icm-architect`. The hook code and its suites are out of scope."

## Background

The owner runs the hook doctor after each change to hook code. The doctor must show that the hooks do their work. The [constitution](../../.specify/memory/constitution.md) defines that work.

We found four gaps in the current doctor:

| Gap | Evidence in the current doctor |
|---|---|
| G1. It trusts the author of the hook | Its own checks are about installation, incorrect input and speed. All other results come from the test suites. The author of a hook wrote those suites together with the hook |
| G2. It does not show that a check can fail | Only its own unit test replaces a suite with a failure. No step breaks a hook and looks at the result |
| G3. One test is sufficient for a code | The coverage test compares only the start of the test name with the code. `GATE-ICM` has more than ten conditions |
| G4. Simulated events can differ from real events | The guide says that the doctor does not see different events. In the real sessions of this computer, 29 of 99 file headers in Codex patches have a relative path. The simulated patches have only full paths |

There is one more problem. Four codes have no hook, and this shows as three failed suites. A new failure is then not easy to see.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The doctor finds a hook that does not obey the constitution (Priority: P1)

The owner changes hook code and runs the doctor. The doctor plays its own cases against the hooks of the three agents. The expected result of each case comes from the text of the constitution. If a hook gives a different result, the doctor names the code, the agent and the case. It shows the expected result, the actual result and a command that repeats it.

**Why this priority**: This is the purpose of the doctor. A hook and its suite can be wrong together, and then only an independent case finds the defect.

**Independent Test**: Break one behavior in a copy of the hook code. Make the suites of that copy pass. Run the doctor on the copy.

**Acceptance Scenarios**:

1. **Given** the hooks obey the constitution, **When** the doctor runs, **Then** all cases pass for each agent. This includes `GATE-STE`, `STOP-STE`, `GATE-ICM` and `STOP-ICM-LOAD`.
2. **Given** one of these four codes is broken and its suite passes, **When** the doctor runs, **Then** that code fails for that agent.
3. **Given** a case fails, **When** the owner runs the command from the report, **Then** only that case runs. The doctor shows each event and each answer of the hook.
4. **Given** the constitution permits a difference for one agent, **When** the doctor runs, **Then** the case uses section VI for that agent.
5. **Given** a hook refuses an edit that the constitution permits, **When** the doctor runs, **Then** it also reports a failure.
6. **Given** a hook gives the correct decision in an incorrect format, **When** the doctor runs, **Then** the case fails.

---

### User Story 2 - The owner sees which conditions have no case (Priority: P1)

The owner reads the report and sees which rules of the constitution have no case. If the text of a rule changes, the related case does not stay silent.

**Why this priority**: One test for a code can hide nine conditions without a test.

**Independent Test**: Change one sentence of a rule in a copy of the constitution. Add one rule. Run the doctor on the copy.

**Acceptance Scenarios**:

1. **Given** a rule of the constitution has no case, **When** the doctor runs, **Then** the report names that rule.
2. **Given** the four codes above, **When** the doctor runs, **Then** each of their rules has one or more cases.
3. **Given** a case refers to text that is no longer in the constitution, **When** the doctor runs, **Then** it reports a failure for that case.
4. **Given** the four codes without a hook, **When** the doctor runs, **Then** each of them is a known gap. The doctor does not count them as a pass or as a behavior failure.
5. **Given** a known gap and a new behavior failure, **When** the doctor ends, **Then** its end status is the status of a behavior failure.
6. **Given** a code in the list of known gaps gets a hook, **When** the doctor runs, **Then** it reports that the list is old.

---

### User Story 3 - The owner can repeat the proof that the cases find errors (Priority: P2)

The owner starts a slower run. The doctor breaks the hook code on purpose, one behavior at a time, in a temporary copy. It shows for each broken behavior if a case found it.

**Why this priority**: A case that cannot fail gives no evidence. The authors of the two features did this by hand one time.

**Independent Test**: Start the slower run on the current code. Then remove a case and start it again.

**Acceptance Scenarios**:

1. **Given** the current cases, **When** the slower run ends, **Then** a case found each broken behavior for each agent.
2. **Given** a broken behavior that no case finds, **When** the slower run ends, **Then** the doctor reports a failure for that behavior.
3. **Given** the hook code changed and a planned break does not fit, **When** the slower run ends, **Then** the doctor reports this as a failure. It does not ignore it.

---

### User Story 4 - The owner sees what real sessions confirm (Priority: P2)

The doctor compares its simulated events with the sessions of the three agents on this computer. It also shows which codes refused or reminded in a real session.

**Why this priority**: A simulated event that no agent sends proves nothing. The four new codes have no refusal in a real session.

**Independent Test**: Change a field name in a simulated event and run the doctor. Then run it on a computer with no sessions.

**Acceptance Scenarios**:

1. **Given** a simulated event has a field that no real event of that type has, **When** the doctor runs, **Then** that agent has a failure.
2. **Given** no real session contains a type of simulated event, **When** the doctor runs, **Then** it reports that this type is not confirmed. This is not a failure.
3. **Given** the live log, **When** the doctor runs, **Then** it names the codes that never refused or reminded in a real session. It does this for each agent.
4. **Given** a computer with no log and no sessions, **When** the doctor runs, **Then** this part is not a failure.

### Edge Cases

- **A known defect in a different code**: the doctor reports it as a failure. It does not hide it.
- **Two agents share the same broken code**: the doctor reports a failure for each agent.
- **The text of the constitution is not sufficient to derive a result**: there is no case. The [research](research.md) names the point for the owner.
- **A new condition in a covered code**: the report names it as a rule without a case. For the four codes, the unit test of the doctor also fails.
- **The session runs in a Git worktree of this repo**: the result is the same as in the main folder for the same relative path. A clone and a different project do not get the conditions for this repo.
- **The temporary folder is in this repo**: the doctor stops, as it does now.
- **A session file that is not complete or not readable**: the doctor ignores the incorrect lines.

## Requirements *(mandatory)*

### Functional Requirements

**Independent cases**

- **FR-001**: The doctor MUST have its own cases. They MUST NOT use the suites of the hooks. The expected result MUST come from the text of the constitution.
- **FR-002**: Each case MUST name its code and quote the rule that gives its expected result. The quote MUST be in the constitution. If it is not, the case MUST fail.
- **FR-003**: The cases MUST cover each condition and each exemption of `GATE-STE`, `STOP-STE`, `GATE-ICM` and `STOP-ICM-LOAD`. They MUST run for the three agents, except for the differences in section VI. They MUST include a Git worktree of this repo, a clone and a different project.
- **FR-004**: The doctor MUST also have cases for the other codes with a hook, if the same method permits it without a large addition.
- **FR-005**: A failure MUST show the code, the agent, the case, the expected result, the actual result and a command that plays only that case.
- **FR-006**: The command for one case MUST show each event that it sends and each answer of the hook.

**Coverage and known gaps**

- **FR-007**: The report MUST name each rule of sections I to IV of the constitution that has no case.
- **FR-008**: The codes without a hook MUST have their own status. That status MUST NOT be a pass or a failure. The end status of the doctor MUST be different for "all correct", "behavior failure" and "only known gaps".
- **FR-009**: If the suites fail only because these codes have no test, the doctor MUST use the same status. All other failures of the suites MUST stay failures.
- **FR-010**: If a code in the list of known gaps obeys its case, the doctor MUST report that the list is old.

**Proof that the cases can fail**

- **FR-011**: A separate option MUST break the hook code in a temporary copy, one behavior at a time, for each agent. It MUST report a failure if no case finds the break or if the break does not fit the code.
- **FR-012**: A test MUST show that the doctor finds a broken hook when the suites pass. It MUST do this for each of the four codes and each agent.

**Real sessions**

- **FR-013**: The doctor MUST compare the field names of its simulated events with the session files and the hook log of the agents. If real events of a type exist and none of them has a simulated field, this MUST be a failure.
- **FR-014**: The doctor MUST name the types of simulated events that no real session confirms.
- **FR-015**: The doctor MUST name the codes that never refused or reminded in a real session. It MUST use the reader of the log that `hook_audit.py` has.
- **FR-016**: This part MUST show only names of fields, tools, codes and numbers. It MUST NOT show text or paths from a session.

**General**

- **FR-017**: The doctor MUST write only to its temporary folder. The constitution gives the two exceptions.
- **FR-018**: All current checks MUST stay. The suites of the hooks MUST give the same result as before.
- **FR-019**: The guide MUST describe the cases, the statuses, the options and the known limits.

### Key Entities

- **Case**: a name, a code, a quote from the constitution, the agents and the expected result.
- **Rule**: one sentence or one list item of the constitution that a case can quote.
- **Known gap**: a code of the constitution that has no hook.
- **Break**: one behavior that is wrong on purpose, and the code that must find it.
- **Type of event**: the agent, the event or tool, and its field names.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For each of the four codes and each of the three agents, the doctor finds a broken hook although the suites pass. This is 12 of 12.
- **SC-002**: 100% of the rules of the four codes have one or more cases.
- **SC-003**: The slower run finds 100% of its breaks for each agent.
- **SC-004**: The usual run takes a maximum of approximately two minutes when the computer does no other work.
- **SC-005**: The command in a failure report repeats that failure in less than 15 seconds.
- **SC-006**: The hook suites have the same number of passes and failures as before.
- **SC-007**: A run does not change the real settings, state and log of the agents. The constitution gives two exceptions.

## Assumptions

- We write the list of cases from the constitution before we read the decision code of the hooks. The suites were used only to learn how to build events, not to learn an expected result.
- The end status is 0 if all is correct or only waits for the owner. It is 1 for a behavior failure and 2 for only known gaps. A tool that reads the status sees that 2 is not a pass.
- A known defect of a hook is a behavior failure until the hook is corrected.
- A hook guide can describe a limit, for example Vietnamese text without marks. The constitution permits such limits. The doctor has no case for them.
- `/speckit-clarify` is not necessary. The task and the constitution answer the questions about the scope.
- The real events of this computer are only from Windows.

**Dependencies**

- The sessions and the log of this computer. On a new computer, the comparison has no data.

**Out of scope**

- A correction of the hook code or of its suites. The final report gives each defect to the session that wrote the hook.
- Hooks for START-NAMED, GATE-SKILL, GATE-NAMED and STOP-NAMED.
- A change to the constitution.
- An installation or an approval of the Codex hooks.
- A new real session with an agent.
