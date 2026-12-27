# Contract: Output of the two codes

These formats are the interface between the hook and each agent. The hook prints one JSON object, or `{}`, or nothing. The exit code is always 0.

## Refusal before an edit

| Agent | Output |
|---|---|
| Claude Code, Codex | `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "<text>"}}` |
| Antigravity | `{"decision": "deny", "reason": "<text>"}` |

The text names each missing step. For the skill, it also tells how to load it:

- Claude Code: call the `Skill` tool with `asd-ste100`.
- Codex and Antigravity: read the full `SKILL.md` with one command. The text gives the path.

## Notice when the skill is not installed

The edit passes. This output comes one time for each session.

| Agent | Output |
|---|---|
| Claude Code, Codex | `{"systemMessage": "<text>"}` |
| Antigravity | `{"decision": "allow", "reason": "<text>"}` |

## Reminder at the end of the turn

The format is the same as for the current reminder. The items of `STOP-STE` are lines in the same list. An item names a maximum of five documents or lines, in the form `file:line rule`. It does not contain text of the document.
