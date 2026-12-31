---
title: Lean hook design
type: reference
description: Why the hook set changed from 32 rules to six jobs, with necessary research before code.
---

# Lean hook design

Status: **approved and complete** (2026-12-27). Codex and agy got the same set on that day, because the owner asked for it. The current behavior is in [rule-hooks.md](rule-hooks.md). This page keeps the reasons.

[Spec 002](../specs/002-load-named-skills/spec.md) changed job 1 on 2026-12-27. The main session does not get the content of the two skills now. It loads them before the first code edit, and the hook refuses the edit until then. Only a subagent that can write code gets the content. Thus principle 3 does not apply to skills. Spec 002 also added the items that the user names.

## Reasons for the change

- The research rule for a new request refused six times. Each time, the agent only sent the command again, because the message permitted it. The method was wrong, not the rule. One refusal in a sample session let the edit pass only after real research, and it had the correct effect.
- The graphify rule refused two times and the design rule one time. All three refusals were wrong. This is the log of one day, and most of the work was on the hooks themselves.
- The false reports of graphify and design occurred because the hook predicted which file a shell command would write. The prediction also missed code that a script changed.
- `scripts/rule_hooks.py` had 1,410 lines. Thus each change caused new errors.

## Principles

1. A hook keeps only a rule that has no exception and that a machine can check. A rule that needs judgment is in `CLAUDE.md` or in a skill.
2. Do not predict the effect of a shell command. At the end of the turn, Git shows which files changed.
3. Give the necessary text at the start. Do not refuse an edit only to make the agent read.
4. Remind a maximum of one time for each turn.

## Six jobs

### 1. Session start: give the two skills (changed by spec 002)

- `SessionStart` gives the content of `karpathy-guidelines` and `ponytail`. It does this for a new session, after `/clear` and after compaction. A subagent gets it through `SubagentStart`. A resumed session does not get it again, because the content is already there.
- The two skills have approximately 5,500 characters. The limit is 10,000. The cost is approximately 1,400 tokens each time, also for a session without code edits.
- If the text is longer than the limit, or if a skill is missing, the hook only names the skills to load.

### 2. Necessary research before code

The purpose is to use an existing solution and to know the edge cases before the agent writes code.

- **Search sequence**: The hook gives it at session start. The agent stops when it has sufficient information.
  1. The code of the project.
  2. Installed libraries and repos on the computer.
  3. Context7 or the official documentation.
  4. Repos and issues on GitHub.
  5. Stack Overflow and the community.
- Before the agent copies code, it reads the license.
- **Before an edit**: `PreToolUse` applies only to `Edit`, `Write` and `NotebookEdit`, and only to code files. If there is no research for this request, the hook refuses. The same call sent again is also refused.
- **A request that continues earlier work**: The agent writes the line `Nguồn cũ: <link or file>`. The hook compares it with the searches of the session. If there is no match, it refuses. Thus the agent does not do the research again for "do it now".
- **End of the turn**: If code changed in any way without research or `Nguồn cũ`, the hook reminds. The last reply must have `Nguồn:` (what was reused and from where). It must also have `Edge case:` (what is known and which test covers it).
- **Tokens**: Use the token targets in `CLAUDE.md` (2,000 to 4,000 for a small edit). Use Context7 and `gh search` first, and read only the necessary part. A subagent that reads a long page keeps the main session small, but the total cost stays.
- **Limit**: The hook knows that a search occurred and that a source is written. It does not know if the search was good. Thus the lines `Nguồn:` and `Edge case:` are for the owner.

### 3. Upstream folders: use permissions, not a hook

- `.claude/settings.json` of this repo denies `Edit(/skills/*/**)`, `Edit(/design/*/**)`, `Edit(/mcp-servers/*/**)` and `Edit(/tools/*/**)`. The agent can edit the `CONTEXT.md` directly below these four folders.
- These permissions do not stop a script that writes a file. Thus Git checks again at the end of the turn, and the hook names each changed file.
- `scripts/sync-upstream.ps1` still operates. That turn gets one reminder. Answer that the sync made the change.

### 4. End of the turn: tests

- If code changed in the turn and no test passed after the last change, the hook reminds about tests.
- The method to find test results stays, also for parallel tests. The hook does not ask the agent to read the full diff.
- The hook code obeys the same rule. The hook does not run the doctor at the end of a turn. Thus there is no wait of 26 to 30 seconds.

### 5. End of the turn: comments

- The hook compares the code that changed in the turn. If there is a new comment or docstring, it reminds the agent to remove it, unless the owner asked for it.
- The hook can remind one time about a file that a command such as `specify init` made. We accept this, because the code that identified such commands is gone.

### 6. Notes that do not refuse

- Session start: one line for each item that exists in the project. The items are `PROGRESS.md`, `spec.md` and `tasks.md` with open tasks, `graphify` and a design document.
- Only this repo: at the end of the turn, the hook runs `check-icm.ps1` if an `.md` or `.json` file changed. This takes approximately 2 seconds. It ignores `graphify-out/`.

## Operation

| Event | Job |
|---|---|
| `SessionStart`, `SubagentStart` | Job 1, the search sequence of job 2 and the notes of job 6 |
| `UserPromptSubmit` | Record the Git state if there is no open snapshot. `git status` takes 0.3 seconds in this repo |
| `PreToolUse` for `Edit`, `Write`, `NotebookEdit` | Job 2, only for code files |
| `Stop` | Compare with the snapshot. Put jobs 2, 3, 4, 5 and ICM in one reminder. Then close the snapshot |

- There is no hook before a shell command. Thus no command becomes slow, and there is no wrong prediction.
- If `stop_hook_active` is true, the turn can end, as the documentation recommends. The reminder uses `additionalContext`, and it does not show as an error.
- A message during a turn makes no new snapshot. Thus the hook does not lose the earlier changes.
- If the hook fails, the call passes. The hook shows one line and writes to the log.

## Advantages and disadvantages

| Advantage | Disadvantage |
|---|---|
| No wrong refusal of a shell command | Except for research, the hook finds an error only at the end of the turn, after the file changed |
| The agent cannot get past the research rule with the same command | A small edit also needs research or an earlier source |
| The two skills are always in the session | 1,400 tokens also for a session without code |
| The hook sees each code change | In a project without Git, only the text at session start remains |
| 15 small rules to test, not 32 | The hook does not enforce graphify, design, the spec or the diff |

The hook does not show that the agent obeyed a skill. It shows only that the content was in the session.

## Rules to test

`START-SKILL`, `START-NOTES`, `GATE-RESEARCH`, `STOP-SOURCE`, `GUARD-UPSTREAM`, `STOP-TEST`, `STOP-COMMENT`, `STOP-ICM`, `STOP-ONCE`, `STOP-SILENT` (no change, no message), `SAFE-OUTPUT`, `SAFE-INPUT`, `SAFE-SPEED`, `SAFE-LOG`, `SAFE-INSTALL`.

The doctor is part of the test set. The separate command `check` only compares the installed hooks with the source.

## Sequence of the work

1. Commit the old set as a point of return, if the owner agrees. Without a commit, you can still install the old set, because `scripts/rule_hooks.py` does not change.
2. Write the tests first. Then write the new `scripts/claude_hooks.py`. It has approximately 330 lines, because it calls functions in `scripts/rule_hooks.py`.
3. Make the constitution and the documents shorter. Correct the "always load" text about the two skills in the global `CLAUDE.md` and its template.
4. Install for Claude and run four sample sessions: a code edit, continued work, only questions, and an edit by a script. To go back, install the old set.
5. Use the set for one week. Remove a rule if more than half of its reminders are wrong. Add a rule only after the same real error occurs two times.
6. Codex and agy: the owner permitted this work before the end of the week. The differences are in [codex-hooks.md](codex-hooks.md) and [agy-hooks.md](agy-hooks.md).

## Questions at the time of the design

- Does the agent obey skill content from session start as it does with the `Skill` tool?
- Is a `Nguồn cũ` line already in the transcript when `PreToolUse` runs for the next edit? If not, move this check to the end of the turn.
- Does `Edit(/tools/*/**)` match correctly on Windows? Does it stop `sed` and `>` in Bash?
- How much time does the Git snapshot take for each message?

## Sources

- [Hooks](https://code.claude.com/docs/en/hooks), [hook guide](https://code.claude.com/docs/en/hooks-guide), [permissions](https://code.claude.com/docs/en/permissions).
- [Skills](https://code.claude.com/docs/en/skills), [best practices](https://code.claude.com/docs/en/best-practices).
- The real log in [evidence.md](../specs/001-complete-claude-hook/evidence.md).
