# Coverage and Equality Checklist: Faster work on the hooks

**Purpose**: Examine the requirements about "no check disappears" and "same decisions"
**Created**: 2026-12-28
**Feature**: [spec.md](../spec.md)

**Note**: These items are for a reviewer. `[x]` means that the requirement is written correctly. It does not mean that the code is complete.

## Requirement Completeness

- [ ] CHK001 Are all parts of the complete check named? [Completeness, Spec §FR-004]
- [ ] CHK002 Is it specified which checks start real programs and which use open programs? [Completeness, Spec §FR-006]
- [ ] CHK003 Are the contents of the partial check specified for each agent? [Completeness, Spec §FR-002]

## Requirement Clarity

- [ ] CHK004 Is "one piece of hook work" defined, so that its time can be measured? [Clarity, Spec §SC-001]
- [ ] CHK005 Is "necessary for a commit" clear without the guides? [Ambiguity, Spec §FR-004]

## Requirement Consistency

- [ ] CHK006 Are the limits for the partial check and the complete check consistent with the limit for the full piece of work? [Consistency, Spec §SC-001]
- [ ] CHK007 Do the requirements agree with the constitution about where the doctor can write? [Consistency, Plan §Constitution Check]

## Acceptance Criteria Quality

- [ ] CHK008 Can "the number of cases, tests and breaks is not smaller" be measured? [Measurability, Spec §SC-004]
- [ ] CHK009 Is it specified how to compare the decisions of the two versions? [Measurability, Spec §SC-005]

## Edge Case Coverage

- [ ] CHK010 Is the limit of the partial check specified for a helper function of many rules? [Edge Case, Spec §Edge Cases]
- [ ] CHK011 Are requirements defined for a rule whose name is a part of a different name? [Edge Case, Spec §Edge Cases]
- [ ] CHK012 Is the behavior specified if one part of the complete check stops? [Edge Case, Spec §US2]
