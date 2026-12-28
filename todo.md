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

## Important hooks: examine them with Spec Kit

The owner asked for this on 2026-12-28. The hooks operate well, thus make only small corrections. Correct a defect only with evidence, and use Spec Kit for the correction. Start after the hook log is complete, because the log gives the evidence.

- [ ] Start a new feature with `/speckit-specify`. Then do all the phases to `/speckit-converge`.
  - First priority: the codes that load `karpathy-guidelines` and `ponytail`. These are `GATE-SKILL` and `START-SKILL`. Spec 002 changed them, but no spec examined them fully.
  - Then the other codes for code work: `GATE-RESEARCH`, `STOP-TEST`, `STOP-COMMENT` and `STOP-SOURCE`. The constitution describes them, but specs 002 to 006 have no requirement for them.
  - In `/speckit-clarify`, ask the owner which of these codes are in the feature.
  - For each code, compare the constitution, the hook code and the log of real sessions. If they agree, record this and do not change the code.
  - Evidence for a defect is a log line with its transcript, and a test that fails before the correction.
  - Two cases from 2026-12-28 to examine. Stop reminded a session about files that another session changed. `GATE-RESEARCH` refused an edit when the line `Nguồn cũ:` was in the same message. [Hook limits](_shared/rule-hooks.md#limits) describes the two cases.
  - Do not make a rule weaker to get a pass. A change of the meaning of a code needs the approval of the owner.
- [ ] Make the hooks require the code tools before a code edit: the language server of the language in use, and `ast-grep`. At this time, only the global rules ask for them, and no hook examines this.
  - Language server: `pyright-lsp` for Python, `typescript-lsp` for JavaScript and TypeScript, `clangd-lsp` for C and C++. Only the server of the edited file type is necessary.
  - Codex and Antigravity have no `LSP` tool. There, a run of `pyright`, `tsc` or `clangd` must count.
  - In `/speckit-clarify`, ask the owner when `ast-grep` is mandatory: for each code edit, or only for the same change in many places. Recommendation: only for the same change in many places.
  - Decide what occurs if a language has no server, if a tool is not installed, or if the file is new. The hook must not stop correct work.
  - This is a new rule. Thus the constitution must change first, and the owner must approve the text.
