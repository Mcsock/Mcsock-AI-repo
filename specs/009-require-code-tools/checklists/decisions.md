# Hook Decisions Checklist: Require the code tools

**Purpose**: Examine the quality of the requirements for refusals, reminders, exits and limits
**Created**: 2026-12-28
**Feature**: [spec.md](../spec.md)

**Note**: This checklist is for a reviewer. `[x]` means that the reviewer accepts the quality of the requirement. It does not mean that the work is complete.

## Requirement Completeness

- [ ] CHK001 Is a tool given for each language that the rule covers? [Completeness, Spec §FR-001 to FR-003]
- [ ] CHK002 Is the result given for a language without a tool, a missing tool and a new file? [Completeness, Spec §FR-004, FR-005]
- [ ] CHK003 Is the content of a refusal a requirement? [Completeness, Spec §FR-009]

## Requirement Clarity

- [ ] CHK004 Is the period for which one use is sufficient clear? [Clarity, Spec §Clarifications, FR-001]
- [ ] CHK005 Is it clear which call of the language server is a failed call? [Clarity, Spec §FR-002, FR-006]
- [ ] CHK006 Are "the same change" and "a place" defined, so that two readers count the same number? [Clarity, Spec §Key Entities, FR-008]
- [ ] CHK007 Is it clear that a run with errors in the code counts? [Clarity, Spec §FR-003]

## Requirement Consistency

- [ ] CHK008 Do the rule before an edit and the rule at the end of the turn agree about new files? [Consistency, Spec §FR-004, FR-007]
- [ ] CHK009 Do the requirements for the three agents agree with section VI of the constitution? [Consistency, Spec §FR-010]
- [ ] CHK010 Does the new code agree with the condition for a new code in the constitution? [Consistency, Spec §Background, FR-011]

## Acceptance Criteria Quality

- [ ] CHK011 Can a person measure "one step is sufficient to continue"? [Measurability, Spec §SC-003]
- [ ] CHK012 Can a person examine each new refusal on the real sessions? [Measurability, Spec §SC-002]

## Scenario Coverage

- [ ] CHK013 Is an exit given for each reason that can stop the agent? [Coverage, Spec §US2, FR-006]
- [ ] CHK014 Are subagents and patches with more than one file or place covered? [Coverage, Spec §Edge Cases]
- [ ] CHK015 Is a run that Claude starts in Antigravity covered? [Coverage, Spec §FR-010]

## Edge Case Coverage

- [ ] CHK016 Is an edit that failed and comes again covered? [Edge Case, Spec §US4]
- [ ] CHK017 Is a change without words covered? [Edge Case, Spec §Edge Cases]

## Non-Functional Requirements

- [ ] CHK018 Is the maximum time of the check before an edit given as a number? [Clarity, Spec §SC-004]

## Dependencies & Assumptions

- [ ] CHK019 Is it documented that the hook does not see if the agent used the result? [Assumption, Spec §Assumptions]
- [ ] CHK020 Is it documented that a script can make the same change in many places without a refusal? [Assumption, Spec §Assumptions]

## Notes

- `/speckit-implement` reads the state of this checklist. It does not change the marks.
