---
title: Codex hooks
type: guide
description: Installation, approval, behavior and limits of the Codex hooks on Windows.
---

# Codex hooks

## Inputs
- Reference: [Codex handler](../scripts/codex_hooks.py), [core shared with Claude](../scripts/claude_hooks.py), [Codex tests](../scripts/test_codex_hooks.py).
- Reference: [Hook documentation from OpenAI](https://learn.chatgpt.com/docs/hooks).

Codex uses the same [lean rule set](rule-hooks.md) as Claude Code. This page shows only the differences.

## Install, approve and uninstall

```powershell
python -I -B -X utf8 scripts/codex_hooks.py install
```

1. Open Codex and type `/hooks`. The owner approves the six entries that point to `mcsock-hooks/<version>/codex_hooks.py`. In the Codex Desktop app, use `codex://settings` > Hooks > User config. **If a hook is not approved, Codex does not run it and shows no error.**
2. Start a new session.
3. If you change the hook code, Python or the location of the repo, install and approve again. The [hook doctor](rule-hooks.md#hook-doctor) checks the installation and the approval.

The installer adds six entries to `$CODEX_HOME/hooks.json` (default `~/.codex/hooks.json`). It makes a backup of the old file and keeps the other hooks. Codex runs copies of three Python files in a folder with a hash name. The file `repo.txt` in that folder contains the location of the repo. Do not edit the copies. Do not edit the trust hash.

To uninstall, run `python -I -B -X utf8 scripts/codex_hooks.py uninstall`.

## Differences from Claude Code

| Event | Difference |
|---|---|
| SessionStart, SubagentStart, UserPromptSubmit | None |
| PreToolUse | The hook applies only to `apply_patch`. It checks each file in the patch. It also refuses an edit of an upstream file, because Codex has no equivalent permission rules. One refusal can name the research, the named items and the skills. A file that the patch deletes or moves away needs no skill |
| PostToolUse | The hook only records evidence in `mcsock-hooks/state`: searches, loads of skills and entry files, compactions and test results. It also records the use of named items and code tools. The filter includes all MCP tools. It does not keep file content or chat content. It hides secrets with a known format |
| Stop | The reminder uses `decision: block`, because Codex does not accept `additionalContext` for this event |

Codex has no `LSP` tool. Thus a run of `pyright`, `tsc`, `clangd`, `cargo check` or `cargo clippy` always counts as the use of the language tool. One patch can change many places. Each group of changed lines is one place for the rule of `ast-grep`. The hook refuses a patch with the same change in three places before a run of `ast-grep`.

The built-in web search does not go through the tool hooks. Thus the hook reads the transcript of the session. It looks for a `web.search` record with a result and for the line `Nguồn cũ:`. A 19 MB file takes 0.3 seconds.

Codex has no `Skill` tool. A load of a skill is a command that shows all the text of its `SKILL.md`. The refusal gives the path. One command can show more than one file. The same rule applies to the entry file of an ICM table. If Codex shortens the output, it is not a load. Then read the file again with a larger output limit.

## Limits

- OpenAI does not promise to keep the transcript format. If the hook cannot read the format, it lets the edit pass and writes `blind` to the log.
- Codex sends the output without an exit code. The hook finds a failed test from the text of the output. It can miss a test tool that reports errors in an unusual way.
- If the owner types `$` and the name of a skill, the hook does not see a load. We found no record of this in the session files. Codex must also read the file.
- Codex can shorten the output of a long entry file, for example `design/rembg/README.md`. Then the read does not count. If a larger limit does not help, write the `Chưa nạp:` line.
- The hook does not see a test that runs in the background. Thus it can remind one time.
- The general limits are in [rule-hooks.md](rule-hooks.md#limits).

## Check

```powershell
python -X utf8 scripts/hook_doctor.py
```

Live check on 2026-12-27 with Codex 0.180.0. The owner approved the six hooks. There were five real `codex exec` turns in two sessions:

- New request: Codex first read the source code of the standard library. The edit passed immediately, and the hook recorded a passed test.
- Edit without research, on purpose: the hook refused it. Codex used the built-in web search, and the next edit passed.
- Continued work in the old session: the edit passed because of the line `Nguồn cũ:`.
- Tests not permitted: the hook reminded exactly one time. Codex gave the reason and ended the turn.
- `hook_audit.py` showed no suspects for the first four turns.

Not seen in a real session: the refusal for a code skill, a code tool or a named item. Also a subagent, compaction and the Codex Desktop app.
