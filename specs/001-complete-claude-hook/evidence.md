# Evidence from the real log of the Claude hook

Source: six Claude sessions on 2026-12-27 in `~/.local/state/mcsock-agent/log/`. There were 254 hook runs until 13:04. Each run has its end line, and no run has an error. The new code ran from approximately 12:47. The mark (old) shows evidence from the code before that.

- **sample**: session `3f7ba42e`, run only for the test (T021), fully with the new code.
- **work**: sessions `b256e868`, `fc1cea84`, `28d67c9f`.

Total: 32 codes apply to Claude. 14 were fully seen, 6 were partly seen, 3 were seen only in a wrong report, 1 was missed and 8 were not seen. The doctor has a simulated scenario for each code, and all pass.

## The four necessary results (FR-010)

| Result | Log of the sample session |
|---|---|
| Refusal for a missing step | 13:02:45, names `karpathy-guidelines`, `ponytail`, research |
| Pass after the steps | The same edit, sent again after the steps |
| Refusal because of a comment | 13:03:01. The same command passed when it was sent again |
| Reminder about tests at the end | 13:03:10, tests and diff missing. The turn ended at 13:03:35 after the work |

## Fully seen

| Code | Evidence |
|---|---|
| GATE-SKILL, GATE-RESEARCH | Sample 13:02:45 |
| GATE-REQUEST | Work 09:40:16 (old), 13:02:08. The command passed when it was sent again |
| GATE-COMMENT | Sample 13:03:01 |
| START-STEPS | Each session start, for example sample 13:02:34 |
| PASS-READY | Sample, the second send after 13:02:45 |
| PASS-DOC | Work 12:35:50, 12:35:58, 12:38:45: Markdown written before the skills were read again after compaction (old) |
| PASS-READ | Work 12:54:32, before the skills were read again after compaction |
| PASS-TEMP | Work 12:54:42, 12:56:23, before the skills were read again after compaction |
| STOP-CHECK | Sample 13:03:10 |
| STOP-HIDDEN | Work 12:56:41: a script in the temporary folder changed code. The hook reminded about the two skills |
| STOP-DOCTOR | Work 11:55:18 and 12:15:23: the doctor failed and the hook reminded (old). 12:56:41 and 13:00:05: the doctor had only `WAIT` and the hook did not remind |
| STOP-DONE | Sample 13:03:35 |
| SAFE-SPEED | The longest check before a command took 1.2 seconds |

## Partly seen

| Code | Seen | Not seen |
|---|---|---|
| GATE-COMPACT | 12:10:04, 12:40:10: asked for the two skills again (old) | The new read of `spec.md` and `tasks.md`. This exists only from 12:47, and after that only a temporary script changed code |
| GATE-ONCE | Sample 13:02:45: three steps in one refusal | Research for a new request together with another step. This situation did not occur again |
| PASS-RUN | 12:55:45: the doctor ran before the skills were read again | A command that runs tests and also has a script with an unknown target. The wrongly refused commands were only played again |
| STOP-LOOP | 11:56:36, 12:16:40: no second reminder for the same state (old) | The limit of three. No series of reminders was that long |
| SAFE-OUTPUT | Each run has a decision and no error | The log does not record the exit code |
| SAFE-LOG | All start and end lines | A real password that the hook hides. No command had one. But the hook wrongly replaced the text `pass: run` in a reminder with `***` |

## Seen only in a wrong report

| Code | Wrong report | Status |
|---|---|---|
| GATE-GRAPH | 11:12:46, 11:30:43: a test command and a script that did not change code (old) | Corrected. No real session edited code in a large project without a query |
| GATE-DESIGN | 12:08:55: slide code in a string (old) | Corrected. There was no real design work |
| STOP-LOOK | 12:34:09 (old), 12:56:41: slide code in a string | Corrected after 12:56. There was no real design work |

## Missed

**STOP-TASKS**: At 13:02:38, the turn ended without a reminder. The hook code changed at 12:58, after the last update of `tasks.md` at 12:56, and tasks were open. `stale_tasks` used only the edits that the check before a command saw. A temporary script that changes code leaves no such mark. The doctor scenario made only a direct edit, thus it did not find this.

This was corrected later. At the end of the turn, the hook now makes the mark from the files that Git shows as changed. The doctor has this scenario for the three agents. It was not seen in a real log after that. A project without Git still uses only the edits that the hook saw before.

## Not seen

| Code | Reason |
|---|---|
| GATE-SPEC | The version that asks for the two files exists from 12:47. After that, only a temporary script changed the code of the feature |
| GATE-ICM | No session made a new `CONTEXT.md` |
| GATE-UPSTREAM | No session edited an upstream folder |
| PASS-MENTION | There was no commit or similar command while a step was missing |
| PROOF-FAILED | No failed skill read or search was followed immediately by a code edit |
| PROOF-TEST | No session ended with a failed test, or with parallel tests as evidence |
| SAFE-INPUT | Claude Code never sent incorrect data |
| SAFE-INSTALL | There was no install or uninstall on that day. `LIVE-MATCH` of Claude still passes |

## Time (SC-006)

| Target | Measured | Pass |
|---|---|---|
| Before a command, less than 3 seconds | Longest 1.2 seconds | Yes |
| End of the turn without a hook change, less than 2 seconds | Approximately 0.2 to 0.9 seconds. 2.7 to 4.3 seconds if Markdown or JSON of this repo changed | No, in the second case |
| End of the turn after a hook change, less than 30 seconds | 26.3 to 30.1 seconds | No, one time 0.1 second too long |
