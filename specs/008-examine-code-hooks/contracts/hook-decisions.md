# Contract: decisions of the corrected hooks

## Research

`<repo>` is the folder of this repo, and `<lib>` is a library folder.

| Call | Output | Research |
|---|---|---|
| `Read <repo>/tools/CONTEXT.md` | any | No |
| `cat tools/CONTEXT.md` in `<repo>` | any | No |
| `Read <repo>/tools/graphify/README.md` | any | Yes |
| `Grep` in the folder `<repo>/tools/graphify` | any | Yes |
| `S=/tmp/w; cat > $S/a.py` | a path in `<lib>` | No |
| `S=<lib>; cat $S/json/decoder.py` | any | Yes |
| `cat $S/a.py`, value not known | `<lib>/json/decoder.py` | No |
| `cat $S/json/decoder.py`, value not known | `<lib>/json/decoder.py` | Yes |
| `cat "$f"`, value not known | a path in `<lib>` | Yes |
| `sed -n "$L,$((L+2))p" a.py` | a path in `<lib>` | No |

## Refusal for research

The text keeps its current sentences. It gets these two sentences at the end: "The hook cannot see that line yet if it is in the same message as the edit. Then send the same edit again."

## Test run

| Command | Output | Result |
|---|---|---|
| One suite and `check-icm.ps1` in parallel | One pass and the last line of `check-icm.ps1` | Passed |
| The same | One pass, and only the first lines of `check-icm.ps1` | Unknown |
| The same | Only the last line of `check-icm.ps1` | Unknown |
| `check-icm.ps1` with a pipe | Its last line | Unknown, as before |
| One suite and `cat` of a document | A pass and "188 errors of the type checker" | Passed |
| One suite | "2 errors in 1.2s" | Failed |

## Document text

An edit that adds only punctuation adds text. An edit that only marks a checkbox does not.
