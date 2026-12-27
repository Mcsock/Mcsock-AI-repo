# Contract: Output of the hooks

The JSON formats of an edit and of the end of a turn do not change. [Spec 003](../../003-enforce-ste-documents/contracts/hook-output.md) describes them.

## Start of a request

| Agent | Event | Output |
|---|---|---|
| Claude Code, Codex | `UserPromptSubmit` | `{"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": TEXT}}` |
| Antigravity | `PreInvocation` with number 0 | `{"injectSteps": [{"systemMessage": {"systemMessage": TEXT}}]}` |

TEXT has one line for each name. If there is no name, there is no output.

| Item | The line gives |
|---|---|
| Skill of this agent | The name and the `Skill` tool, or the path of `SKILL.md` for Codex and Antigravity |
| Skill that the owner typed as a command in Claude Code | The name, and that the command loads it |
| Plugin | The name, and that one of its commands, skills or agents must start |
| CLI or MCP server | The name, and that the command must run or that a tool of the server must be called |
| Item of an ICM table that is not an installed skill | The name and the full path of the entry file, or the installed skill to which the file belongs |
| No item for this agent | The name, that it is not installed, and the line `Chưa nạp: <name>, <reason>` |

## Start of a session

The text has a maximum of 2,000 characters. It has the summary of the code rules and the note lines. One rule tells to load the two code skills before the first code edit.

A subagent of Claude Code or Codex that can write code gets the summary and the content of the two skills.

## Refusal of an edit

One refusal has one paragraph for each missing step, in this sequence: research, named items, code skills, `icm-architect`, `asd-ste100`. If a missing skill is also a named item, the refusal names it one time.

## Output of the document check

`check-icm.ps1` writes one line `<folder>/<repo>: no row in <folder>/CONTEXT.md` for each vendored repo without a row. The exit code is 1.

## Reminder at the end of a turn

| Item | Text gives |
|---|---|
| `code-skills` | The code files that changed without a valid load, and the skills |
| `named` | The names that are not loaded and have no line in the last reply |
