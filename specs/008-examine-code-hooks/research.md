# Research: Examine the hooks for code work

All results are from commit `8e8833fad`, the real log and the session files of this computer on 2026-12-28. "Live" is a real session. "Simulated" is an event that the hook doctor sends.

## R1. Result for each code

| Code | What the constitution says | Claude Code | Codex | Antigravity | Result |
|---|---|---|---|---|---|
| GATE-SKILL | No code edit before the two skills are loaded, also after compaction | Live: refused in session `810df164`, passed after the load | Live: the agent loaded the skills first, thus no refusal. Refusal simulated | Live: refused in session `26e369dd`, then passed. No load after compaction, as section VI permits | Correct |
| START-SKILL | A subagent that can write code gets the text. A read-only one does not | Live: session `c2e58114` has one subagent of each type | Simulated | Not applicable, as section VI permits | Correct |
| GATE-RESEARCH | No code edit before research. Project code is not research | Live: refusals, lookups and `Nguồn cũ:`. Two defects, D1 and D2 | Live: one refusal, then passed. It uses the same check, thus it has D1 and D2 | Simulated. It uses the same check | Correct it (R2, R3). L1 stays a limit (R4) |
| STOP-TEST | Remind if code changed and no test passed after it | Live: 9 reminders. Two are wrong, D3 and D4 | Simulated. It uses the same check, thus it has D3 and D4 | Simulated. It uses the same check | Correct it (R5, R6). L2 stays a limit (R7) |
| STOP-COMMENT | Remind about a new comment | No reminder in a real session. The commits `6ee0dd51e` to `8e8833fad` have no new comment, thus this is correct. Reminder simulated | Simulated | Simulated | Correct |
| STOP-SOURCE | Remind if there was no research, or if the reply has no `Nguồn:` or `Edge case:` | Live: 9 reminders for the reply, 1 for research. The agent corrected all of them | Simulated | Simulated | The part for the reply is correct. The part for research has D1 and D2 (R2, R3) |

**Why GATE-SKILL had no refusal in Claude Code**: Since 2026-12-27 22:00, each session loaded the two skills before its first edit of code. Five sessions have such edits: `3d2c073c`, `b5b2357f`, `b05d5815`, `04712e11` and `d9751e5b`. After each compaction, the load came before the next edit. The session start text asks for the load, thus agents do it early. No case was missed. To make sure, we started a small session with an instruction to edit immediately. The hook refused it and named `research` and the two skills.

## R2. A routing file is not a vendored repo (D1)

The check adds a name to each path and then asks if the path is in a vendored repo. For the file `tools/CONTEXT.md`, the result is `tools/CONTEXT.md/x`. That path looks like a file in a repo with the name `CONTEXT.md`.

- **Decision**: Ask about the path itself. Add the name only if the path is a folder.
- **Rationale**: The added name is necessary only for a search in the folder of a repo, for example `tools/graphify`.
- **Live**: After the change, a small session of Claude Code read `tools/CONTEXT.md` and then edited code. The hook refused the edit and named `research` (session `77e211ea`).
- **Alternatives considered**: A list of the names of routing files. Each new file in a shelf then opens the gate again.

## R3. The output of a command is a weak proof (D2)

If a command names a file through a variable, the hook looks for library paths in the output. Any path was sufficient, also one in an error report. The hook used this method even when the command itself gives the value of the variable.

- **Decision**: First put the known values into the command. The hook already has functions for this (`variables` and `expand`). Use the output only for a word that still starts with a variable. A path from the output must end with the text after the variable.
- **Rationale**: The value in the command is exact.
- **Real data**: We played the 2,791 completed calls in the session files with the old and the new code. 63 different commands no longer count, for R2 and R3 together. We examined each one by hand, and none read a library file. One of them also read a cloned repo in the temporary folder. It had counted only because it also read `tools/CONTEXT.md`. 12 commands still count without a search. Two of these count only because of their output.
- **Known limit**: The full word can be a variable with an unknown value, for example `cat "$f"` in a loop. Then each library path in the output is sufficient. The two cases that stay are of this type.
- **Alternatives considered**: Remove the use of the output. A correct lookup with `f=$(python -c ...)` then gets a refusal, and a test in `scripts/test_claude_hooks.py` covers that case.

## R4. The line `Nguồn cũ:` in the same message (L1)

- **Decision**: Keep the behavior. Tell the cause in the refusal and in the guide.
- **Evidence**: The refusal of 2026-12-28 at 08:44:12 waited 1.3 seconds for the text. Claude Code wrote the text to the session file after the full message, with its edit, was complete. In two measurements with a small session, this took 11.4 seconds and more than 20 seconds. The hook input has no field with the text of the message, and the [hooks documentation](https://code.claude.com/docs/en/hooks) says that the session file can be late.
- **Alternatives considered**: A longer wait. SAFE-SPEED permits less than 3 seconds, and the time has no known limit. Let the edit pass without a check. This makes GATE-RESEARCH weaker.

A line `Chưa nạp:` for GATE-NAMED has the same limit.

## R5. `check-icm.ps1` in a parallel run (D3)

The hook counts how many suites start and how many show a pass. `check-icm.ps1` counts as a suite, but the hook did not know its text for a pass.

- **Decision**: In a parallel run, the last line of `check-icm.ps1` counts as one pass. That line starts with `[PASS] Cold-start Backend Track:` and has a number.
- **Rationale**: The script writes this line only before exit code 0. The other lines `[PASS]` are also in the output of `agent_doctor.py`, or they come before a possible failure.
- **Alternatives considered**: Add the text to the general pattern for a pass. We played this on the real data. Then `check-icm.ps1 | tail -3` alone becomes a passed test for code in more than 15 real commands. This makes STOP-TEST weaker. Do not count the script as a suite. Its failure is then not seen.

## R6. The text "188 errors of the type checker" (D4)

- **Decision**: A number and "errors" do not count as a failure if the word "of" follows. "failed" and "failures" do not change.
- **Rationale**: We know no test tool that writes its result as "N errors of". On all real test runs, this changes only two results. In both, the output was a document and not a failure. The correction for R5 changes eight results from unknown to passed. In each one, all suites passed.
- **Alternatives considered**: Read only the part of the output that comes from the test. The output has no mark that divides the commands.

## R7. Files that another session changed (L2)

- **Decision**: Keep the limit. The guide already tells the agent to answer that the change is not its own.
- **Evidence**: Session `bd9279dc` got four wrong reminders, at 09:27:28, 10:37:39, 10:41:35 and 10:43:56. We compared the time of each changed file with the time of each command of that session. Only the last one was fully out of the time of its own commands. In the other three, the times overlap.
- **Other source**: Claude Code records the files that changed while a command ran (`bashEditDiff`). That list also has the files of the other session, thus it does not separate them.
- **Alternatives considered**: Ignore a file that changed while no command of the session ran. It corrects one of four cases, and a command in the background can then change code without a reminder.

The agent answered each of the four reminders correctly in 10 to 15 seconds.

## R8. One name for two patterns (D5)

`scripts/rule_hooks.py` gives a value to `WORD` two times. The first pattern has words and punctuation, for the comparison of documents. The second has only words, for the search for names. Python keeps the second.

- **Decision**: Give the first pattern the name `PIECE` and use it in `words`.
- **Rationale**: Feature 003 decided on words and punctuation in its [research](../003-enforce-ste-documents/research.md). The language server found ten references. Only `words` needs the first pattern.
- **Alternatives considered**: One pattern with punctuation for all. The search for names then changes.

## R9. What stays without a real case

- A search that failed, but a pipe hides its exit code. Claude Code cannot see it. In real output, 5 of 6 lines with the text of a failure were not failures. Thus a check of the text causes wrong refusals. No real case exists.
- `check-icm.ps1` alone and without a pipe counts as a passed test. This is the behavior from before, and no wrong result was seen.

## R10. Tools

| Tool | Result |
|---|---|
| `graphify` | A graph of `scripts/` in a temporary folder: 895 nodes. The tool found that `looked_up` has two definitions, one for Codex. The Codex one calls the shared one |
| `LSP` | References of `reference`, `test_result` and `WORD`. It missed the call of `test_result` in `codex_hooks.py`, but `graphify` found it |
| `ast-grep` | All calls of `WORD` with their code, thus we knew that only one needs punctuation |
| `hook_audit.py` | No unreadable line. It gave the list of refusals and reminders to examine |

The rule for the language server and `ast-grep` is feature 009. The owner decided on 2026-12-28 that `ast-grep` is then necessary only for the same change in many places.

A test found one error in our first version of D5: the name `TOKEN` also exists two times in that file. The name is now `PIECE`. A search in all files of `scripts/` finds no other name that a file defines two times.
