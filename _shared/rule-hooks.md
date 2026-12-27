---
title: Rule hooks
type: reference
description: Claude Code hooks that enforce the few rules a machine can check.
---

# Rule hooks

One script, [rule_hooks.py](../scripts/rule_hooks.py). It adds about 80 tokens at session start, and more only when a call is refused, a check fails, or a line below applies. Why hooks: [rule-adherence.md](rule-adherence.md).

| Event | Rule | What happens |
|---|---|---|
| PreToolUse | Every code task: `karpathy-guidelines`, `ponytail`, research | A code edit is refused until both skills are loaded and a source was searched in the session (web search or fetch, Context7, `gh search`, `yt-dlp`, Agent Reach tools, an outside page in the browser) |
| PreToolUse | After compaction: both skills again | The next code edit is refused until `karpathy-guidelines` and `ponytail` are loaded again |
| PreToolUse | New request: research again | The first code edit of each later user message is refused once if nothing was searched since that message. The same call sent again passes, for a message that only continues the same task |
| PreToolUse | Large project (50 code files, 5,000 lines of code, or a graph already built; git not needed): `graphify` | Also asks for one `graphify query`. Smaller projects are never asked. Without the `graphify` command nothing is refused: SessionStart says it is missing |
| PreToolUse | Spec Kit already in use (`.specify/` and a feature folder) | Also asks to read the active feature's `spec.md`, `plan.md` or `tasks.md`. Projects without it are never asked |
| PreToolUse | UI look: `ui-ux-pro-max` | An edit that changes how a UI looks (CSS, HTML, theme JSON, styling or layout lines in other code; Python only in files that import a GUI toolkit) is refused until a design skill is loaded and the project's `DESIGN.md` or `design-system/**/MASTER.md`, if any, is read. Logic edits in the same file are not asked |
| PreToolUse | Every other design: design guide | A Canva, Figma, Google Slides, Docs or Sheets edit that changes the look, a script that lays out slides, Word or Excel files, PDFs, images or charts (python-pptx, python-docx, openpyxl styles, reportlab, matplotlib, seaborn, plotly, PIL drawing, pptxgenjs, docx, pdfkit, jspdf; temp folder included) and an SVG file are refused until impeccable's [craft floor](../design/impeccable/.agents/skills/impeccable/reference/craft-floor.md) or a design skill is read. Text, notes and plain data edits are not asked, and these design edits bring no code rules |
| PreToolUse | ICM first | Writing a new `CONTEXT.md` is refused until `icm-architect` is loaded |
| PreToolUse | Never edit upstream | Edits inside `skills/*/`, `design/*/`, `mcp-servers/*/`, `tools/*/` of this repo are refused |
| PreToolUse | No comments in code | An edit or a shell heredoc that adds a comment (whole line or end of line, in every language watched) or a docstring is refused once. The same call sent again passes, for comments the user asked for or the runtime needs |
| SessionStart | Code steps | One line names the two skills and the research step, so fewer edits are refused and sent twice |
| SessionStart | Checkpoints | After compaction, resume or fork, one line points to `PROGRESS.md` if it exists |
| SessionStart | Large project, Spec Kit | One line each, only when they apply |
| SessionStart | Design | One line in a project with a design document, or with a Canva, Figma, Google Slides, Docs or Sheets link in `PROGRESS.md`, `README.md` or `CLAUDE.md` |
| Stop | Spec Kit tasks | If code changed after the last `tasks.md` update and tasks are open, reminds once |
| Stop | Tests, diff, comments, steps | In a Git project, compares the code files with a snapshot taken before the first call that may change files. For each change it asks for a test run that passed after it, a full `git diff` of every changed file, removal of new comments, and any skipped skill or research step. Without Git it asks for the test run only. It reminds again only after a new change, three times at most |
| Stop | Look at the design | If the look changed and no image was viewed since, reminds once to render and view it, or to say it was not checked by eye |
| Stop | Verify after edits | In this repo, runs `check-icm.ps1` when `.md` or `.json` files changed, and reports changed upstream files. Each state is reported once per session |

## Use

```powershell
python scripts/rule_hooks.py install
python scripts/rule_hooks.py uninstall
python scripts/rule_hooks.py report
python -X utf8 scripts/hook_audit.py 14 my-project
```

- `install` merges into `~/.claude/settings.json`, keeps other settings and hooks, and saves a `.bak` copy beside it. It applies to every project.
- `report` reads local session logs and counts sessions that loaded each skill and searched a source before the first code edit.
- Run `install` again after moving this repo or Python. If the script is missing, the hooks do nothing.
- The hooks start Python directly, without Git Bash (about 90 ms per call with the log, instead of 200). This needs Claude Code 2.1.139 or later; an older install keeps working until `install` runs again.

## Log and audit

Both hooks write to `~/.local/state/mcsock-agent/log/`, one file per day, agent and session. Each run adds two lines with the same `id`: one at the start (project folder, tool, short action, call id, transcript path) and one at the end (`decision`, `rule`, evidence, `ms`, `error`). The evidence covers the code files found, missing steps, the snapshot, and at Stop the changed files, tests, unseen diffs and open checks.

To review after working in other projects:

1. Run [hook_audit.py](../scripts/hook_audit.py) with the number of days and, if wanted, part of a project path.
2. Take each suspect to the transcript named in its log line, and decide: real slip, false reminder, or justified.
3. Reproduce a real slip or hook fault as a failing test, then fix the hook.

| Suspect | Meaning |
|---|---|
| CRASH, CUT | The hook failed, or never finished. The call then went through unchecked |
| NOHOOK | A watched call has no log line (Claude, from the transcript), or finished without a check before it (Codex) |
| BLIND, NOBASE | The hook had no transcript, Git state or snapshot to check with |
| LATE | Only Stop saw the edit. The commands before it show which pattern is missing |
| OPEN | The turn ended after a reminder with checks still open |
| LOOP, RESENT | Three refusals in a row, or a call allowed when sent again: possible false refusals |
| SLOW | Over 3 seconds, or over 20 at Stop |

The log stays on this computer for 60 days. It holds no file content, heredoc text or tool output, except the few words of a new comment that a refusal quotes. Tokens, passwords, URL queries and similar values are masked by pattern, so an unusual secret in a command can remain. It costs about 2 ms per call, and a failure to write it never changes what a hook decides.

## Limits

- A hook proves that a skill was loaded or a search was made, not that the skill was followed or the source was good.
- The full list of missing steps is sent once; the next refusals name them in one line.
- For an offline task, reading the source of an installed library (Python `Lib`, `site-packages`, `node_modules`) counts as research, and so does printing it with `python -c` and `inspect.getsource`. The hook does not check that the printed source is from a library.
- Only calls that succeeded count: a denied or failed search is not research.
- Apart from the two rows above (after compaction, new request), each need is checked once per session, not per task. Everything missing is listed in one refusal.
- The new-request check needs the `prompt_id` hook field and does not apply to subagents. Task notifications do not count as a new request.
- A project root is the nearest folder with `.git`, else `graphify-out/`, `.specify/` or `README.md`. Without any of them the project is never counted as large.
- `graphify update .` writes a `graphify-out/` folder in the project.
- Code includes backend config: Dockerfile, Makefile, YAML, TOML, Terraform, Prisma, Protobuf, GraphQL, notebooks. YAML and TOML do not count towards a large project.
- Shell edits are found by pattern (`>`, `tee`, `sed -i`, `cp`, `mv`, `git apply` with a patch file, `Set-Content`, `New-Item -Value`, `open(..., 'w')`). `TEMP`, `TMP`, `TMPDIR`, `HOME` and `USERPROFILE` are known. An edit by a formatter, a script file or a path in an unknown variable is not refused beforehand; in a Git project the Stop check finds it.
- Text that is only written does not count: a heredoc into a document, a `-Value`, a commit message. A script written by a heredoc counts when the same command runs it with an interpreter. A `>` inside quotes is ignored for `git`, `gh`, `grep`, `rg`, `findstr`, `Select-String`, `echo`, `printf` and `Write-Host`, unless the output goes to a shell or interpreter. After other commands, such as `awk`, it still counts as a write.
- The design rule covers any task that needs design; the hook sees only the tools and libraries listed above. Work by mouse in a desktop app (Figma, Word, PowerPoint), Claude Docs and inline widgets are not seen. The rest relies on the rule files.
- Styling is found by pattern (`className=`, `fg_color=`, `padx=`, `.grid(`, `add_slide(`, `Inches(`). Every `use_figma`, `create-design` and image generation call counts as design, a read-only `use_figma` script too.
- An image viewed by a subagent does not count for the main session, and design edits by a subagent are not checked at Stop.
- Run `install` again after an update that changes which tools or session events are watched.
- A shell script that names a code file and writes any file can count as a code edit, even from the temp folder, and is then held to the skill rules. With Git, the Stop check ignores such guesses.
- The first code check of a session counts the project's files. In this repo that takes about 0.2 seconds. The result is kept for the session; if `git` fails, the count is tried again at the next edit.
- Comments written by a Python script, `echo` or a PowerShell here-string are not refused, but the Stop check reports them.
- The snapshot takes about 0.45 seconds in this repo, once per request that may change files. It stores hashes, sizes and times, no source text.
- The Git and ICM checks at Stop share 50 seconds; the checks before a call share 15. A Git check that runs out of time is skipped; the audit shows it as BLIND when Git gave no state.
- A file that Git writes again with the same content, by a branch switch or a pull, is not a change.
- The Stop check cannot tell who made a change: edits by the user or another session count too. Say so when it asks.
- New and deleted files need a test run but no diff view. The time of a deletion is unknown, so an earlier test run can count for it. A command that runs tests and then edits code counts as tested.
- A diff cut by the tool counts once its saved file is read, in part or whole. A diff piped to `grep`, `cut` or a short `head`, and `--stat`, do not count.
- Test runs are found by command name (`pytest`, `npm test`, `go test`, `python test_x.py`), so a custom wrapper is not seen. A failed run cancels an earlier pass. Output hidden by a pipe or a file counts only when it shows a pass. A background run counts from its start, once it ends with exit code 0.
- Files in the temp folder are exempt from the skill and comment rules.
- Token budgets and "fewest skills" cannot be checked by a hook.
- This installer targets Claude Code. [Codex hooks](codex-hooks.md) use a separate installer and share this script's checks; research is recorded in another way there. [Antigravity hooks](agy-hooks.md) build on the Codex ones.

## Check

`python scripts/test_rule_hooks.py` also tests [hook_audit.py](../scripts/hook_audit.py).
