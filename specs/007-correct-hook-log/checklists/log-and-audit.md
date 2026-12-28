# Log and Audit Checklist: Correct the hook log and its audit

**Purpose**: Examine the quality of the requirements for the log, the audit and the message after a failed write
**Created**: 2026-12-28
**Feature**: [spec.md](../spec.md)

**Note**: This checklist is for a reviewer. `[x]` means that the reviewer accepts the quality of the requirement. It does not mean that the work is complete.

## Requirement Completeness

- [ ] CHK001 Are the contents of a refusal record specified for each type of refusal, also for an upstream file? [Completeness, Spec §FR-001, FR-002]
- [ ] CHK002 Are the readers of a refusal record all named in the requirements? [Completeness, Spec §FR-003, FR-006]
- [ ] CHK003 Are the contents of the message after a failed write specified? [Completeness, Spec §FR-009]
- [ ] CHK004 Is the documentation of the limits that stay a requirement? [Completeness, Spec §FR-013]

## Requirement Clarity

- [ ] CHK005 Is "in sequence" defined with the events that end a sequence? [Clarity, Spec §FR-004, FR-005]
- [ ] CHK006 Is the time after which a missing Stop counts given as a number? [Clarity, Spec §FR-011]
- [ ] CHK007 Is the start of a session defined for a fork and for a subagent? [Clarity, Spec §Edge Cases]
- [ ] CHK008 Is "one message for each session" clear if the hook cannot record that it showed the message? [Clarity, Spec §FR-009, Edge Cases]

## Requirement Consistency

- [ ] CHK009 Do the requirements for the message agree with SAFE-LOG and SAFE-OUTPUT of the constitution? [Consistency, Spec §FR-009]
- [ ] CHK010 Do the rules for NOHOOK and for a missing SessionStart agree about a session that has the two gaps? [Consistency, Spec §FR-010]
- [ ] CHK011 Does the requirement that no decision changes agree with all other requirements? [Consistency, Spec §FR-008]

## Acceptance Criteria Quality

- [ ] CHK012 Can a person measure the correct count for each step from the log alone? [Measurability, Spec §SC-001]
- [ ] CHK013 Does each defect D1 to D9 have an acceptance scenario? [Traceability, Spec §SC-002]
- [ ] CHK014 Is it clear when a new suspect is acceptable in the real log? [Measurability, Spec §SC-005]

## Scenario Coverage

- [ ] CHK015 Are the requirements for each old log format specified? [Coverage, Spec §FR-007]
- [ ] CHK016 Are interrupted, active and internal sessions all in the requirements for a missing Stop? [Coverage, Spec §FR-011, Edge Cases]
- [ ] CHK017 Are the requirements specified if the usual folder and the moved folder both have sessions? [Coverage, Spec §FR-012]
- [ ] CHK018 Is a write that fails only for the second line of a run in the requirements? [Edge Case, Spec §Edge Cases]

## Non-Functional Requirements

- [ ] CHK019 Do the requirements say which data the message must not contain? [Privacy, Spec §FR-009]
- [ ] CHK020 Is the added time for a usual call given as a number? [Performance, Spec §SC-006]
