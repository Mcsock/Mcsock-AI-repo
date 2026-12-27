---
title: Rule hooks
type: reference
description: The lean Claude Code hook set, the hook doctor and the hook log.
---

# Rule hooks

One script, [claude_hooks.py](../scripts/claude_hooks.py). It never guesses what a shell command will write: it puts what is needed in context at the start, checks research before a file edit, and looks at Git once at the end. Why so few rules: [design](hook-lean-design.md), [rule-adherence.md](rule-adherence.md). The rules themselves: [constitution](../.specify/memory/constitution.md), section "Claude Code".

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
- Back to the older set: `python scripts/claude_hooks.py uninstall`, then `python scripts/rule_hooks.py install`. Never install both.
- [rule_hooks.py](../scripts/rule_hooks.py) stays: it holds the checks that Claude Code, Codex and Antigravity share.

## Hook doctor

[hook_doctor.py](../scripts/hook_doctor.py) checks that the hooks of Claude Code, Codex and Antigravity do what the [constitution](../.specify/memory/constitution.md) sets out. Run it after every change to hook code:

```powershell
python -X utf8 scripts/hook_doctor.py
```

- For Codex and Antigravity it installs the current source into a temporary home, then plays each agent: the same edits, reads, searches and stops go through the registered commands and tool filters. It writes nothing to the real settings, state or log.
- `LIVE-MATCH` compares what is registered on this computer with what the source installs. `LIVE-TRUST` asks Codex (`codex app-server`) whether it runs the four hooks. An agent that is not on the computer is reported as `SKIP`. For Codex, an older install or an unapproved hook is `WAIT`: only the owner can finish it, so it is shown with what to do, but the doctor still exits with 0 and Stop does not remind.
- For Claude Code the rules are played by [test_claude_hooks.py](../scripts/test_claude_hooks.py), one test or more per code; the doctor adds install, broken input, speed and `LIVE-MATCH`.
- It also runs all hook test suites, in parallel. The whole run takes one to two minutes, longest on battery. `--quick` leaves the suites out (20 to 30 seconds); the Stop hooks of Codex and Antigravity use it, and it does not count as a test run. The Claude Code rules are not played then.
- Each code in the constitution needs a case or test and the other way round, or the doctor fails. [test_hook_doctor.py](../scripts/test_hook_doctor.py) breaks the hooks on purpose and checks that the doctor notices.
- It needs Git and Python 3.12 or later, a temporary folder outside this repository, and no `-O`. `LIVE-TRUST` starts Codex's own `app-server`, which may write its usual log and state.
- The events are simulated. A change in what an agent really sends is not seen here; look for it in the log.

## Log and audit

The hooks of all three agents write to `~/.local/state/mcsock-agent/log/`, one file per day, agent and session. Each run adds two lines with the same `id`: one at the start (project folder, tool, short action, call id, transcript path) and one at the end (`decision`, `rule`, evidence, `ms`, `error`). The evidence covers the code files found, missing steps, the snapshot, and at Stop the changed files, tests, unseen diffs and open checks.

To review after working in other projects:

1. Run [hook_audit.py](../scripts/hook_audit.py) with the number of days and, if wanted, part of a project path. For Claude Code it first shows, for each rule, how often it reminded, how often that was still open afterwards, and whether edits passed the research gate by a lookup or by `Nguồn cũ`. Use this to decide which rule to drop.
2. Take each suspect to the transcript named in its log line, and decide: real slip, false reminder, or justified.
3. Reproduce a real slip or hook fault as a failing test, then fix the hook.

| Suspect | Meaning |
|---|---|
| CRASH, CUT | The hook failed (it also shows a warning), or never finished. The call then went through unchecked |
| NOHOOK | A watched call has no log line (Claude, from the transcript), or finished without a check before it (Codex) |
| BLIND, NOBASE | The hook had no transcript, Git state or snapshot to check with |
| LATE | Codex and Antigravity: only Stop saw the edit. The commands before it show which pattern is missing |
| OPEN | The turn ended after a reminder with checks still open |
| LOOP, RESENT | Three refusals in a row, or a call allowed when sent again: possible false refusals |
| SLOW | Over 3 seconds, or over 20 at Stop |

The log stays on this computer for 60 days. It holds no file content, heredoc text or tool output, and the comments a refusal quotes are left out. Tokens, passwords, URL queries and similar values are masked by pattern, so an unusual secret in a command can remain. It costs about 2 ms per call, and a failure to write it never changes what a hook decides.

## Limits

- A hook proves that something was looked up, not that the source was good or was used. The lines `Nguồn:` and `Edge case:` let the owner judge that.
- Reading the project's own code or a `SKILL.md` is not research. A failed or denied search does not count. A search by a subagent does.
- Small edits need research or `Nguồn cũ` too. YAML, TOML, HTML and CSS count as code; Markdown and JSON do not. Files in the temp folder are exempt.
- Claude Code writes the transcript with a delay. The hook waits half a second and reads again, so a `Nguồn cũ` line right before the edit is rarely missed; if it is, the next try passes.
- Code written by a shell command or script is not refused beforehand. Stop finds it through Git. In a project without Git, only the check before an edit works.
- Stop looks at the repository of the folder where the request started. Changes in another repository are not seen.
- A request sent while Claude is still working belongs to the same turn. After an interruption the snapshot stays, so earlier changes are still checked, unless they were already named in a reminder.
- The Stop check cannot tell who made a change: edits by the user or another session during the turn count too. Say so when it asks.
- Test runs are found by command name (`pytest`, `npm test`, `go test`, `python test_x.py`), so a custom wrapper is not seen. A failed run cancels an earlier pass. Suites run in parallel count only when as many passes are shown as suites were started. While a test runs in the background, Stop stays silent and checks at the next stop.
- Comments in files that a setup tool generated, and old comments with a changed word, can be named once as new.
- A library file read through a shell variable (`grep x "$f"`) counts when its path is printed.
- The reminder about tests also comes when the user said tests can wait. The agent may then say so instead of running them.
- The snapshot stores hashes, sizes and times, no source text. In this repo it takes about 0.4 seconds.
- [Codex hooks](codex-hooks.md) and [Antigravity hooks](agy-hooks.md) still use the older, longer rule set.

## Limits of the older set

Codex and Antigravity only.

- A project root is the nearest folder with `.git`, else `graphify-out/`, `.specify/` or `README.md`. Without any of them the project is never counted as large.
- Shell edits are found by pattern (`>`, `tee`, `sed -i`, `cp`, `mv`, `git apply` with a patch file, `Set-Content`, `New-Item -Value`, `open(..., 'w')`). `TEMP`, `TMP`, `TMPDIR`, `HOME` and `USERPROFILE` are known. An edit by a formatter, a script file or a path in an unknown variable is not refused beforehand; in a Git project the Stop check finds it.
- Text that is only written does not count: a heredoc into a document, a `-Value`, a commit message. A script written by a heredoc counts when the same command runs it with an interpreter. A `>` inside quotes is ignored for `git`, `gh`, `grep`, `rg`, `findstr`, `Select-String`, `echo`, `printf` and `Write-Host`, unless the output goes to a shell or interpreter. After other commands, such as `awk`, it still counts as a write.
- Slide or chart code inside a string of an edited file is not a design. A script that runs and holds such code as a whole string still counts, because it may write it to a file. So does a text file with such code that is passed to a script in the same command. Running an existing script file is not seen.
- Styling is found by pattern (`className=`, `fg_color=`, `padx=`, `.grid(`, `add_slide(`, `Inches(`). Every `use_figma`, `create-design` and image generation call counts as design, a read-only `use_figma` script too.
- A shell script that writes to a place the hook cannot read counts as a code edit when a code file is named in the script or on the line that calls it, also when it only edits Markdown. Names in other parts of the command do not count. With Git, the Stop check finds what really changed.
- New and deleted files need a test run but no diff view. The time of a deletion is unknown, so an earlier test run can count for it. A command that runs tests and then edits code counts as tested.
- A diff cut by the tool counts once its saved file is read, in part or whole. A diff piped to `grep`, `cut` or a short `head`, and `--stat`, do not count.
- Test runs are found by command name (`pytest`, `npm test`, `go test`, `python test_x.py`), so a custom wrapper is not seen. A failed run cancels an earlier pass. Output hidden by a pipe or a file counts only when it shows a pass. Suites run in parallel, or printed with a label such as `r0:OK`, count only when as many passes are shown as suites were started; a loop over `$(...)` or `{0..3}` cannot be counted. A background run counts from its start, once it ends with exit code 0.

## Check

Run the [hook doctor](#hook-doctor).
