# Research: Complete the Claude Code hook

Each cause below was reproduced with real commands from the transcript of 2026-12-27. The corrections R1, R2 and R4 were tested only with draft code outside the repo.

## R1. Why a test command needed graphify (FR-001, FR-003, FR-004)

- **Cause**: If a script writes to an unknown file, `script_targets` takes each code file name in the full command as a possible target. For the command in the log, these were `test_codex_hooks.py`, `test_agy_hooks.py` and `scripts/rule_hooks.py`. The command only ran them or showed their diff.
- **Decision**: Search for names only in the script and on the interpreter line that contains the script.
- The owner confirmed this on 2026-12-27.
- **Limit that stays**: A script can change only Markdown but contain the name of a code file in its text. The hook still refuses it if a step is missing. This occurred when the result of `/speckit-clarify` was written. The file edit tool does not have this problem.
- **Rationale**: For the command in the log, this method finds no code file names. It still sees a name in a parameter of the script. If code changes, `Stop` compares it with the Git snapshot and finds it.
- **Alternatives considered**: Remove the prediction. Rejected, because it misses more real code edits.

## R2. Why an edit of a test script needed the design guide (FR-002, FR-003)

- **Cause**: The hook looked for library names and layout commands in all of the text, also in strings.
- **Decision**: For Python, remove the string content before the search. This applies to a script that runs directly and to an edited file. Examine exactly one more layer: a string that the script writes, if it is slide code itself. If the syntax analysis fails, keep the current search.
- **Rationale**: The draft was correct in the three cases. It refused a run of slide code and a write of slide code to a file. It let a nested string in a test file pass. It takes 2 to 3 ms.
- **More evidence**: During this plan, `Stop` asked for an image of the design although no user interface changed. The cause was slide code in strings of the draft scripts. `STOP-LOOK` uses the same detection, thus it needs its own scenario.
- **Limit that stays**: A test script that runs and contains full slide code in one string still counts as design. The hook cannot separate it from a script that writes that code to a file. For a file that is only written, the string does not count.
- **Alternatives considered**: Read the script file when a later command runs it. Rejected, because each new run of an old chart script would need the design guide. That is a new rule and is out of scope.

## R3. The doctor failed only because Codex was not installed again (FR-005, FR-006, FR-007)

- **Cause**: `LIVE-MATCH [codex]` was `FAIL`, and the doctor ended with exit code 1. Thus `Stop` saw a failure, and the full run did not count as a passed test.
- **Decision**: Add the state `WAIT` for `LIVE-MATCH` and `LIVE-TRUST` of Codex. The doctor ends with exit code 0 if there is no `FAIL`. It always prints a `WAIT` item with the necessary action.
- **Rationale**: Only the owner can approve a Codex hook. The constitution already permits a report of items that wait for the owner. Claude and agy still get `FAIL` for a different installation, because there it means that the live hook is wrong.
- **Alternatives considered**: `Stop` ignores the LIVE-MATCH line. Rejected, because `Stop` must then read the text of the doctor, and a manual run still shows a failure.

## R4. Parallel tests did not count (FR-015)

- **Cause**, in two places: a command that starts Python through a variable (`$P test_x.py`) was not seen as a test run. Also, a result line with a label (`r0:OK`) did not match the pattern.
- **Decision**: Replace the variables before the hook looks for a test command. Remove the label at the start of the line before the check. For labeled results, count a pass only if two conditions are true. The number of `OK` lines is equal to the number of `Ran` lines. It is also not less than the number of suites in the command. A `for` loop multiplies by its number of items. If the hook cannot count, there is no pass.
- **Rationale**: If a suite stops before it prints a result, a line is missing, and the run does not pass. A count of `OK` alone does not see this.
- **Alternatives considered**: Use the exit code of the command. Rejected, because `wait` does not return the error of a child process.

## R5. Comments in generated files (FR-014)

- **Cause**: `Stop` counts each comment in a new file. It does not know who made the file.
- **Decision**: Ignore comments in a new file if its write time is between the previous command and a successful project setup command. Examples are `specify init`, `npm create`, `cargo new` and `dotnet new`. The setup command itself must not write a code file. The hook still reminds about tests and the diff.
- **Rationale**: This applies to all tools and does not depend on Spec Kit.
- **Alternatives considered**: Read the file list of Spec Kit. Rejected, because it is correct for one tool only.

## R6. Two consecutive refusals (FR-008)

- **Cause**: `refusal` examined a new request only after all other steps were complete.
- **Decision**: Examine the new request first and put it in the same list. If only research for a new request is missing, keep the current behavior: refuse one time, then let the same command pass.
- **Alternatives considered**: Also include the comment rule. Rejected, because a comment is not a missing step, and the agent must send the full command again.

## R7. Read `spec.md` and `tasks.md` (FR-009)

- **Decision**: Each file is a separate step. The hook asks for it only if it exists. It uses the same method as for `DESIGN.md`. A read of `plan.md` or a speckit command no longer counts. After compaction, the agent must read the two files again, as it does for the two skills. The owner selected this on 2026-12-27.
- **Rationale**: If `tasks.md` appears later, it becomes a new step without special code.
- **Alternatives considered**: One step for the two files. Rejected, because the message cannot name the missing file.

## R8. Real Claude session (FR-010)

- **Result of the check**: Claude Code 2.1.358 from the app is on the computer, but the command line is not signed in. The [official documentation](https://code.claude.com/docs/en/headless) says that `claude -p` runs hooks. [Issue 40506](https://github.com/anthropics/claude-code/issues/40506) and [issue 71022](https://github.com/anthropics/claude-code/issues/71022) say that sometimes it does not.
- **Decision**: Open a session in the app on a sample project in a separate folder, when the owner agrees. Compare the log with `scripts/hook_audit.py`. This session must show the four results of FR-010. For the other codes, use the log of daily work.
- **Rationale**: The owner uses the app each day. There is no other sign-in, and the contradiction about `claude -p` does not apply.
- **Alternatives considered**: `claude -p`, as a reserve if the owner signs in on the command line.
- The session that did this work is also a real session. Its log already has GATE-REQUEST, GATE-SKILL, STOP-CHECK, STOP-HIDDEN and STOP-DOCTOR.

## R9. Effect on Codex and agy (FR-011, FR-013)

- R1, R2 and R4 are in shared functions. agy changes immediately. Codex changes at the next installation.
- R3 is only in the doctor. R5, R6 and R7 are only in the Claude part.
- **Decision**: Keep the signatures of the shared functions compatible. Run all tests of the three agents after each step. Write the sync table in `specs/001-complete-claude-hook/sync.md`.
