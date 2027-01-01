---
title: Rule hooks
type: reference
description: The lean hook set of Claude Code, Codex and Antigravity, the hook doctor and the hook log.
---

# Rule hooks

The three agents use one rule set. The core is [claude_hooks.py](../scripts/claude_hooks.py). [Codex](codex-hooks.md) and [Antigravity](agy-hooks.md) use the same core, but they read the evidence in a different way. This page is about Claude Code. The pages of Codex and Antigravity show only the differences.

The hooks do three things. They put short rules in the context at the start. Before a file edit, they check the research, the skills, the code tools and the items that the user named. They read Git one time at the end. They do not predict which files a shell command will write.

The rules are in the [constitution](../.specify/memory/constitution.md). The reasons for a small set are in the [design](hook-lean-design.md) and in [rule-adherence.md](rule-adherence.md).

| Event | Rule | Result |
|---|---|---|
| SessionStart | Short rules | The hook adds the sequence for research and tells which skills and code tools are necessary before code. This is a maximum of 2,000 characters. It does not add the content of a skill |
| SubagentStart | Skills for a subagent | A subagent that can write code gets the short rules and the content of `karpathy-guidelines` and `ponytail`. If the content is longer than 9,500 characters, the subagent gets the names of the skills. A read-only subagent gets nothing |
| UserPromptSubmit | Named items | If the request names a skill, plugin or tool, the hook gives the correct name and the way to load it. The definition of a name is below |
| SessionStart | Notes | The hook adds one line for each item that exists: `PROGRESS.md`, a Spec Kit feature with open tasks, a graphify graph, a design document |
| PreToolUse on `Edit`, `Write`, `NotebookEdit` | Research before code | The hook refuses an edit of a code file until the agent does research for this request. The list of accepted research is below. The same call sent again is also refused |
| PreToolUse on the same tools | Skills before code | The hook refuses an edit of a code file until the main session loads `karpathy-guidelines` and `ponytail`. After a compaction, the session must load them again. A session without code edits does not need them |
| PreToolUse on the same tools | Language tool before code | This applies to an existing Python, JavaScript, TypeScript, C, C++ or Rust file. The hook refuses the edit until the agent uses the tool of that language in this request. One use is enough for all files of that language. The list of accepted uses is below |
| PreToolUse on the same tools | `ast-grep` for the same change | The hook refuses the same change in a third place of one request until the agent runs `ast-grep`. One run is enough for the request. The definition is below |
| PreToolUse on the same tools | Named items | If the request names items and none of them started, the hook refuses an edit of a project file. One started item is enough. A line `Chưa nạp: <name>, <reason>` for each missing name is also enough |
| PreToolUse on the same tools | Skill before structure files | The hook refuses an edit of a structure file until the session loads the skill `icm-architect`. The definition is below |
| PreToolUse on the same tools | Skill before documents | The hook refuses an edit that adds text to a document until the session loads the skill `asd-ste100`. One load of a document skill is enough for the session |
| UserPromptSubmit | Snapshot | The hook records the Git state. Thus Stop sees only the changes after the request |
| Stop | One reminder | The hook shows all open items in one message. The list of items is below. After a reminder, the next stop always passes. If another Stop hook continues the work and files change, the hook checks again |
| Permission rules | No upstream edits | [settings.json](../.claude/settings.json) of this repo denies edits in `skills/*/`, `design/*/`, `mcp-servers/*/` and `tools/*/` |

Accepted research:
- A web search or a web fetch.
- Context7 or `gh search`.
- A cloned or vendored repo.
- The source code of an installed library.
- A line `Nguồn cũ: <link or file>` that names a source from earlier in the session. A file or a folder of the project itself does not count. A vendored repo, an installed library and a cloned repo in the project count.

One refusal names all missing steps.

Accepted loads of a skill:
- A successful call of the `Skill` tool.
- The `/` command of the skill that the owner types.

A part of the `SKILL.md` file, a failed call, a different skill or a line `Chưa nạp:` is not a load.

Accepted use of a language tool:
- A call of the `LSP` tool on an existing code file of that language. An empty result also counts. The call must find a server.
- A run of `pyright`, `tsc`, `clangd`, `cargo check` or `cargo clippy` after a call of `LSP` on such a file failed in this request. If no plugin has a server for that language, the failed call is not necessary. A run that finds errors counts. A run that shows only the version or the help does not count.

A new file, a deletion, an upstream file, a temporary file and a file of another language do not need a language tool.

The same change:
- A change is the words that an edit removes and adds. The equal words around them are not part of it. A change of only spaces or punctuation does not count.
- A place is a file and the text that the edit replaces. The same edit sent again is the same place.
- An edit that writes a full file does not count. A file type that `ast-grep` cannot read also does not count, for example `.ps1` and `.sql`.

If `pyright`, `tsc`, `clangd`, `cargo` or `ast-grep` is not installed or cannot start, the edit passes without it. The hook tells the user one time for each session and writes `absent` to the log. For a language with a server, the call of `LSP` must fail first.

A request names an item if the words that the user typed contain one of these:
- The name of a skill, plugin, CLI or MCP server on this computer.
- A name in the first column of an ICM table. These are the tables in the `CONTEXT.md` of `skills/`, `design/`, `mcp-servers/` and `tools/`. This applies in each project, also if the item is not installed.
- A command in the form `/name`.

The match is loose:
- The separator and the case of letters are not important. `spec-kit`, `spec kit` and `speckit` are equal. This applies to each kind of item.
- For a name in an ICM table, a short form counts. It has two or more words of the name in the same order, for example "figma mcp" for `figma-context-mcp`.
- For a name in an ICM table, the name without the words skill, skills and mcp also counts, for example "karpathy" for `karpathy-skills`.
- For a name in an ICM table, one incorrect letter in a word of seven or more letters is permitted, for example "hallmrak". The first letter must be correct.
- A short form that fits two items does not count.

Some names are also common words, agents or software libraries, for example `research`, `codex` and `motion`. Some short forms are also usual words, for example "ui ux" and "replica". All these count only with `/` before them, or with the word skill, tool or plugin next to them. The list is `COMMON` in [rule_hooks.py](../scripts/rule_hooks.py).

A name of a CLI or an MCP server does not count if it is only the target of the work. An example is "add a button for deepseek harness". Each use of the name must come immediately after `cho`, `của`, `for` or `of`. One or two of the words `cái`, `con`, `bản`, `app`, `the`, `my` and `this` can be between them. A skill, a plugin, a name in an ICM table and `/name` always count.

Accepted use of a named item:
- Skill: one load in the session.
- Plugin: a command, a skill, an agent or an MCP tool of that plugin in this request. For a plugin with a language server, a call of `LSP` on a file of its type also counts. The call must find a server.
- CLI or MCP server: a command of that CLI or a call of that server in this request.
- Item of an ICM table without an installed skill of that name: a read of the full entry file in one call. It is valid for the session. If the entry file belongs to an installed skill, the agent loads that skill. A load of a skill of the same family also counts, for example `speckit-plan` for `spec-kit`. A call of the MCP server with that name also counts.

A structure file is an `.md` file that is not in the current commit. One of these conditions must also be true:
- Its name is `CONTEXT.md` or `AGENTS.md`.
- The current commit does not have its folder. A folder that `mkdir` made is new until a commit contains it.
- It is in this repo.

A file that Git ignores, an upstream file, a deleted file and a file outside a Git project do not count.

These edits of a document do not need `asd-ste100`:
- An edit that only removes text or changes a checkbox. A new punctuation mark is new text.
- An edit of a file that Git ignores, of an upstream file or of a file outside a Git project.

If one of these four skills is not installed, the edit passes without it. The hook tells the owner one time for each session and writes `absent` to the log.

Items that Stop reminds about:
- No test passed after the last code change.
- The change contains new comments.
- Code changed without research.
- Code changed before the session loaded `karpathy-guidelines` and `ponytail`. The reminder names the files.
- A Python, JavaScript, TypeScript, C, C++ or Rust file changed, but the agent did not use its language tool in this request. A new file also counts. A use after the change is enough. If the tool is not installed, there is no reminder.
- A file changed, but a named item did not start. The last reply has no `Chưa nạp:` line for it.
- The reply has no `Nguồn:` or no `Edge case:`.
- Upstream files changed.
- The turn made or changed a structure file, but the session did not load `icm-architect`. A commit or a move in the turn does not hide the file.
- A document has new text, but the session did not load `asd-ste100`.
- The linter of `asd-ste100` finds a hard violation in a changed line of a document.
- A changed line of a document has Vietnamese text.
- In this repo: `check-icm.ps1` fails after a change to an `.md` or `.json` file. It also fails if the structure is not correct, for example a missing row, a wrong number or a route that is too long. [icm_structure.py](../scripts/icm_structure.py) contains these rules. In a worktree, the hook runs the script of the main folder with `-Root <worktree>`. It does not run a script of the worktree, because the owner possibly did not examine that branch.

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

[hook_doctor.py](../scripts/hook_doctor.py) makes sure that the hooks of the three agents obey the [constitution](../.specify/memory/constitution.md). Use the check that fits the step:

| Step | Command | Time |
|---|---|---|
| During a change of one or more rules | `python -X utf8 scripts/hook_doctor.py --only GATE-STE STOP-STE` | Approximately 60 seconds or less for one rule |
| One time after the last change, before a commit | `python -X utf8 scripts/hook_doctor.py` | Approximately 7.5 minutes |

- The run without an option does all checks: the cases, the breaks, all Python tests in `scripts/` and `check-icm.ps1`. Do not run a part of it before or after it on the same code. Such a run gives no new information.
- This run first examines the list of cases, the list of breaks and the documents. If one of them has a defect, it shows the defects after approximately 4 seconds, and the long checks do not start.
- If the full run fails, correct the error. Use the command in the failure or `--only` until it passes. Then do the full run again.

- For each agent, it installs the current source in a temporary home folder. Then it checks install, uninstall, incorrect input and speed. It also checks the live installation. It does not write to the real settings, state or log.
- It plays its own cases. Each case quotes the constitution and compares the answer of the hook with that rule. The cases do not use the hook test suites. Thus they also find an error that a hook and its suite have in common.
- A failure shows the expected result, the actual result, the rule and a command that repeats it.
- It runs all hook test suites in parallel. The hooks of the tests and breaks run in Python programs that stay open. The hooks of the cases, and the tests that measure time, start as separate programs. [test_claude_hooks.py](../scripts/test_claude_hooks.py) has one or more tests for each code. The Codex and Antigravity suites run the same tests with their own events, commands and tool filters.
- `LIVE-MATCH` compares the hooks on this computer with the source. `LIVE-TRUST` asks Codex (`codex app-server`) if the six hooks are trusted and on.
- `SKIP` means that the agent is not on this computer. For a test suite, it means that the suite passed, but some of its tests did not run. The line shows how many.
- `GAP` means that the constitution has the code, but no hook does it. It is not a pass. The list is `NO_HOOK` in the doctor. When a hook does the code, the doctor reports the old list as a failure. At this time, the list is empty.
- `WAIT` is only for Codex. It means that the installation is old or that the owner did not approve a hook. Only the owner can correct this. The doctor shows the necessary action. `WAIT` does not change the exit code.
- The exit code is 0 with no `FAIL` and no `GAP`. It is 1 with a `FAIL`. It is 2 with a `GAP` and no `FAIL`.
- `No case for` names a rule of the constitution that no case checks. In the run without an option, this is a failure.
- The full run takes more time on battery power. Most of the time is the start of programs: Python, Git and PowerShell.
- `--only <rule>` plays the cases of the rule, runs its tests and makes its breaks. It finds them by their names. Thus it does not find an effect on a different rule, and it does not run a test without the name of a rule.
- `--fast` plays all cases and runs all hook tests, and its cases also use the open programs. It does not make the breaks. It does not run `test_agent_doctor.py`, `test_icm_structure.py` and `check-icm.ps1`. Use it for a change of a function that many rules use. It does not examine the start of a hook. Thus it does not replace the full run.
- `--quick` does not run the suites. It is not a test run.
- `--case <name> <agent>` plays one case and shows each event and answer. A name that is not correct shows the list of names.
- A break is a defect that the doctor puts into a copy of the hook code. Each case that `BREAKS` names must find it. A break in the shared code plays only for Claude Code, if the case exists there. In the usual run of the cases, each case still plays for all its agents. `--prove` makes only the breaks. If a break does not fit the new code, correct `BREAKS`.
- Each code in the constitution must have a test, and each tested code must be in the constitution. If not, the doctor fails. The codes in `NO_HOOK` give `GAP`.
- To add a case, first read the rule in the constitution. Do not get the expected result from the hook code. Then add a break to `BREAKS`.
- It needs Git, Python 3.12 or later and a temporary folder outside this repo. Do not use `-O`.
- `LIVE-TRUST` starts the `app-server` of Codex. That program can write its usual log and state.
- The events are simulated. `REAL-EVENTS` compares their field names with the session files of the last 14 days and with the hook log. A simulated field that no real event has is a failure. The report shows only names of fields, tools and codes.
- `Not confirmed by a real session` names the types of events that no session on this computer has. The doctor does not find a new field in a real event.

## Stress cases

[hook_stress.py](../scripts/hook_stress.py) plays 39 difficult cases that have no break in the doctor. Codex, Gemini and Claude wrote them on 2026-12-31. Each case quotes the constitution. All of them pass. 35 more cases found defects. [Spec 013](../specs/013-fix-stress-defects/spec.md) corrected these defects and moved the cases to `hook_doctor.py`.

- The doctor without an option runs this file. To run only this file, use `python -X utf8 scripts/hook_stress.py`. It takes approximately half a minute.
- Put the names of cases after the command to play only these cases and to show each event.
- A `FAIL` is a defect of the hooks. The exit code is then 1.
- After you correct a defect, move its case to `hook_doctor.py` and add a break to `BREAKS`.

## Log and audit

The hooks of the three agents write to `~/.local/state/mcsock-agent/log/`. There is one file for each day, agent and session. Each run writes two lines with the same `id`:
- The start line has the project folder, tool, short action, call id and transcript path.
- The end line has `decision`, evidence, `ms` and `error`. A refusal names each missing step in `missing`. Only a refusal for an upstream file has `rule: upstream`.

The evidence shows the code files, the skills and tools that are not installed (`absent`) and the snapshot. For named items, it shows the names in the request (`named`) and the names that did not start (`unloaded`). At Stop, it shows the changed files, the tests and the open items. It shows `linter: failed` if the linter did not run.

Do this review after you work in other projects:

1. Run [hook_audit.py](../scripts/hook_audit.py) with the number of days. You can add a part of a project path.
2. Make sure that the data is complete. Read the lines below "Edits in the session records". They compare the edits in the session files with the log. The correct result is `0 without a hook record`. Find the reason for each NOHOOK, NOSTART, EARLY, UNREAD and NOSTOP. The audit does not include edits from the last minute.
3. Read the line of each project. `refused` is the number of refusals, and `refused:<step>` is the number of refusals that name this step. Thus the sum of the steps can be larger. Then read the result of each rule: reminded, open, settled, or not checked again because the turn was interrupted. These numbers do not show if a reminder was correct. The hook doctor names the codes that never refused or reminded in a real session.
4. Before you remove a rule, read its reminders (`reason` in the log) with the transcript. Count the incorrect reminders.
5. For each suspect, open the transcript that its log line names. Then select one result: real error, false reminder or justified.
6. For a real error or a hook defect, write a test that fails. Then correct the hook.

| Suspect | Meaning |
|---|---|
| CRASH, CUT | The hook failed and showed a warning (CRASH), or it did not finish (CUT). The call passed without a check |
| NOHOOK | A session on this computer has edits that are not in the log. The hooks were off or did not run, or a log file is lost |
| NOSTART | The session started after the installation of the hooks, but the log has no SessionStart for it |
| EARLY | The edits are older than the first log line of that agent. They are from before the installation, or older log files are gone |
| UNREAD | The log has edits of a session, but no session file shows them. The file was moved or removed, or its format changed |
| NOSTOP | A request has no Stop, and a later request came or the session was quiet for one hour. If the session file shows an interruption, the audit does not name the request. If code changed, it always names the turn |
| BLIND, NOBASE | The hook had no transcript, no Git state or no snapshot for its check |
| OPEN | The turn ended after a reminder, and items were still open |
| LOOP | The same step was missing in three refusals, and no code edit passed between them. For `named`, the three refusals are in one request. This can be a false refusal |
| SLOW | A check took more than 3 seconds, or Stop took more than 20 seconds |

- The log stays on this computer for 60 days. Claude Code keeps its session files for a minimum of 30 days by default. Do the review in that time.
- The audit does not find a session that has no file and no log line. It does not examine the start of a subagent.
- NOSTOP can be incorrect in three cases. The agent waited more than one hour for an answer, the API failed, or the owner interrupted Antigravity. The audit knows no record of an interruption in Antigravity.
- In Antigravity, the hook identifies a request by its text. If the same text comes again, a missing Stop can stay hidden.
- The audit reads the usual folders of the agents. It also reads `CLAUDE_CONFIG_DIR` and `CODEX_HOME`, if they have a value when you run it.
- The audit also reads log lines from before 2026-12-28. Their `rule` shows only the first missing step, and the audit uses `missing`. The labels `steps` and `request` come from the older hook set.
- The log has no file content, heredoc text or tool output. It does not include the comments that a refusal quotes.
- The hook hides tokens, passwords, URL queries and similar values by pattern. A secret with an unusual format can stay in the log.
- The log takes approximately 2 ms for each call. A failed log write does not change the decision of a hook. The hook tells the user one time for each session. Antigravity shows this message only in stderr.

## Limits

Research:
- A hook shows that the agent did a search. It does not show that the source was good or that the agent used it. The owner uses the lines `Nguồn:` and `Edge case:` to decide that.
- These are not research: the code of the project, a `SKILL.md`, a search that failed and a search that was denied. A search by a subagent is research.
- A small edit also needs research or `Nguồn cũ`.
- The folder of a project can have a space in its name. But if a folder or a file in the project has one, the hook reads only a part of that path in a line `Nguồn cũ:`. Then a file of the project can count as a source.
- YAML, TOML, HTML and CSS are code. Markdown and JSON are not code. The hook ignores files in the temporary folder.
- Claude Code writes a message to the transcript only when the full message is complete. In two measurements, this took 11 seconds and more than 20 seconds. Thus the hook cannot see a line `Nguồn cũ:` or `Chưa nạp:` in the same message as the edit. The hook waits half a second and reads again. A longer wait is not possible, because the check must take less than 3 seconds. Send the same edit again.
- A command can read a library file through a shell variable. If the command sets the variable, the hook uses that value. If not, it is research only if the output shows a library path with the same end. For `grep x "$f"`, each library path in the output is sufficient.
- A file directly in a shelf folder is not research, for example `tools/CONTEXT.md`. A file in a vendored repo is.
- Claude Code does not show a failed search if a pipe hides its exit code. Then the hook counts it. If the output shows an HTTP status of 4xx or 5xx, the search does not count.
- The hook reads a command in `cmd /c`, `bash -c` and `powershell -Command`. It ignores quoted text and comments. It does not open a script file.

Code tools:
- A hook shows that the agent used the tool. It does not show that the agent read the result or found all uses.
- The hook finds a run by the name of the program. It does not see a run in a script, for example `npm run typecheck`.
- `tsc` in `node_modules/.bin` counts as not installed if it is not in `PATH`. Then the edit passes.
- These file types are not code for the hooks: `.cc`, `.cxx`, `.hxx`, `.mts`, `.cts` and `.pyi`.
- A shell command can make the same change in many places. The hook does not count these places.
- An edit that passed the hook but failed in the tool also counts as a place.
- A subagent without the `LSP` tool uses the call of the main session. If there is none, only a failed call and then a run of the type checker open the edit.
- If the call of `LSP` fails and a permission rule denies the type checker, the hook refuses the edit. Then the owner must permit the command.
- After a long session, the first refusal can take more than 2 seconds, because the hook reads the full session file ([measurement](../specs/009-require-code-tools/research.md#r9-real-sessions)).

Named items:
- A hook shows that an item started. It does not show that the agent obeyed it.
- A request that only talks about an item, for example "the plugin codex", also counts.
- One word of a longer name does not count. For `google-demo-lab`, "demo lab" counts, but "demo" does not.
- A skill that is not in an ICM table has no short forms. For `game-recon`, "recon" does not count.
- A short form of a new repo can be a usual phrase. If the hook then reminds incorrectly, add that phrase to `COMMON`.
- The hook ignores a name in a path, a link, a code block or pasted text with tags.
- The hook uses `CLAUDE_CONFIG_DIR` and `CODEX_HOME` if they have a value. Its state and its log stay in the home folder. `hook_audit.py` reads the usual folders and these two.
- The hook does not know a plugin that only the desktop app supplies. For an item in the table of `mcp-servers/`, it still sees a call of the server.
- If one call does not show all of an entry file, write the `Chưa nạp:` line.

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
- The Vietnamese check looks for words with letters that are special to Vietnamese. It ignores code, quotes, link targets, words that start with a capital letter and the fixed labels, for example `Nguồn:`. It does not find other languages or Vietnamese without marks. The owner permits this limit, because the documents use only English and Vietnamese.
- If the user asks for a document in another language, the hook still reminds one time. Then tell the user this in the reply.
- The linter reports a long sentence at its first line. If you change only a subsequent line of that sentence, Stop does not report it.
- Stop does not check a file larger than 400 KB. It checks a maximum of 60 changed documents. If more than 200 documents have changes before the request, it does not check the remaining ones.
- If a line moves to another document, it is not new text.
- A subagent that has no `Skill` tool cannot load a skill. Then the main session must load it or edit the file.

Changes:
- The hook does not refuse code that a shell command or script writes. Stop finds that code through Git. In a project without Git, only the check before an edit operates.
- Stop reads only the repo of the folder where the request started. It does not see changes in another repo.
- If the user sends a request while Claude works, it is part of the same turn.
- A message that has only text in tags is automatic, for example the end of a background task. It is not a new request. Text outside the tags makes it a new request.
- After an interruption, the snapshot stays. Stop still checks the earlier changes, but not those that a reminder already named.
- If an edit makes a file the same as its last commit, Stop does not see a change.
- Some files have changes before the request. The snapshot keeps the hash of a maximum of 200 such files of less than 400 KB. For other files, a new time of the file counts as a change.
- Stop cannot know who made a change. It also counts edits by the user or by another session. If this occurs, tell the user in the reply. The time of the change does not help, because two sessions can run commands at the same time ([evidence](../specs/008-examine-code-hooks/research.md#r7-files-that-another-session-changed-l2)).
- The snapshot contains hashes, sizes and times. For a changed document, it contains one checksum for each word. It contains no source text. In this repo, it takes approximately 0.4 seconds.

Tests and comments:
- The hook finds a test run by its command name (`pytest`, `npm test`, `go test`, `python test_x.py`). It does not see a custom wrapper, also if the names of test files come after it. The name of a script must contain `test`.
- A failed run cancels an earlier pass. For parallel suites, the number of passes must be equal to the number of suites. A run that found no test is a failed run. A run that skipped each test is also a failed run.
- If the turn deleted code, a new file in the same folder after the test can cause one more reminder about tests.
- In HTML, Vue and Svelte, the hook reads the code in `<script>` and `<style>`. It does not read the attributes of a tag as code.
- If another Stop hook (for example `/goal`) continues the work after a reminder, there is no second reminder. The log still shows the open items.
- While a test runs in the background, Stop shows nothing. It checks at the next stop.
- The hook also reminds about tests when the user said that tests can wait. Then tell the user this instead of a test run.
- The hook can report an old comment as new one time. This occurs if a setup tool made the file or if one word of the comment changed.

## Check

Run the [hook doctor](#hook-doctor).
