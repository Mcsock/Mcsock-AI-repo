---
title: Rule hooks
type: reference
description: The lean hook set of Claude Code, Codex and Antigravity, the hook doctor and the hook log.
---

# Rule hooks

One rule set for three agents. The core is [claude_hooks.py](../scripts/claude_hooks.py); [Codex](codex-hooks.md) and [Antigravity](agy-hooks.md) reuse it and only replace how evidence is read, so this page describes Claude Code and theirs list what differs. It never guesses what a shell command will write: it puts what is needed in context at the start, checks research before a file edit, and looks at Git once at the end. Why so few rules: [design](hook-lean-design.md), [rule-adherence.md](rule-adherence.md). The rules themselves: [constitution](../.specify/memory/constitution.md).

| Event | Rule | What happens |
|---|---|---|
| SessionStart, SubagentStart | Skills in context | The text of `karpathy-guidelines` and `ponytail` and the order for research are added, about 1,700 tokens. Not on resume or fork, where they are already there. Read-only subagents get nothing |
| SessionStart | Notes | One line for each thing that exists: `PROGRESS.md`, a Spec Kit feature with open tasks, a graphify graph, a design document |
| PreToolUse on `Edit`, `Write`, `NotebookEdit` | Research before code | An edit of a code file is refused until something outside the project's own code was looked up for this request: web search or fetch, Context7, `gh search`, a cloned or vendored repo, installed library source. Sending the same call again does not help. A line `Nguồn cũ: <link or file>` passes when it names a source looked up earlier in the session |
| UserPromptSubmit | Snapshot | Remembers the Git state, so Stop sees only what changed since the request |
| Stop | One reminder | Names everything still open at once: no passing test after the last code change, new comments, code changed without research, no `Nguồn:` or `Edge case:` in the reply, changed upstream files, and in this repo a failing `check-icm.ps1` after `.md` or `.json` changes. The next stop always passes |
| Permission rules | Never edit upstream | [settings.json](../.claude/settings.json) of this repo denies edits inside `skills/*/`, `design/*/`, `mcp-servers/*/`, `tools/*/` |

## Use

```powershell
python scripts/claude_hooks.py install
python scripts/claude_hooks.py uninstall
python scripts/claude_hooks.py check
python -X utf8 scripts/hook_audit.py 14 my-project
```

- `install` merges into `~/.claude/settings.json`, replaces the older hook set, keeps other settings and hooks, and saves a `.bak` copy beside it. It applies to every project.
- `check` says whether the installed hooks match the source, are switched on and run without the older set.
- Run `install` again after moving this repo or Python. If the script is missing, the hooks do nothing.
- [rule_hooks.py](../scripts/rule_hooks.py) holds the shared checks: Git changes, comments, test results, the log. It is not a hook by itself any more. The older set of 32 rules is in the Git history, commit `e62f3b014`.
- A change to `claude_hooks.py` or `rule_hooks.py` reaches Claude Code and Antigravity at once. Codex runs copies: install again and let the owner approve.

## Hook doctor

[hook_doctor.py](../scripts/hook_doctor.py) checks that the hooks of Claude Code, Codex and Antigravity do what the [constitution](../.specify/memory/constitution.md) sets out. Run it after every change to hook code:

```powershell
python -X utf8 scripts/hook_doctor.py
```

- It installs the current source into a temporary home for each agent, then checks install and uninstall, broken input, speed and the live install. It writes nothing to the real settings, state or log.
- It runs all hook test suites in parallel. The rules are played there: [test_claude_hooks.py](../scripts/test_claude_hooks.py) holds one test or more per code, and the Codex and Antigravity suites play the same tests through their own events, registered commands and tool filters.
- `LIVE-MATCH` compares what is registered on this computer with what the source installs. `LIVE-TRUST` asks Codex (`codex app-server`) whether it runs the six hooks. An agent that is not on the computer is reported as `SKIP`. For Codex, an older install or an unapproved hook is `WAIT`: only the owner can finish it, so it is shown with what to do, but the doctor still exits with 0.
- The whole run takes one to two minutes, longest on battery. `--quick` leaves the suites out, so no rule is played, and it does not count as a test run.
- Each code in the constitution needs a test and the other way round, or the doctor fails.
- It needs Git and Python 3.12 or later, a temporary folder outside this repository, and no `-O`. `LIVE-TRUST` starts Codex's own `app-server`, which may write its usual log and state.
- The events are simulated. A change in what an agent really sends is not seen here; look for it in the log.

## Log and audit

The hooks of all three agents write to `~/.local/state/mcsock-agent/log/`, one file per day, agent and session. Each run adds two lines with the same `id`: one at the start (project folder, tool, short action, call id, transcript path) and one at the end (`decision`, `rule`, evidence, `ms`, `error`). The evidence covers the code files found, missing steps, the snapshot, and at Stop the changed files, tests and open checks.

To review after working in other projects:

1. Run [hook_audit.py](../scripts/hook_audit.py) with the number of days and, if wanted, part of a project path.
2. Check first that the data is whole: the lines under "Edits in the session records" compare the edits in the session files of all three agents with the log. Expect `0 without a hook record` and no NOHOOK, EARLY, UNREAD or NOSTOP that you cannot explain. Edits of the last minute are left out.
3. Read what came of each rule: reminded, still open, settled, never checked again (the turn was interrupted). These counts do not say whether a reminder was right. Before dropping a rule, read its reminders (`reason` in the log) with the transcript and count the wrong ones.
4. Take each suspect to the transcript named in its log line, and decide: real slip, false reminder, or justified.
5. Reproduce a real slip or hook fault as a failing test, then fix the hook.

| Suspect | Meaning |
|---|---|
| CRASH, CUT | The hook failed (it also shows a warning), or never finished. The call then went through unchecked |
| NOHOOK | A session on this computer has edits that are not in the log: the hooks were off or skipped, or a log file was lost |
| EARLY | Edits from before the first log line of that agent: made before the install, or older log files are gone |
| UNREAD | The log has edits of a session that no session file shows: the file was moved or deleted, or its format changed |
| NOSTOP | Code was edited and no Stop followed for an hour: interrupted, or the Stop hook did not run |
| BLIND, NOBASE | The hook had no transcript, Git state or snapshot to check with |
| OPEN | The turn ended after a reminder with checks still open |
| LOOP | Three refusals in a row: a possible false refusal |
| SLOW | Over 3 seconds, or over 20 at Stop |

The log stays on this computer for 60 days. Claude Code keeps its own session files for at least 30 days by default, so review within that time. The audit does not notice a missing SessionStart, a missing Stop in a turn without code edits, or a session that left neither a file nor a log line. It reads the default folders of the three agents, not `CODEX_HOME` or `CLAUDE_CONFIG_DIR`. It holds no file content, heredoc text or tool output, and the comments a refusal quotes are left out. Tokens, passwords, URL queries and similar values are masked by pattern, so an unusual secret in a command can remain. It costs about 2 ms per call, and a failure to write it never changes what a hook decides.

## Limits

- A hook proves that something was looked up, not that the source was good or was used. The lines `Nguồn:` and `Edge case:` let the owner judge that.
- Reading the project's own code or a `SKILL.md` is not research. A failed or denied search does not count. A search by a subagent does.
- Small edits need research or `Nguồn cũ` too. YAML, TOML, HTML and CSS count as code; Markdown and JSON do not. Files in the temp folder are exempt.
- Claude Code writes the transcript with a delay. The hook waits half a second and reads again, so a `Nguồn cũ` line right before the edit is rarely missed; if it is, the next try passes.
- Code written by a shell command or script is not refused beforehand. Stop finds it through Git. In a project without Git, only the check before an edit works.
- Stop looks at the repository of the folder where the request started. Changes in another repository are not seen.
- A request sent while Claude is still working belongs to the same turn. After an interruption the snapshot stays, so earlier changes are still checked, unless they were already named in a reminder.
- An edit that puts a file back to exactly its last commit is not seen as a change.
- The Stop check cannot tell who made a change: edits by the user or another session during the turn count too. Say so when it asks.
- Test runs are found by command name (`pytest`, `npm test`, `go test`, `python test_x.py`), so a custom wrapper is not seen. A failed run cancels an earlier pass. Suites run in parallel count only when as many passes are shown as suites were started. While a test runs in the background, Stop stays silent and checks at the next stop.
- Comments in files that a setup tool generated, and old comments with a changed word, can be named once as new.
- A library file read through a shell variable (`grep x "$f"`) counts when its path is printed.
- The reminder about tests also comes when the user said tests can wait. The agent may then say so instead of running them.
- The snapshot stores hashes, sizes and times, no source text. In this repo it takes about 0.4 seconds.

## Check

Run the [hook doctor](#hook-doctor).
