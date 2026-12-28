# Hook Decisions Checklist: Examine the hooks for code work

**Purpose**: Examine the quality of the requirements for evidence, wrong refusals, wrong reminders and limits
**Created**: 2026-12-28
**Feature**: [spec.md](../spec.md)

**Note**: This checklist is for a reviewer. `[x]` means that the reviewer accepts the quality of the requirement. It does not mean that the work is complete.

## Requirement Completeness

- [ ] CHK001 Is a result with evidence necessary for each of the six codes and each agent? [Completeness, Spec §FR-001]
- [ ] CHK002 Are the defects D1 to D5 all covered by a requirement? [Completeness, Spec §FR-003 to FR-008, FR-013]
- [ ] CHK003 Is the documentation of the limits L1 and L2 a requirement? [Completeness, Spec §FR-010]

## Requirement Clarity

- [ ] CHK004 Is "directly in a shelf folder" clear enough to divide a routing file from a file of a vendored repo? [Clarity, Spec §FR-003, FR-004]
- [ ] CHK005 Is it clear when the hook knows the value of a variable? [Clarity, Spec §FR-005, FR-006]
- [ ] CHK006 Is the text that must not count as a failed test given exactly? [Clarity, Spec §FR-008]

## Requirement Consistency

- [ ] CHK007 Do the corrections agree with the requirement that the meaning of a code does not change? [Consistency, Spec §FR-014]
- [ ] CHK008 Do the requirements for a stricter check and for no lost research agree? [Consistency, Spec §FR-003, FR-004, SC-002]
- [ ] CHK009 Does the refusal text agree with the behavior for a line in the same message? [Consistency, Spec §FR-009, FR-010]

## Acceptance Criteria Quality

- [ ] CHK010 Can a person measure "no real research is lost" with the data on the computer? [Measurability, Spec §SC-002]
- [ ] CHK011 Does each defect have a test that must fail without its correction? [Traceability, Spec §FR-012, SC-004]

## Scenario Coverage

- [ ] CHK012 Are the requirements given for a parallel run in which one suite fails or shows nothing? [Coverage, Spec §US3]
- [ ] CHK013 Are the requirements given for a variable whose value the hook does not know? [Coverage, Spec §FR-006, Edge Cases]
- [ ] CHK014 Is the behavior of two sessions in one folder described as a limit? [Edge Case, Spec §Edge Cases]
- [ ] CHK015 Is the behavior of `check-icm.ps1` alone described? [Edge Case, Spec §Edge Cases]

## Non-Functional Requirements

- [ ] CHK016 Is the maximum time of the check before an edit given as a number? [Clarity, Spec §SC-005]

## Dependencies & Assumptions

- [ ] CHK017 Is it documented that the rule for the language server is not in this feature? [Assumption, Spec §Clarifications]

## Notes

- `/speckit-implement` reads the state of this checklist. It does not change the marks.
