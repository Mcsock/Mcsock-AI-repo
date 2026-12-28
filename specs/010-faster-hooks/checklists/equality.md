# Equality and Speed Checklist: Faster hooks

**Purpose**: Examine whether the requirements make sure that the hooks become faster and nothing else changes
**Created**: 2026-12-28
**Feature**: [spec.md](../spec.md)

**Note**: This checklist is for a reviewer. `[x]` means that the reviewer accepts the quality of the requirement. It does not mean that the work is complete.

## Requirement Completeness

- [ ] CHK001 Are all parts that must stay equal named: decision, message and log facts? [Completeness, Spec §FR-005]
- [ ] CHK002 Is a requirement given for each slow part that the background names? [Completeness, Spec §Background, FR-001 to FR-009]

## Requirement Clarity

- [ ] CHK003 Is it clear when a record counts as changed? [Clarity, Spec §FR-002]
- [ ] CHK004 Is it clear which documents the check examines? [Clarity, Spec §FR-003, FR-004]
- [ ] CHK005 Is it clear that the doctor must start real programs? [Clarity, Spec §FR-008]

## Requirement Consistency

- [ ] CHK006 Do the requirements for the three agents agree with the exception for the Rust rule? [Consistency, Spec §FR-006, Assumptions]

## Acceptance Criteria Quality

- [ ] CHK007 Can a person measure each time limit in the same conditions? [Measurability, Spec §SC-001, SC-002, SC-005, SC-006]
- [ ] CHK008 Can a person measure "the same cases and tests"? [Measurability, Spec §FR-008, SC-006]

## Edge Case Coverage

- [ ] CHK009 Are a record that becomes longer, a late result and a subagent given? [Coverage, Spec §Edge Cases]
- [ ] CHK010 Are names with a space, with Vietnamese letters and with a dot given? [Coverage, Spec §Edge Cases]
