# Contract: Decisions of the three codes

"Python" also means each other language of the table in the constitution.

## GATE-LANGUAGE

| Request so far | Edit | Claude Code | Codex, Antigravity |
|---|---|---|---|
| Nothing | `a.py` exists | Refuse, name `LSP` and `pyright` | Refuse, name `pyright` |
| `LSP` on `a.py`, successful or with an empty result | `a.py`, `b.py` | Pass | There is no `LSP` tool |
| `LSP` on `a.py` | `a.ts` exists | Refuse | There is no `LSP` tool |
| `LSP` on a Python file that does not exist, then `pyright a.py` | `a.py` | Refuse | Pass |
| Only `pyright a.py` | `a.py` | Refuse | Pass |
| `LSP` on `a.py` failed, then `pyright a.py` | `a.py` | Pass | Pass |
| `pyright a.py` with exit code 1 | `a.py` | As above | Pass |
| `pyright --version`, `echo pyright` | `a.py` | Refuse | Refuse |
| A use in the request before | `a.py` | Refuse | Refuse |
| Nothing | A new `c.py`, a deletion, `a.ps1`, a temporary or upstream file | No refusal from this code | The same |
| Nothing, the tool is not installed | `a.py` | Pass, one message, `absent` | The same |
| The run shows "command not found" | `a.py` | Pass, one message, `absent` | The same |

If no plugin has a server for the language, Claude Code has the same results as Codex.

## GATE-PATTERN

| Changes in this request | Next edit | Decision |
|---|---|---|
| `foo` to `bar` in two places | `foo` to `bar` in a third place | Refuse, name `ast-grep` |
| The same | The same edit as before | Pass |
| The same, and a run of `ast-grep` | A third place | Pass, also if the run found nothing |
| The same, and only `ast-grep --version` | A third place | Refuse |
| `foo` to `bar`, `a` to `b` | `x` to `y` | Pass |
| `(` to `[` in two places | A third place | Pass, because there is no word |
| `foo` to `bar` in two places of `.ps1` | A third place | Pass, because `ast-grep` cannot read it |
| None | One patch of Codex with three places | Refuse |

## STOP-LANGUAGE

| Turn | Reminder |
|---|---|
| A shell command changed `a.py`, no use | Yes, one item |
| The same, with a use before or after the change | No |
| A new `c.py`, no use | Yes |
| Only `a.ps1` changed | No |
| `a.py` is deleted | No |
| The tool is not installed or did not start | No |

## Run of Antigravity that Claude started

The three codes do nothing.

## Text

A refusal tells what is missing, the command or the call to use, and that the same edit can then come again. In Claude Code, it names `LSP` first if a server is installed.
