# Repo Check and Hooks Checklist: Fix the ICM defects and the other open defects

**Purpose**: Examine the quality of the requirements for the repo check, the size of a step and the hooks
**Created**: 2026-12-28
**Feature**: [spec.md](../spec.md)

**Note**: `/speckit-checklist` made this list. Only a reviewer marks an item. A mark means that the requirement is written well. It does not mean that the work is complete.

## Requirement Completeness

- [ ] CHK001 Is each defect of the two ICM sections in `todo.md` connected to a requirement? [Completeness, Spec §FR-001, §FR-005, §FR-012, §FR-013, §FR-014, §FR-016]
- [ ] CHK002 Are the folders without a contract requirement defined? [Completeness, Spec §FR-001]
- [ ] CHK003 Are the skills that do not count in the size of a step in a full list? [Completeness, Spec §FR-005]
- [ ] CHK004 Are the parts that a moved config folder changes specified for hooks, installer and doctor? [Completeness, Spec §FR-010]

## Requirement Clarity

- [ ] CHK005 Is the size of a route defined with its parts and its unit? [Clarity, Spec §FR-006, Assumptions]
- [ ] CHK006 Is a use of a language server plugin defined without a doubt about the type of file? [Clarity, Spec §FR-007]
- [ ] CHK007 Is the time of the research check given as a number for each type of input? [Clarity, Spec §FR-009, §SC-003]
- [ ] CHK008 Is the difference between a real defect and noise clear for the type checker? [Clarity, Spec §FR-015]

## Requirement Consistency

- [ ] CHK009 Do the limit of FR-005 and the exceptions of FR-006 use the same number? [Consistency, Spec §FR-005, §FR-006]
- [ ] CHK010 Do the requirements for the hooks agree with the constitution? [Consistency, Spec §FR-008]
- [ ] CHK011 Does the limit on Vietnamese text agree with the decision of the owner? [Consistency, Spec §FR-011, Clarifications]

## Acceptance Criteria Quality

- [ ] CHK012 Can a person measure each success criterion without knowledge of the code? [Measurability, Spec §SC-001 to §SC-007]
- [ ] CHK013 Does each requirement for a new behavior have a test that must fail first? [Measurability, Spec §FR-003, §SC-005]

## Scenario and Edge Case Coverage

- [ ] CHK014 Are requirements defined for an answer that no language server is available? [Coverage, Spec §FR-007]
- [ ] CHK015 Are equal headings, headings in code and links to vendored documents addressed? [Edge Case, Spec §Edge Cases]
- [ ] CHK016 Is the behavior specified for a variable with an empty value? [Edge Case, Spec §FR-010, §Edge Cases]
- [ ] CHK017 Is the behavior of an agent without an `LSP` tool specified? [Coverage, Spec §Edge Cases]

## Dependencies and Assumptions

- [ ] CHK018 Are the items that are not in the scope named, with the place where they stay? [Assumption, Spec §Assumptions]
- [ ] CHK019 Is the necessary approval of the Codex hooks by the owner documented? [Dependency, Spec §Assumptions, §SC-006]

## Notes

- `/speckit-implement` reads the marks and does not change them.
