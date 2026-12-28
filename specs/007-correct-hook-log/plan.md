# Implementation Plan: Correct the hook log and its audit

**Branch**: `007-correct-hook-log` (not created, the work is on `main`) | **Date**: 2026-12-28 | **Spec**: [spec.md](./spec.md)

## Summary

A refusal in the log keeps only the list of missing steps, not the label of the first one. One function reads the steps of a refusal in each log format, and all readers use it. The hook tells the user one time for each session if it cannot write the log. The audit gets one new suspect, NOSTART, and more cases of NOSTOP. It also reads moved config folders. [research.md](research.md) contains the decisions.

## Technical Context

**Language/Version**: Python 3.12 or later, standard library only

**Primary Dependencies**: None

**Storage**: JSONL files in `~/.local/state/mcsock-agent/log/`. One file for each day, agent and session

**Testing**: `unittest` with temporary folders, and the simulated agents in `scripts/hook_doctor.py`

**Target Platform**: Windows 11 with Claude Code, Codex and Antigravity CLI

**Project Type**: Command line hooks and an audit command

**Performance Goals**: The log adds less than 5 ms to a usual call. The audit of the real log takes less than 60 seconds

**Constraints**: No comments in code. The decision and the text of each rule do not change. Old log files stay as they are. The registration of the hooks does not change

**Scale/Scope**: 888 events in the real log, three agents, five changed scripts

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Result |
|---|---|
| New behavior needs the constitution first | Pass. The owner approved version 9.0.0 for the message about the log. `tasks.md` changes SAFE-LOG before the code |
| The same scenarios for each agent | Pass. The three agents use the same writer. SAFE-OUTPUT already permits a warning or stderr |
| SAFE-OUTPUT | Pass. The message is in `systemMessage`, a field for all events in Claude Code and Codex. Antigravity has no such field, thus the message goes to stderr |
| SAFE-INPUT | Pass. The message does not refuse an edit |
| SAFE-SPEED | Pass. The new code runs only after a failed write |
| SAFE-LOG | Pass. The message has the folder and the error, and `hide` removes known secrets. No new content goes into the log |
| LIVE-MATCH | Pass for Claude and Antigravity. Codex shows `WAIT` until the owner approves the new copy |
| Write a test that fails first | Pass. `tasks.md` puts each test before its code |
| Do not make a rule weaker | Pass. No gate and no reminder changes |

There is no violation. The result after the design is the same.

## Project Structure

### Documentation (this feature)

```text
specs/007-correct-hook-log/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/log-and-audit.md
├── checklists/
└── tasks.md
```

### Source Code (repository root)

```text
scripts/
├── claude_hooks.py          # the gate writes `missing` and not `rule`
├── rule_hooks.py            # the message after a failed write
├── hook_audit.py            # steps of a refusal, LOOP, NOSTART, NOSTOP, moved folders
├── hook_doctor.py           # codes seen in real sessions, one new case, one new break
├── test_rule_hooks.py       # tests of the writer and the audit
├── test_claude_hooks.py     # tests that read the label
└── test_hook_doctor.py      # test of the seen codes
.specify/memory/constitution.md
_shared/rule-hooks.md
```

**Structure Decision**: No new script. The writer, the audit and the doctor stay in their files. `codex_hooks.py` and `agy_hooks.py` do not change, because they use the gate of `claude_hooks.py`.

## Complexity Tracking

No violation to justify.
