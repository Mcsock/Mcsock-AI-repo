# Implementation Plan: Examine the hooks for code work

**Branch**: `008-examine-code-hooks` (not created, the work is on `main`) | **Date**: 2026-12-28 | **Spec**: [spec.md](./spec.md)

## Summary

Three of the six codes are correct in all agents: GATE-SKILL, START-SKILL and STOP-COMMENT. GATE-RESEARCH and the research part of STOP-SOURCE accept two types of false research. STOP-TEST does not see two types of passed runs. One check of documents lost its punctuation. Five small corrections in two shared files repair them. Two limits stay, now with their measured cause. [research.md](research.md) contains the evidence and the decisions.

## Technical Context

**Language/Version**: Python 3.12 or later, standard library only

**Primary Dependencies**: None

**Storage**: No change. The hooks read the session files and the state folder

**Testing**: `unittest` with temporary folders, and the simulated agents in `scripts/hook_doctor.py`

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks

**Performance Goals**: The check before an edit takes less than 3 seconds, also with 1 MB of output

**Constraints**: No comments in code. The constitution does not change. The registration of the hooks does not change

**Scale/Scope**: Three agents, two changed hook files, about 20 changed lines of hook code

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| New behavior needs the constitution first | Pass. There is no new behavior. The corrections make the code agree with the text of version 9.0.0 |
| The same scenarios for each agent | Pass. The three agents use the same functions |
| SAFE-INPUT | Pass. No new call can fail for a usual path. The check of a folder is in the block that catches path errors |
| SAFE-SPEED | Pass. The search in the output runs less often than before. A test with 1 MB of output stays |
| SAFE-LOG | Pass. No new content goes into the log |
| LIVE-MATCH | Pass for Claude and Antigravity. Codex shows `WAIT` until the owner approves the new copy |
| Write a test that fails first | Pass. `tasks.md` puts each test before its code |
| Do not make a rule weaker | Pass. GATE-RESEARCH and GATE-STE become stricter. STOP-TEST accepts only runs that passed. R5 rejects the easier change, because it makes the rule weaker |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/008-examine-code-hooks/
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
├── claude_hooks.py          # `reference`, `looked_up`, the refusal for research
├── rule_hooks.py            # `test_result`, `TEST_FAILED`, `PIECE`
├── hook_doctor.py           # new steps in two cases, new breaks
├── test_rule_hooks.py       # tests of each correction
└── test_claude_hooks.py     # a test with a full session
_shared/rule-hooks.md        # the limits
```

**Structure Decision**: No new script and no new function. `codex_hooks.py` and `agy_hooks.py` do not change, because they call the shared functions.

## Complexity Tracking

No violation to justify.
