---
title: Antigravity hooks
type: guide
description: Installation, behavior and limits of the hooks for Antigravity CLI (agy) on Windows.
---

# Antigravity CLI hooks

## Inputs
- Reference: [agy handler](../scripts/agy_hooks.py), [code shared with Codex](../scripts/codex_hooks.py), [tests](../scripts/test_agy_hooks.py).
- Reference: [Hook documentation from Google](https://antigravity.google/docs/hooks).

Antigravity uses the same [lean rule set](rule-hooks.md) as Claude Code. This page shows only the differences.

## Install and uninstall

```powershell
python -I scripts/agy_hooks.py install
python -I scripts/agy_hooks.py uninstall
```

The installer adds the group `mcsock-rules` to `~/.gemini/config/hooks.json`. It makes a backup of the old file and keeps the other groups. agy does not need an approval. The command points to this repo, thus a change to the hook code is live immediately. Install again if you move the repo, change Python or change the list of tools that the hook uses.

## Runs from `/gemini:...`

The prompt of the plugin starts with `<run_permissions>`. The hook uses this text to identify a run that Claude started. Such a run has no network.

| Rule | Usual agy run | Run from Claude, edits permitted | Run from Claude, read-only |
|---|---|---|---|
| Load the two code skills before code, no upstream edits | Yes | Yes | Yes |
| Named items | Yes | No, Claude writes the prompt | No |
| Research before code, `Nguồn:` and `Edge case:` | Yes | No, Claude does this | No |
| Language tool before code and at the end, `ast-grep` for the same change | Yes | No, the run has no permission for these tools | No |
| Tests and comments at the end | Yes | Yes | No |
| Skill before structure files and documents | Yes | Yes | Yes |
| Structure files and documents at the end | Yes | Yes | No |
| ICM check of this repo | Yes | No, Claude does this | No |

## Differences from Claude Code

- There is no event for a new request. The hook uses `PreInvocation` with `invocationNum` 0 and compares `lastUserInput`. The reason: this event also occurs when agy starts again after a subagent.
- `SessionStart` also runs for a subagent. The hook cannot identify a subagent there. Thus no session gets the content of the two code skills. A subagent must load them before it edits code, as the main session does.
- The hook does not check a subagent at its end. The main session does that check. Research by the subagent counts.
- The main session sends `Stop` also while a subagent or a background command runs (`fullyIdle` is false). The hook ignores that event and checks at the next one.
- The hook reminds only after a usual end of the turn (`NO_TOOL_CALL`). It does not remind after an error, a cancellation or a limit.
- The hook reads the last reply from the transcript. If the reply is not there yet, the hook does not ask for `Nguồn:` and `Edge case:`.
- The hook itself refuses an edit of an upstream file, because agy has no equivalent permission rules.
- agy has no `LSP` tool. Thus a run of `pyright`, `tsc`, `clangd`, `cargo check` or `cargo clippy` always counts as the use of the language tool.
- agy has no `Skill` tool. A load of a skill is a `read_file` call or a command that shows all the text of its `SKILL.md`. The refusal gives the path. The same rule applies to the entry file of an ICM table.
- If a necessary skill is not installed, the hook answers `allow` with a reason, because agy has no system message for this event.
- `error` stays empty when a shell command fails. Thus the hook reads the exit code in `Command exited with code N.`.

## Limits

- agy has no compaction event. Thus the hook does not ask for a new load of the two code skills after compaction.
- Not tested in a real session: `read_url_content` (agy CLI 1.6.4 reports that this tool does not exist) and the Antigravity app.
- The general limits are in [rule-hooks.md](rule-hooks.md#limits).

## Check

Live check on 2026-12-27 with agy 1.6.4. There were three real turns with the lean set, and two more turns only to record the events:

- New request: agy did a search and then edited the code. The edit passed immediately.
- Continued work: the hook refused the first edit, because there was no research. agy wrote `Nguồn cũ:` with a source from the session, and the next edit passed.
- No test at the end of the turn: the hook reminded exactly one time. The turn then ended, and the reply had `Nguồn:` and `Edge case:`.
- With a subagent, the events had the sequence that this page describes.

Not seen in a real session: the refusal for a code tool or a named item. Also a passed test that the hook records, because the `-p` mode does not permit shell commands. Runs from Claude were tested only with simulated events.

```powershell
python -X utf8 scripts/hook_doctor.py
```
