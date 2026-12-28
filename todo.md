# To do

This file lists the open work that the owner asked to record on 2026-12-27. When an item is complete, delete it and record the result in [PROGRESS.md](PROGRESS.md).

## Hook log: do Spec Kit again

- [ ] Start a new feature with `/speckit-specify`. Then do all the phases to `/speckit-converge`.
  - Defect: if an edit has more than one missing step, `rule` in the log shows only the first one. Thus a refusal by `GATE-ICM` can have the label `named`. The field `missing` is correct. The code is in `scripts/claude_hooks.py`, at `rules.FACTS.update(rule=missing[0], missing=missing)`.
  - Also find the effect on `scripts/hook_audit.py` and `scripts/hook_doctor.py`, because they read `rule`.
  - In `/speckit-clarify`, ask the owner if the feature must include the log defects in [PROGRESS.md](PROGRESS.md#known-defects).

## Possible new repo: demolab

- [ ] Examine [google-gemini/demolab](https://github.com/google-gemini/demolab) and tell the owner if this repo must include it. GitHub describes it as "Skills, prompts, and scripts used to build and reproduce Gemini model demos". Its license is Apache-2.0.
  - Find which skills it has, and if a vendored repo already does the same work.
  - Find its size, its dependencies and the date of its last change.
  - Examine its skills with `skillspector` before an installation.
  - If the answer is yes, find the correct shelf. Then use the steps to add a vendored repo.
