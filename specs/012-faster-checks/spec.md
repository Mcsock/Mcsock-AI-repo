# Feature Specification: Faster hooks, doctor and tests, third round

**Feature Branch**: `012-faster-checks` (not created, the work is on `main`)

**Created**: 2026-12-31

**Status**: Complete

**Decision of the owner on 2026-12-31**: A break in the shared code plays for one agent ([method A](research.md#methods-that-check-less)). This is the only exception to FR-001. The cases, the tests and the breaks stay.

**Input**: User description: "Make the hooks, the hook doctor and the tests faster (task of 2026-12-31 in PROGRESS.md)"

## Background

Specs 010 and 011 made the hooks and their checks faster. The owner still finds them too slow. We measured the current state on 2026-12-31. The [research](research.md) has all numbers.

| Part | Time now | Where the time goes |
|---|---|---|
| Complete check of the doctor | 434 to 454 s | Cases 120 s, tests and breaks 280 s, no check at all in the last 34 s |
| End of a turn with a changed document in this repo | 4.7 to 5.3 s | 3.9 s are the check of the documents |
| Start of one hook program | 84 ms | 27 ms are Python itself |
| Refusal of an edit | 0.6 s | 0.5 s is the wait for a late record |

On 2026-12-30, the owner waited for three complete checks in one piece of work. The second one failed only because of defects in lists and documents. A check of a few seconds can find these defects.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The complete check ends sooner (Priority: P1)

The agent starts the complete check before a commit. It does the same checks as before and uses no time for work that checks nothing.

**Why this priority**: This is the longest wait of the owner.

**Independent Test**: Run the complete check before and after. Compare the time and the list of results.

**Acceptance Scenarios**:

1. **Given** correct hooks, **When** the complete check runs, **Then** it gives the same results as before in less time.
2. **Given** a complete check, **When** it ends, **Then** its temporary files are gone.

---

### User Story 2 - A defect in a list or a document shows immediately (Priority: P1)

The agent forgot a case for a new rule, or a document has a sentence that is too long. The complete check tells this in the first seconds and stops.

**Why this priority**: Such a defect makes a second complete check necessary. It costs 7 minutes each time.

**Independent Test**: Put each type of defect into a copy. Start the complete check and measure the time to the message.

**Acceptance Scenarios**:

1. **Given** a rule without a case, **When** the complete check starts, **Then** it fails in seconds and names the rule.
2. **Given** a break that does not fit the code, **When** the complete check starts, **Then** it fails in seconds and names the break.
3. **Given** a document with a violation, **When** the complete check starts, **Then** it fails in seconds and shows the result of the document check.
4. **Given** two such defects, **When** the complete check starts, **Then** it shows the two defects in one run.

---

### User Story 3 - A turn with a changed document ends sooner (Priority: P2)

The agent changes a document in this repo. The hook at the end of the turn examines the documents in less time.

**Why this priority**: The owner feels this wait in each turn that changes a document.

**Independent Test**: Measure the document check before and after with the same documents. Put each type of defect into a copy and compare the messages.

**Acceptance Scenarios**:

1. **Given** correct documents, **When** the check runs, **Then** it gives the same text as before.
2. **Given** a defect that the earlier check found, **When** the new check runs, **Then** it finds the same defect.

---

### User Story 4 - Each hook starts sooner (Priority: P3)

Each request and each edit starts a hook program. The program prepares only what this event needs.

**Why this priority**: The gain of one event is small. But it applies to each event of each agent and to thousands of events in the checks.

**Independent Test**: Measure the start of the hook program before and after.

**Acceptance Scenarios**:

1. **Given** the same events, **When** the earlier and the new version run, **Then** the answers and the log facts are equal.

---

### User Story 5 - The owner decides about checks with little value (Priority: P3)

Some methods save more time but check less. The owner gets a list with the measured gain and the risk of each one. No such method is applied without an answer.

**Why this priority**: The owner asked to see the list before a check goes away.

**Independent Test**: Read the list. Each row has a time, a risk and a recommendation.

**Acceptance Scenarios**:

1. **Given** a method that decreases the number of checks, **When** the owner gave no answer, **Then** the checks stay as they are.

### Edge Cases

- A temporary file is open or permits only reading when the doctor removes it.
- A break stops the installation of the hooks. Its temporary folder must also go away.
- A document has a name with a space or with a letter that is not ASCII.
- A new document is not in Git yet. A known document was deleted, but Git still lists it.
- The document check finds more than one type of defect.
- A search pattern is a part of a different pattern.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The complete check MUST do each case, test and break that it did before. No expected result MUST change.
- **FR-002**: The complete check MUST examine the list of cases, the list of breaks and the documents first. If one of them has a defect, it MUST show all defects of this group and stop.
- **FR-003**: The complete check MUST remove its temporary files while it does other work.
- **FR-004**: The document check MUST find the same defects as before and give the same text for correct documents.
- **FR-005**: No rule MUST change its decision, message or log facts for the same event.
- **FR-006**: The owner MUST get a list of the methods that decrease the number of checks. Each row MUST have the measured gain and the risk.
- **FR-007**: The work MUST NOT need a new program on the computer. It MUST NOT change the antivirus settings.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The complete check takes 390 seconds or less. Before, it took 434 to 454 seconds.
- **SC-002**: A defect in a list or a document shows in 15 seconds or less. Before, it took 434 seconds.
- **SC-003**: The document check takes 2.5 seconds or less. Before, it took 3.9 seconds.
- **SC-004**: The start of a hook program takes 70 ms or less. Before, it took 84 ms.
- **SC-005**: The number of cases, tests and breaks is not smaller than before.

## Assumptions

- The language of the hooks stays Python, as the owner decided for spec 010.
- The cases start the real hook for each event, as the owner decided for spec 011. A change needs a new answer of the owner.
- The wait of 0.5 seconds before a refusal stays. Without it, the hook refuses an edit when the record of a load comes late.
- We measure on the computer of the owner, and no other heavy command runs during a measurement.
