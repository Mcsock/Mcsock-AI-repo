# Hook Behavior Checklist: Load the named items and the code skills

**Purpose**: Examine the quality of the requirements for names, loads, refusals, reminders and agent differences
**Created**: 2026-12-27
**Feature**: [spec.md](../spec.md)

**Review Ownership**: The reviewer owns this checklist. Mark an item `[x]` only if the requirement is written well.
**Marker Semantics**: `[x]` does not mean that the implementation is complete.

## Requirement Completeness

- [ ] CHK001 Are the sources of the name list specified for each type of item? [Completeness, Spec §FR-002]
- [ ] CHK002 Are the parts of a request that do not count listed in full? [Completeness, Spec §FR-001]
- [ ] CHK003 Is the content of the text at a session start specified, not only its maximum length? [Completeness, Spec §FR-024]
- [ ] CHK004 Is the result specified for a code skill or a named item that is not installed? [Completeness, Spec §FR-006, §FR-022]
- [ ] CHK020 Is the source of the table names specified, with the tables, the column and the projects where it applies? [Completeness, Spec §FR-027]

## Requirement Clarity

- [ ] CHK005 Is the period of a valid load defined for a skill, a code skill, a plugin and a tool? [Clarity, Spec §Key Entities]
- [ ] CHK006 Is it clear how many loaded items open GATE-NAMED and how many STOP-NAMED needs? [Clarity, Spec §FR-007, §FR-013]
- [ ] CHK007 Is the format of a valid `Chưa nạp:` line specific? [Clarity, Spec §FR-010]
- [ ] CHK008 Is "a subagent that can write code" defined well for each agent? [Ambiguity, Spec §FR-025]
- [ ] CHK021 Is it clear which action is the load of a table item: the skill, the full entry file or the tool? [Clarity, Spec §FR-028, §FR-029]
- [ ] CHK022 Is the list of library names that need a sign complete for the current tables? [Clarity, Spec §FR-003]

## Requirement Consistency

- [ ] CHK009 Do the rules for a load by a subagent agree between the NAMED codes and GATE-SKILL? [Consistency, Spec §Edge Cases, §FR-021]
- [ ] CHK010 Do the requirements agree with section VI of the constitution for each agent? [Consistency, Spec §User Story 5]
- [ ] CHK011 Does the answer about `PROGRESS.md` agree with spec 004 and the constitution? [Consistency, Spec §FR-012]
- [ ] CHK023 Does the exception for an entry file agree with the definition "Load" in the constitution? [Consistency, Spec §FR-028]

## Acceptance Criteria Quality

- [ ] CHK012 Can a person measure the false names in the old requests? [Measurability, Spec §SC-002]
- [ ] CHK013 Are the time limits for the start of the turn and the file edit numbers? [Measurability, Spec §SC-005]
- [ ] CHK024 Can a person measure that each name of the tables is found? [Measurability, Spec §SC-008]

## Scenario and Edge Case Coverage

- [ ] CHK014 Are requirements specified for a second message in an open turn and for an automatic message? [Coverage, Spec §Edge Cases]
- [ ] CHK015 Are requirements specified for compaction, resume and `/clear`? [Coverage, Spec §User Story 2, §Edge Cases]
- [ ] CHK016 Are requirements specified for a transcript or a list that the hook cannot read? [Coverage, Spec §User Story 5, §Edge Cases]
- [ ] CHK017 Are the wrong refusals that the owner does not accept described with examples? [Coverage, Spec §User Story 4]
- [ ] CHK025 Are requirements specified for an equal name in two sources, a missing entry file and an unreadable table? [Coverage, Spec §User Story 6, §Edge Cases]

## Dependencies & Assumptions

- [ ] CHK018 Is the assumption about a skill load in Antigravity marked for examination? [Assumption, Spec §Assumptions]
- [ ] CHK019 Are the steps that only the owner can do named? [Dependency, Spec §Dependencies]
- [ ] CHK026 Is the assumption written that the owner uses the exact name in the table? [Assumption, Spec §Assumptions]

## Notes

- `/speckit-implement` reads the marks of this checklist, but does not change them.
- [requirements.md](requirements.md) has a different owner and purpose.
