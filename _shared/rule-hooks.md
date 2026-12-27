---
title: Rule hooks
type: reference
description: The lean hook set of Claude Code, Codex and Antigravity, the hook doctor and the hook log.
---

# Rule hooks

The three agents use one rule set. The core is [claude_hooks.py](../scripts/claude_hooks.py). [Codex](codex-hooks.md) and [Antigravity](agy-hooks.md) use the same core, but they read the evidence in a different way. This page is about Claude Code. The pages of Codex and Antigravity show only the differences.

The hooks do three things. They put the necessary text in the context at the start. They check the research before a file edit. They read Git one time at the end. They do not predict which files a shell command will write.

The rules are in the [constitution](../.specify/memory/constitution.md). The reasons for a small set are in the [design](hook-lean-design.md) and in [rule-adherence.md](rule-adherence.md).

| Event | Rule | Result |
|---|---|---|
| SessionStart, SubagentStart | Skills in context | The hook adds the text of `karpathy-guidelines` and `ponytail`, and the sequence for research. This is approximately 1,700 tokens. It does not do this on resume or fork, because the text is already there. A read-only subagent gets nothing |
| SessionStart | Notes | The hook adds one line for each item that exists: `PROGRESS.md`, a Spec Kit feature with open tasks, a graphify graph, a design document |
| PreToolUse on `Edit`, `Write`, `NotebookEdit` | Research before code | The hook refuses an edit of a code file until the agent does research for this request. The list of accepted research is below. The same call sent again is also refused |
| UserPromptSubmit | Snapshot | The hook records the Git state. Thus Stop sees only the changes after the request |
| Stop | One reminder | The hook shows all open items in one message. The list of items is below. The next stop always passes |
| Permission rules | No upstream edits | [settings.json](../.claude/settings.json) of this repo denies edits in `skills/*/`, `design/*/`, `mcp-servers/*/` and `tools/*/` |

Accepted research:
- A web search or a web fetch.
- Context7 or `gh search`.
- A cloned or vendored repo.
- The source code of an installed library.
- A line `Nguồn cũ: <link or file>` that names a source from earlier in the session.

Items that Stop reminds about:
- No test passed after the last code change.
- The change contains new comments.
- Code changed without research.
- The reply has no `Nguồn:` or no `Edge case:`.
- Upstream files changed.
- In this repo: `check-icm.ps1` fails after a change to an `.md` or `.json` file.

## Use

```powershell
python scripts/claude_hooks.py install
python scripts/claude_hooks.py uninstall
python scripts/claude_hooks.py check
python -X utf8 scripts/hook_audit.py 14 my-project
```

- `install` adds the hooks to `~/.claude/settings.json` for all projects. It replaces the older hook set and keeps all other settings and hooks. It saves a `.bak` copy in the same folder.
- `check` shows three things: the installed hooks are the same as the source, they are on, and the older set is not installed.
- If you move this repo or Python, run `install` again. If the script is missing, the hooks do nothing.
- [rule_hooks.py](../scripts/rule_hooks.py) contains the shared checks: Git changes, comments, test results and the log. It is not a hook. The older set of 32 rules is in Git, commit `e62f3b014`.
- When you save `claude_hooks.py` or `rule_hooks.py`, Claude Code and Antigravity use the new code immediately. Codex uses copies. For Codex, install again. Then the owner must approve the hooks.

## Hook doctor

[hook_doctor.py](../scripts/hook_doctor.py) makes sure that the hooks of the three agents obey the [constitution](../.specify/memory/constitution.md). Run it after each change to hook code:

```powershell
python -X utf8 scripts/hook_doctor.py
```

- For each agent, it installs the current source in a temporary home folder. Then it checks install, uninstall, incorrect input and speed. It also checks the live installation. It does not write to the real settings, state or log.
- It runs all hook test suites in parallel. [test_claude_hooks.py](../scripts/test_claude_hooks.py) has one or more tests for each code. The Codex and Antigravity suites run the same tests with their own events, commands and tool filters.
- `LIVE-MATCH` compares the hooks on this computer with the source. `LIVE-TRUST` asks Codex (`codex app-server`) if the six hooks are trusted and on.
- `SKIP` means that the agent is not on this computer.
- `WAIT` is only for Codex. It means that the installation is old or that the owner did not approve a hook. Only the owner can correct this. The doctor shows the necessary action and exits with 0.
- The full run takes one to two minutes. It takes more time on battery power.
- `--quick` does not run the suites. It is not a test run.
- Each code in the constitution must have a test, and each tested code must be in the constitution. If not, the doctor fails.
- It needs Git, Python 3.12 or later and a temporary folder outside this repo. Do not use `-O`.
- `LIVE-TRUST` starts the `app-server` of Codex. That program can write its usual log and state.
- The events are simulated. If an agent sends different events, the doctor does not see it. Look in the log.

## Log and audit

The hooks of the three agents write to `~/.local/state/mcsock-agent/log/`. There is one file for each day, agent and session. Each run writes two lines with the same `id`:
- The start line has the project folder, tool, short action, call id and transcript path.
- The end line has `decision`, `rule`, evidence, `ms` and `error`.

The evidence shows the code files, the missing steps and the snapshot. At Stop, it shows the changed files, the tests and the open items.

Do this review after you work in other projects:

1. Run [hook_audit.py](../scripts/hook_audit.py) with the number of days. You can add a part of a project path.
2. Make sure that the data is complete. Read the lines below "Edits in the session records". They compare the edits in the session files with the log. The correct result is `0 without a hook record`. Find the reason for each NOHOOK, EARLY, UNREAD and NOSTOP. The audit does not include edits from the last minute.
3. Read the result of each rule: reminded, open, settled, or not checked again because the turn was interrupted. These numbers do not show if a reminder was correct.
4. Before you remove a rule, read its reminders (`reason` in the log) with the transcript. Count the incorrect reminders.
5. For each suspect, open the transcript that its log line names. Then select one result: real error, false reminder or justified.
6. For a real error or a hook defect, write a test that fails. Then correct the hook.

| Suspect | Meaning |
|---|---|
| CRASH, CUT | The hook failed and showed a warning (CRASH), or it did not finish (CUT). The call passed without a check |
| NOHOOK | A session on this computer has edits that are not in the log. The hooks were off or did not run, or a log file is lost |
| EARLY | The edits are older than the first log line of that agent. They are from before the installation, or older log files are gone |
| UNREAD | The log has edits of a session, but no session file shows them. The file was moved or removed, or its format changed |
| NOSTOP | Code changed, but there was no Stop for one hour. The turn was interrupted, or the Stop hook did not run |
| BLIND, NOBASE | The hook had no transcript, no Git state or no snapshot for its check |
| OPEN | The turn ended after a reminder, and items were still open |
| LOOP | The hook refused three times in sequence. This can be a false refusal |
| SLOW | A check took more than 3 seconds, or Stop took more than 20 seconds |

- The log stays on this computer for 60 days. Claude Code keeps its session files for a minimum of 30 days by default. Do the review in that time.
- The audit does not find a missing SessionStart. It does not find a missing Stop in a turn without code edits. It does not find a session that has no file and no log line.
- The audit reads only the default folders of the agents, not `CODEX_HOME` or `CLAUDE_CONFIG_DIR`.
- The log has no file content, heredoc text or tool output. It does not include the comments that a refusal quotes.
- The hook hides tokens, passwords, URL queries and similar values by pattern. A secret with an unusual format can stay in the log.
- The log takes approximately 2 ms for each call. A failed log write does not change the decision of a hook.

## Limits

Research:
- A hook shows that the agent did a search. It does not show that the source was good or that the agent used it. The owner uses the lines `Nguồn:` and `Edge case:` to decide that.
- These are not research: the code of the project, a `SKILL.md`, a search that failed and a search that was denied. A search by a subagent is research.
- A small edit also needs research or `Nguồn cũ`.
- YAML, TOML, HTML and CSS are code. Markdown and JSON are not code. The hook ignores files in the temporary folder.
- Claude Code writes the transcript with a delay. The hook waits half a second and reads it again. If the hook does not see a new `Nguồn cũ` line, send the edit again.
- A command can read a library file through a shell variable (`grep x "$f"`). It is research only if the output shows the path.

Changes:
- The hook does not refuse code that a shell command or script writes. Stop finds that code through Git. In a project without Git, only the check before an edit operates.
- Stop reads only the repo of the folder where the request started. It does not see changes in another repo.
- If the user sends a request while Claude works, it is part of the same turn.
- After an interruption, the snapshot stays. Stop still checks the earlier changes, but not those that a reminder already named.
- If an edit makes a file the same as its last commit, Stop does not see a change.
- Stop cannot know who made a change. It also counts edits by the user or by another session. If this occurs, tell the user in the reply.
- The snapshot contains hashes, sizes and times. It contains no source text. In this repo, it takes approximately 0.4 seconds.

Tests and comments:
- The hook finds a test run by its command name (`pytest`, `npm test`, `go test`, `python test_x.py`). It does not see a custom wrapper.
- A failed run cancels an earlier pass. For parallel suites, the number of passes must be equal to the number of suites.
- While a test runs in the background, Stop shows nothing. It checks at the next stop.
- The hook also reminds about tests when the user said that tests can wait. Then tell the user this instead of a test run.
- The hook can report an old comment as new one time. This occurs if a setup tool made the file or if one word of the comment changed.

## Check

Run the [hook doctor](#hook-doctor).
