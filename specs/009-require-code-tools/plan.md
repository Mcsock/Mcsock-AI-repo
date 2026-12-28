# Implementation Plan: Require the code tools

**Branch**: `009-require-code-tools` (not created, the work is on `main`) | **Date**: 2026-12-28 | **Spec**: [spec.md](./spec.md)

## Summary

Three new codes make the hooks require the code tools. GATE-LANGUAGE refuses an edit of an existing file before a use of its language tool. GATE-PATTERN refuses the same change in a third place before a run of `ast-grep`. STOP-LANGUAGE reminds at the end of the turn, also about new files and shell commands. The check is one more step in the function that already collects the missing steps, thus one refusal still names all of them. [research.md](research.md) has the evidence and the decisions.

## Technical Context

**Language/Version**: Python 3.12 or later, standard library only

**Primary Dependencies**: None. The hook finds `pyright`, `tsc`, `clangd` and `ast-grep` in `PATH`. It does not start them

**Storage**: The state folder. One small file for each request with the places of each change (hashes only). One empty file for each used tool

**Testing**: `unittest` with temporary folders, and the simulated agents in `scripts/hook_doctor.py`. The tests use false programs in their own `PATH`

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks

**Performance Goals**: The check before an edit takes less than 3 seconds

**Constraints**: No comments in code. The registration of the hooks does not change. No new event and no new tool filter

**Scale/Scope**: Three agents, four changed hook files, approximately 90 new lines of hook code

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| New behavior needs the constitution first | Pass. Version 9.1.0 has the three codes. The owner approved its text on 2026-12-28 |
| The same scenarios for each agent | Pass. The three agents use the same functions. The differences are in section VI |
| One refusal names all missing steps | Pass. The new steps use the same list |
| A tool that is not installed | Pass. The edit passes, the log shows `absent`, and the user gets one message |
| SAFE-SPEED | Pass. The hook reads the session one time until it finds the use. Then a mark is sufficient |
| SAFE-LOG | Pass. The log gets only names of tools. The state has hashes and no source text |
| LIVE-MATCH | Pass for Claude and Antigravity. Codex shows `WAIT` until the owner approves the new copy |
| Write a test that fails first | Pass. `tasks.md` puts each test before its code |
| Each code has a test | Pass. The number of codes in the test changes from 25 to 28 |
| Start text of 2,000 characters | Pass. The new line has 291 characters. The fixed text has 1,216 characters with it |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/009-require-code-tools/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/hook-decisions.md
├── checklists/
└── tasks.md
```

### Source Code (repository root)

```text
scripts/
├── rule_hooks.py            # languages, runs of a tool, the words of a change
├── claude_hooks.py          # the two steps before an edit, the item at the end, the texts
├── codex_hooks.py           # the record of a run, the changes of a patch
├── agy_hooks.py             # the difference for a run that Claude started
├── hook_doctor.py           # new cases and breaks, a home folder with the tools
├── test_rule_hooks.py       # tests of the small functions
├── test_claude_hooks.py     # tests of each code for the three agents
├── test_codex_hooks.py      # a patch with more than one place
└── test_agy_hooks.py        # a run that Claude started
_shared/rule-hooks.md        # the rule, the accepted uses and the limits
_shared/codex-hooks.md       # the difference of Codex
_shared/agy-hooks.md         # the difference of Antigravity
```

**Structure Decision**: No new script. `hook_audit.py` does not change, because it counts each name in `missing`.

## Complexity Tracking

No violation to justify.
