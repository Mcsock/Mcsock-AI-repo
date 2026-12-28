# Data Model: Require the code tools

## Language

| Field | Value |
|---|---|
| Name | The name of the type checker: `pyright`, `tsc` or `clangd`. The log and the refusal use it |
| Types | The file types of the table "Language tool" in the constitution |
| Server | Yes, if an installed plugin of Claude Code has one of these types. No for Codex and Antigravity |

A file has a language if the hook knows it as code and it is not temporary.

## Tool state

The state of one tool in one request:

| State | Condition | Result for the edit |
|---|---|---|
| Used | A successful call of `LSP`, or an accepted run of the type checker | It passes. A mark keeps the state for the request |
| Absent | The tool is not installed or cannot start | It passes. The log has the name in `absent`. The user gets one message for each session |
| Unknown | The hook cannot read the session (Codex, Antigravity) | It passes. The log has `blind` |
| Missing | None of the above | The hook refuses the edit |

A run of the type checker is accepted if there is no server, or after a failed call of `LSP`. `ast-grep` has the same states, without a server.

## Record of a change

One line for each edit that passed, in a file for the session and the request:

| Field | Value |
|---|---|
| Change | A hash of the removed words and the added words |
| Place | A hash of the file and the replaced text |

- An edit without an old text has no record. A change without a word has no record.
- The step is missing if two other places have the same change and `ast-grep` is not used.

## Item at the end of the turn

The key is `language`. It names a maximum of five files and the way to use the tool. Only files that exist count.
