---
title: Rule hooks
type: reference
description: The lean hook set of Claude Code, Codex and Antigravity, the hook doctor and the hook log.
---

# Rule hooks

The three agents use one rule set. The core is [claude_hooks.py](../scripts/claude_hooks.py). [Codex](codex-hooks.md) and [Antigravity](agy-hooks.md) use the same core, but they read the evidence in a different way. This page is about Claude Code. The pages of Codex and Antigravity show only the differences.

The hooks do three things. They put the necessary text in the context at the start. They check the research and the two document skills before a file edit. They read Git one time at the end. They do not predict which files a shell command will write.

The rules are in the [constitution](../.specify/memory/constitution.md). The reasons for a small set are in the [design](hook-lean-design.md) and in [rule-adherence.md](rule-adherence.md).

| Event | Rule | Result |
|---|---|---|
| SessionStart, SubagentStart | Skills in context | The hook adds the text of `karpathy-guidelines` and `ponytail`, and the sequence for research. This is approximately 1,700 tokens. It does not do this on resume or fork, because the text is already there. A read-only subagent gets nothing |
| SessionStart | Notes | The hook adds one line for each item that exists: `PROGRESS.md`, a Spec Kit feature with open tasks, a graphify graph, a design document |
| PreToolUse on `Edit`, `Write`, `NotebookEdit` | Research before code | The hook refuses an edit of a code file until the agent does research for this request. The list of accepted research is below. The same call sent again is also refused |
| PreToolUse on the same tools | Skill before structure files | The hook refuses an edit of a structure file until the session loads the skill `icm-architect`. The definition is below |
| PreToolUse on the same tools | Skill before documents | The hook refuses an edit that adds text to a document until the session loads the skill `asd-ste100`. For the two skills, one refusal names all missing steps, and one load is enough for the session |
| UserPromptSubmit | Snapshot | The hook records the Git state. Thus Stop sees only the changes after the request |
| Stop | One reminder | The hook shows all open items in one message. The list of items is below. After a reminder, the next stop always passes. If another Stop hook continues the work and files change, the hook checks again |
| Permission rules | No upstream edits | [settings.json](../.claude/settings.json) of this repo denies edits in `skills/*/`, `design/*/`, `mcp-servers/*/` and `tools/*/` |

Accepted research:
- A web search or a web fetch.
- Context7 or `gh search`.
- A cloned or vendored repo.
- The source code of an installed library.
- A line `Nguồn cũ: <link or file>` that names a source from earlier in the session.

Accepted loads of `icm-architect` and `asd-ste100`:
- A successful call of the `Skill` tool.
- The command `/icm-architect` or `/asd-ste100` that the owner types.

A part of the `SKILL.md` file, a failed call, a different skill or a line `Chưa nạp:` is not a load.

A structure file is an `.md` file that is not in the current commit. One of these conditions must also be true:
- Its name is `CONTEXT.md` or `AGENTS.md`.
- The current commit does not have its folder. A folder that `mkdir` made is new until a commit contains it.
- It is in this repo.

A file that Git ignores, an upstream file, a deleted file and a file outside a Git project do not count.

These edits of a document do not need `asd-ste100`:
- An edit that only removes text or changes a checkbox.
- An edit of a file that Git ignores, of an upstream file or of a file outside a Git project.

If one of the two skills is not installed, the edit passes without it. The hook tells the owner one time for each session and writes `absent` to the log.

Items that Stop reminds about:
- No test passed after the last code change.
- The change contains new comments.
- Code changed without research.
- The reply has no `Nguồn:` or no `Edge case:`.
- Upstream files changed.
- The turn made or changed a structure file, but the session did not load `icm-architect`. A commit or a move in the turn does not hide the file.
- A document has new text, but the session did not load `asd-ste100`.
- The linter of `asd-ste100` finds a hard violation in a changed line of a document.
- A changed line of a document has Vietnamese text.
- In this repo: `check-icm.ps1` fails after a change to an `.md` or `.json` file. In a worktree, the hook runs the script of the main folder with `-Root <worktree>`. It does not run a script of the worktree, because the owner possibly did not examine that branch.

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
- It plays its own cases. Each case quotes the constitution and compares the answer of the hook with that rule. The cases do not use the hook test suites. Thus they also find an error that a hook and its suite have in common.
- A failure shows the expected result, the actual result, the rule and a command that repeats it.
- It runs all hook test suites in parallel. [test_claude_hooks.py](../scripts/test_claude_hooks.py) has one or more tests for each code. The Codex and Antigravity suites run the same tests with their own events, commands and tool filters.
- `LIVE-MATCH` compares the hooks on this computer with the source. `LIVE-TRUST` asks Codex (`codex app-server`) if the six hooks are trusted and on.
- `SKIP` means that the agent is not on this computer.
- `GAP` means that the constitution has the code, but no hook does it. It is not a pass. The list is `NO_HOOK` in the doctor. When a hook does the code, the doctor reports the old list as a failure.
- `WAIT` is only for Codex. It means that the installation is old or that the owner did not approve a hook. Only the owner can correct this. The doctor shows the necessary action. `WAIT` does not change the exit code.
- The exit code is 0 with no `FAIL` and no `GAP`. It is 1 with a `FAIL`. It is 2 with a `GAP` and no `FAIL`.
- `No case for` names a rule of the constitution that no case checks.
- The full run takes approximately two minutes. It takes more time on battery power.
- `--quick` does not run the suites. It is not a test run.
- `--case <name> <agent>` plays one case and shows each event and answer. A name that is not correct shows the list of names.
- `--prove` takes approximately one minute. It breaks a copy of the hook code, one behavior at a time. Each case that `BREAKS` names must find that break. Run it after you change a case or hook code. If a break does not fit the new code, correct `BREAKS`.
- Each code in the constitution must have a test, and each tested code must be in the constitution. If not, the doctor fails. The codes in `NO_HOOK` give `GAP`.
- To add a case, first read the rule in the constitution. Do not get the expected result from the hook code. Then add a break to `BREAKS`.
- It needs Git, Python 3.12 or later and a temporary folder outside this repo. Do not use `-O`.
- `LIVE-TRUST` starts the `app-server` of Codex. That program can write its usual log and state.
- The events are simulated. `REAL-EVENTS` compares their field names with the session files of the last 14 days and with the hook log. A simulated field that no real event has is a failure. The report shows only names of fields, tools and codes.
- `Not confirmed by a real session` names the types of events that no session on this computer has. The doctor does not find a new field in a real event.

## Log and audit

The hooks of the three agents write to `~/.local/state/mcsock-agent/log/`. There is one file for each day, agent and session. Each run writes two lines with the same `id`:
- The start line has the project folder, tool, short action, call id and transcript path.
- The end line has `decision`, `rule`, evidence, `ms` and `error`.

The evidence shows the code files, the missing steps (`missing`), the skills that are not installed (`absent`) and the snapshot. At Stop, it shows the changed files, the tests and the open items. It shows `linter: failed` if the linter did not run.

Do this review after you work in other projects:

1. Run [hook_audit.py](../scripts/hook_audit.py) with the number of days. You can add a part of a project path.
2. Make sure that the data is complete. Read the lines below "Edits in the session records". They compare the edits in the session files with the log. The correct result is `0 without a hook record`. Find the reason for each NOHOOK, EARLY, UNREAD and NOSTOP. The audit does not include edits from the last minute.
3. Read the result of each rule: reminded, open, settled, or not checked again because the turn was interrupted. These numbers do not show if a reminder was correct. The hook doctor names the codes that never refused or reminded in a real session.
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

Structure files:
- A hook shows that the agent loaded `icm-architect`. It does not show that the agent obeyed the skill.
- A file that is on the disk but not in the commit stays a structure file. Thus an edit of it also needs the skill, also if the edit only changes a checkbox.
- `PROGRESS.md` has no exemption. A new `PROGRESS.md` in this repo needs the skill.
- The hook compares names in the form that Git uses. `context.md` is not `CONTEXT.md`.
- A Git worktree of this repo is this repo, in any folder on the disk. The hook counts its paths from the folder of the worktree. A clone is a different project.
- If Git cannot read the commit, the rule does not apply. The log shows `git: failed`.

Documents:
- A document is an `.md` file. In this repo, the hook ignores `.claude/`, `.specify/templates/` and `anti-claudex/gemini-plugin-cc/`. A different Git project in one of these folders is not this repo, thus its documents count. An upstream folder stays upstream, also if it has its own `.git`.
- A hook shows that the agent loaded the skill. It does not show that the text is correct in all details.
- The Vietnamese check looks for words with letters that are special to Vietnamese. It ignores code, quotes, link targets, words that start with a capital letter and the fixed labels, for example `Nguồn:`. It does not find other languages or Vietnamese without marks.
- If the user asks for a document in another language, the hook still reminds one time. Then tell the user this in the reply.
- The linter reports a long sentence at its first line. If you change only a subsequent line of that sentence, Stop does not report it.
- Stop does not check a file larger than 400 KB. It checks a maximum of 60 changed documents. If more than 200 documents have changes before the request, it does not check the remaining ones.
- If a line moves to another document, it is not new text.
- A subagent that has no `Skill` tool cannot load a skill. Then the main session must load it or edit the file.

Changes:
- The hook does not refuse code that a shell command or script writes. Stop finds that code through Git. In a project without Git, only the check before an edit operates.
- Stop reads only the repo of the folder where the request started. It does not see changes in another repo.
- If the user sends a request while Claude works, it is part of the same turn.
- After an interruption, the snapshot stays. Stop still checks the earlier changes, but not those that a reminder already named.
- If an edit makes a file the same as its last commit, Stop does not see a change.
- Stop cannot know who made a change. It also counts edits by the user or by another session. If this occurs, tell the user in the reply.
- The snapshot contains hashes, sizes and times. For a changed document, it contains one checksum for each word. It contains no source text. In this repo, it takes approximately 0.4 seconds.

Tests and comments:
- The hook finds a test run by its command name (`pytest`, `npm test`, `go test`, `python test_x.py`). It does not see a custom wrapper.
- A failed run cancels an earlier pass. For parallel suites, the number of passes must be equal to the number of suites.
- If another Stop hook (for example `/goal`) continues the work after a reminder, there is no second reminder. The log still shows the open items.
- While a test runs in the background, Stop shows nothing. It checks at the next stop.
- The hook also reminds about tests when the user said that tests can wait. Then tell the user this instead of a test run.
- The hook can report an old comment as new one time. This occurs if a setup tool made the file or if one word of the comment changed.

## Check

Run the [hook doctor](#hook-doctor).
