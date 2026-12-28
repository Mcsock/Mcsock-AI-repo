# Research: Require the code tools

All measurements are from this computer on 2026-12-28, commit `11aedf7de`.

## R1. How agents change code

We read the hook log and all session files. [The spec](spec.md#background) has the table.

- 16 of 24 rows have no file edit tool. Thus a check only before an edit is not sufficient.
- All session files together have 12 successful edits of these languages with a file edit tool. No edit used `replace_all`.
- **Decision**: GATE-LANGUAGE before an edit and STOP-LANGUAGE at the end of the turn.
- **Alternatives considered**: Refuse a shell command that writes code. The constitution forbids it: "Do not predict which files a shell command will write".

## R2. What a call of `LSP` returns

We called the tool four times in a real session of Claude Code.

| Call | Result | Marked as an error |
|---|---|---|
| A Python file of the project | "No references found" or a list | No |
| A `.ps1` file | "No LSP server available for file type: .ps1" | No |
| A file that does not exist | "File does not exist" | Yes |
| A file in the scratch folder | "Language servers don't open files in Claude's own folders" | No |

- **Decision**: A call counts if it has no error and does not start with "No LSP server available". The file must exist and must not be temporary.
- **Decision**: A call on an existing file with an error, or without a server, is a failed call. It opens the way to the type checker. A path that does not exist is an error of the agent, thus it is not a failed call.
- **Source**: The [tools reference](https://code.claude.com/docs/en/tools-reference) says that each call returns an error result if the server cannot start. The [plugins reference](https://code.claude.com/docs/en/plugins-reference) says that a request fails after 60 seconds by default.
- **Not documented**: If each type of subagent has the tool. The hook counts the calls of the main session and of its subagents together, thus one call is sufficient.

## R3. Exit codes of the tools

| Command | Exit code |
|---|---|
| `pyright` on a file with an error | 1 |
| `tsc --noEmit` on a file with an error | 2 |
| `clangd --check` on a file with an error | 3 |
| `ast-grep run` without a match ([documentation](https://ast-grep.github.io/reference/cli/run.html)) | 1 |

- **Decision**: The exit code is not important. A run counts if the tool started. The text "command not found", "is not recognized" or "No module named" next to the name of the tool shows that it did not start.
- **Decision**: A call that the user or a permission rule denied is not a run.
- **Alternatives considered**: Count only exit code 0. Then code with an old type error stays locked.

## R4. Which tool is on this computer

- **Decision**: In Claude Code, the installed plugins show which file types have a server. The hook already reads them for GATE-NAMED. `PATH` shows if a type checker or `ast-grep` is installed.
- If a server is installed but its program is missing, the call fails. If the type checker is also missing, the edit passes.
- **Alternatives considered**: Start the tool to test it. This takes one second or more for each edit.

## R5. The same change

- **Decision**: Divide the old and the new text into words and punctuation. Remove the equal parts at the start and at the end. The parts that remain are the change. Two edits have the same change if these parts are equal.
- **Decision**: The state folder keeps two hashes for each edit that passed: the change and the place. The three agents use the same record. Thus the check does not read the session again.
- One patch of Codex can have many places. Each group of changed lines is one change.
- **Known limit**: An edit that passed the hook but failed in the tool also has a record. If the agent sends it again with a different old text, it counts as a second place.
- **Known limit**: One edit that contains the same change two times is one place.
- **Alternatives considered**: Compare the full old and new text. The agent adds different context to each edit, because the old text must be unique. Then two places are never equal.
- **Alternatives considered**: Read the earlier edits from the session file. Codex and Antigravity do not have them in a form that the hook reads.

## R6. Languages of `ast-grep`

We ran `ast-grep run` on one file of each type that the hooks know as code. It does not read these types: `.proto`, `.prisma`, `.toml`, `.ps1`, `.psm1`, `.r`, `.graphql`, `.gql`, `.bat`, `.cmd`, `.ipynb`, `.vue`, `.svelte`, `.sql`, Dockerfile and Makefile. Version 0.51.4.

- **Decision**: A list of these types in the shared checks. A new type of code is then in the rule by default, and the test of the list shows it.

## R7. A run of Antigravity that Claude started

Such a run has a sandbox without network. The text of `anti-claudex/gemini-plugin-cc` tells the agent that a request for a permission ends the run and loses the answer. The language tools are outside the workspace.

- **Decision**: The three codes do not apply there. The owner approved this in the constitution.

## R8. Rust and other languages

`todo.md` has a plan to add Rust after this feature.

- **Decision**: One table in the shared checks has the languages, their file types and their type checker. The plugin of Claude Code gives its file types itself. A new language is one new line and its tests.

## R9. Real sessions

We used the final code on the session files of this computer on 2026-12-28.

| Check | Result |
|---|---|
| Commands in Claude Code that name a code tool | The first version counted 27 runs. Six were incorrect: five had the name in a quoted search pattern or in a loop, and one installed a package. The final version counts 21, and all are real runs |
| Commands that do not count | We examined by hand each one that has text after the name. No real run was missing |
| Edits with the `Edit` tool in the three languages | 12 edits. 5 pass and 7 are refused. In these 7, the request had no use of the tool before the edit |
| Ends of a turn with changed code of a language | 24 pairs of turn and language. 10 pass and 14 get a reminder. In these 14, the turn had no use of the tool |
| The same change in a third place | None. Thus no real session shows a refusal of GATE-PATTERN |

We did not play the edits of Codex and Antigravity again. For their commands, we examined only the ones that name a code tool: one in Codex and none in Antigravity. Tests with simulated events cover the rest.

The largest session file has 18.8 MB. The time of the check before an edit:

| Edit | Before this feature | Now |
|---|---|---|
| First edit, refused | 1.4 s | 2.4 s |
| Same edit again, refused | 0.1 s | 1.1 s |
| After the use of the tool | 0.1 s | 0.4 s |
| Subsequent edits | 0.1 s | 0.1 s |

- **Known limit**: The limit of the constitution is 3 seconds. A session file of more than approximately 23 MB can go above it at the first edit. This is an estimate, not a measurement.

A real session of Claude Code did the [quickstart](quickstart.md). The hook refused the first edit in 0.7 seconds. Its message named the research, the two skills and `LSP`. After one call of `LSP` and the other steps, the same edit passed.
