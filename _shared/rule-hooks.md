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
| PreToolUse | Large project (50 code files, 5,000 lines of code, or a graph already built; git not needed): `graphify` | Also asks for one `graphify query`. Smaller projects are never asked. Without the `graphify` command nothing is refused: SessionStart says it is missing |
| PreToolUse | Spec Kit already in use (`.specify/` and a feature folder) | Also asks to read the active feature's `spec.md`, `plan.md` or `tasks.md`. Projects without it are never asked |
| PreToolUse | UI look: `ui-ux-pro-max` | An edit that changes how a UI looks (CSS, HTML, theme JSON, styling or layout lines in other code; Python only in files that import a GUI toolkit) is refused until a design skill is loaded and the project's `DESIGN.md` or `design-system/**/MASTER.md`, if any, is read. Logic edits in the same file are not asked |
| PreToolUse | Canva look: design guide | A Canva edit that moves, resizes, recolours or removes something is refused until impeccable's [craft floor](../design/impeccable/.agents/skills/impeccable/reference/craft-floor.md) or a design skill is read. Text and notes edits are not asked, and the code rules do not apply |
| PreToolUse | ICM first | Writing a new `CONTEXT.md` is refused until `icm-architect` is loaded |
| PreToolUse | Never edit upstream | Edits inside `skills/*/`, `design/*/`, `mcp-servers/*/`, `tools/*/` of this repo are refused |
| PreToolUse | No comments in code | Edit or Write that adds a comment or docstring is refused once. The same call sent again passes, for comments the user asked for or the runtime needs |
| SessionStart | Code steps | One line names the two skills and the research step, so fewer edits are refused and sent twice |
| SessionStart | Checkpoints | After compaction or resume, one line points to `PROGRESS.md` if it exists |
| SessionStart | Large project, Spec Kit | One line each, only when they apply |
| SessionStart | Design | One line in a project with a design document, or with a Canva link in `PROGRESS.md`, `README.md` or `CLAUDE.md` |
| Stop | Spec Kit tasks | If code changed after the last `tasks.md` update and tasks are open, reminds once |
| Stop | Look at the design | If the look changed and no image was viewed since, reminds once to render and view it, or to say it was not checked by eye |
| Stop | Verify after edits | In this repo, runs `check-icm.ps1` when `.md` or `.json` files changed, and reports changed upstream files. Each state is reported once per session |

## Use

```powershell
python scripts/rule_hooks.py install
python scripts/rule_hooks.py uninstall
python scripts/rule_hooks.py report
```

- `install` merges into `~/.claude/settings.json`, keeps other settings and hooks, and saves a `.bak` copy beside it. It applies to every project.
- `report` reads local session logs and counts sessions that loaded each skill and searched a source before the first code edit.
- Run `install` again after moving this repo or Python. If the script is missing, the hooks do nothing.

## Limits

- A hook proves that a skill was loaded or a search was made, not that the skill was followed or the source was good.
- The full list of missing steps is sent once; the next refusals name them in one line.
- For an offline task, reading the source of an installed library (Python `Lib`, `site-packages`, `node_modules`) counts as research.
- Only calls that succeeded count: a denied or failed search is not research.
- Each need is checked once per session, not per task. Everything missing is listed in one refusal.
- A project root is the nearest folder with `.git`, else `graphify-out/`, `.specify/` or `README.md`. Without any of them the project is never counted as large.
- `graphify update .` writes a `graphify-out/` folder in the project.
- Shell edits are found by pattern (`>`, `tee`, `sed -i`, `Set-Content`, `open(..., 'w')`). A script file that edits other files is not seen; for upstream folders the Stop check catches the result.
- The design rule covers any task that needs design; the hook can only see UI code and Canva edits. The rest relies on the rule files.
- Styling is found by pattern (`className=`, `fg_color=`, `padx=`, `.grid(`). Slides or images made by a script, and other design tools such as Figma, are not seen.
- An image viewed by a subagent does not count for the main session, and design edits by a subagent are not checked at Stop.
- Run `install` again after an update that changes which tools are watched.
- Comments are checked in Edit and Write only.
- Files in the temp folder are exempt from the skill and comment rules.
- Token budgets and "fewest skills" cannot be checked by a hook.
- Claude Code only. Codex and Antigravity still rely on their rule files.

## Check

`python scripts/test_rule_hooks.py`
