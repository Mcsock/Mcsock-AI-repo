# Decisions Checklist: Correct the defects of the stress cases

**Purpose**: Examine the quality of the requirements for the corrected decisions of the hooks
**Created**: 2026-12-31
**Feature**: [spec.md](../spec.md)

**Ownership**: A reviewer marks an item `[x]` if the requirement is written well. The mark does not mean that the work is complete.

## Requirement Completeness

- [ ] CHK001 Does each of the 35 cases have an acceptance scenario or an edge case? [Completeness, Spec §FR-001]
- [ ] CHK002 Are the known token formats listed by service? [Completeness, Spec §FR-007]
- [ ] CHK003 Is the state of the live hooks during the work specified? [Completeness, Spec §FR-008]

## Requirement Clarity

- [ ] CHK004 Is "a usual form of a command" clear enough to decide a new case? [Clarity, Spec §FR-006]
- [ ] CHK005 Is the reason for a changed decision specified as a rule of the constitution? [Clarity, Spec §FR-005]

## Requirement Consistency

- [ ] CHK006 Do FR-002 and FR-003 agree about a case whose text was incorrect? [Consistency, Spec §FR-002, §FR-003]
- [ ] CHK007 Does the assumption about the constitution agree with each scenario of User Story 4? [Consistency, Assumption]

## Acceptance Criteria Quality

- [ ] CHK008 Can a reviewer decide without the author if a difference is a false alarm? [Measurability, Spec §SC-003]
- [ ] CHK009 Are the time limits given with their earlier values? [Measurability, Spec §SC-004, §SC-005]

## Edge Case Coverage

- [ ] CHK010 Are requirements defined for quotes that have no end and for a tool in a quoted text? [Coverage, Spec §Edge Cases]
- [ ] CHK011 Are requirements defined for a project without Git and for a project in a different project? [Coverage, Spec §Edge Cases]

## Notes

- `/speckit-implement` reads the marks but does not change them.
