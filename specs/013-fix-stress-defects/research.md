# Research: Correct the defects of the stress cases

## Causes

The 35 cases have 18 causes. The number is the count of the cases for each cause.

| Cause | Cases | Decision |
|---|---|---|
| A separator in quotes looks like the start of a command | 4 | [R1](#r1-read-a-command-as-the-shell-does) |
| A command in `cmd /c` and a name with upper case letters are not found | 3 | [R1](#r1-read-a-command-as-the-shell-does) |
| A help option in quotes counts as a help run | 1 | [R1](#r1-read-a-command-as-the-shell-does) |
| Research counts too much, or not a full address | 4 | [R2](#r2-research) |
| A read with numbered lines is not a full read | 1 | [R2](#r2-research) |
| A test result is not read correctly | 4 | [R3](#r3-tests) |
| The `Edits` list of Antigravity is ignored | 2 | [R4](#r4-the-edits-list) |
| Names, notes and the line `Chưa nạp:` | 5 | [R5](#r5-names-and-notes) |
| Quotes and link targets in a document | 2 | [R6](#r6-text-of-a-document) |
| The document check starts too rarely | 2 | [R7](#r7-changes-of-a-turn) |
| A changed file has its old content | 1 | [R7](#r7-changes-of-a-turn) |
| Comments in PowerShell, HTML and after a colon | 4 | [R8](#r8-comments) |
| The two labels of the reply | 1 | [R9](#r9-labels-of-the-reply) |
| Known tokens | 1 | [R10](#r10-tokens) |

## Decisions

### R1. Read a command as the shell does

**Decision**: One function makes a command ready for all searches. It removes here-document text and PowerShell here-strings. It replaces a separator in quotes with a space. It opens `cmd /c "..."`, `bash -c "..."` and `powershell -Command "..."`, and reads the text in them as a command. The name of a tool can have upper case letters. The search for a help option ignores quoted text.

**Rationale**: One cause gives eight cases. In 5,825 real commands, no search and no tool was only in quotes. Thus the change is safe for real work.

**Alternatives considered**: A parser for shell text, for example `bashlex`. It needs an installation and does not read PowerShell.

**Edge cases**: An address stays readable, because only the separators change. `$(` in double quotes still starts a command. A backslash before a quote is not an escape in PowerShell. A quote without an end stops at the end of the text. A quote in a shell comment does not start a string.

### R2. Research

**Decision**:
- `inspect.getsource` counts only for a module that is not a file or a folder of the project.
- The first word after `rg`, `grep` and `Select-String` is the search term, not a path. This does not apply with `-e`, `-f` or `--files`.
- A web request is a failed search if the last status line of its output is 4xx or 5xx.
- A source in `Nguồn cũ:` must end at the same place as the earlier address. A `/`, `.`, `#` or `?` can come after it.
- The query of an address is a part of the source. Thus `watch?v=1` does not match `watch?v=2`. An address above the earlier one still counts, for example the repo of a file.
- `type` reads a file, as `cat` does.
- Line numbers in the forms `1<tab>` and `1: ` do not change a read.

**Rationale**: Each point is a small change of an existing pattern.

### R3. Tests

**Decision**:
- `[no test files]`, `[no tests to run]`, `running 0 tests` and `0 passed` are a failed run, if no other part of the output shows a passed test.
- If a command with two or more test runs fails and shows fewer passes than runs, the result is a failure.
- A path of a test file in quotes can have spaces. The file name itself must contain `test`.
- In `for t in test_a.py; do python $t; done`, the hook puts the first word of the list in place of `$t`.
- The time of a deletion is the time of the last change of its folder.

**Rationale**: The source code of [Go](https://github.com/golang/go/blob/master/src/cmd/go/internal/test/test.go) and [Rust](https://github.com/rust-lang/rust/blob/master/library/test/src/formatters/pretty.rs) shows these texts. pytest uses the exit code 4 for an incorrect path. Windows and Linux change the time of a folder when an entry goes away.

**Known limit**: A new file in the same folder after the test also changes that time. Then the hook can remind one time too many. This applies only to a turn that deleted code.

### R4. The Edits list

**Decision**: An Antigravity edit with `Edits` becomes one edit with a list of changes, as a Codex patch does. The value is a list or a JSON text of a list.

**Rationale**: 201 of 819 real calls of `edit_file` use this form. In the records, 129 of them have a JSON text and 72 have a list.

### R5. Names and notes

**Decision**:
- The hook looks for `PROGRESS.md` in the current folder, then at the root of the project.
- A command with a dot counts if the part after the dot is not the extension of a file. Thus `/speckit.plan` counts and `/index.html` does not.
- A longer short form is better than a shorter common word.
- One underscore on each side of a name is Markdown. Two underscores are not, because `__init__` is code.
- Markdown signs can be between `Chưa nạp:` and the name.

### R6. Text of a document

**Decision**: Text in single quotes is a quote if the quotes are not a part of a word. The target of a reference link is a link target. A footnote is not a reference link.

**Rationale**: [CommonMark](https://spec.commonmark.org/0.31.2/#link-reference-definitions) gives the form of a reference link.

### R7. Changes of a turn

**Decision**: The document check uses the same list of changes as the other checks. That list includes commits of this turn. An extension can have upper case letters. The snapshot keeps a digest of each changed file, for a maximum of 200 files of less than 400 KB.

### R8. Comments

**Decision**:
- A PowerShell here-string is a string.
- In HTML, Vue and Svelte, the text in `<script>` is JavaScript and the text in `<style>` is CSS. The search for HTML comments ignores these two parts.
- `//` immediately after `:` or `(` is a comment only if a space comes after it.

### R9. Labels of the reply

**Decision**: A label counts at the start of a line, also with Markdown before it. `Nguồn:` and `Edge case:` with a colon also count in a line. `source:` in a line does not count.

**Rationale**: In 37 of 1,406 last replies, a label was found only in a sentence.

### R10. Tokens

**Decision**: Add the formats of GitLab, Hugging Face, npm, PyPI, Stripe, Google OAuth and temporary AWS keys. A minimum length prevents a match with usual names, for example `npm_config_registry` and `hf_hub_download`.

**Rationale**: [gitleaks](https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml) (MIT license) has the formats. We use the formats, not its program.

### R11. Place of the cases

**Decision**: The 35 cases go to the hook doctor, each with a break. The 39 cases that passed before stay in `hook_stress.py`. The doctor runs that file as one of its programs.

**Rationale**: A break costs time only for a case that a defect made necessary. The other cases still run each time, and no list becomes old.

### R12. Work of three agents

**Decision**: Astra gets R1 to R3 with 17 cases. Neon gets R4 to R10 with 18 cases. Each agent works in its own copy of the hook code. Claude reads each difference, merges the two copies and repeats all checks.

**Rationale**: The live hooks use the files of this repo. A half-complete change would stop the work of each agent. The two groups change different functions.

## Results

### Correction of the two copies

Claude read each difference and changed these points before the merge:

- Astra: a pass after a failure in the same command counted as a pass. The merged version keeps the earlier behavior, which is a failure.
- Astra: `watch?v=1` matched `watch?v=2`, and the address of a repo did not match a file in it. Refer to [R2](#r2-research).
- Astra: a guard hid incorrect input from the log. The merged version does not have it.
- Astra: quotes in `"$(...)"` and an apostrophe in a comment hid a command or showed one that was not there.
- Neon: three cases stayed red because of an error in the case. The correction changed the steps of these cases, thus it is an exception to FR-003. Two cases did not start a new request before the same name came again. One case used the same comment text in both versions, thus the comment was not new. The corrected cases keep their expected results.

Three new cases cover the edge cases of this list: `gate_research_same_page`, `gate_research_shell_comment` and `stop_test_name_in_loop`.

### Comparison with real sessions

| Data | Different decisions | Reason |
|---|---|---|
| 2,686 commands of Claude Code | 43 | Read below |
| 1,151 last replies of Claude Code | 5 | Four have the word `source` or `sources` in a sentence. One has `Edge case (...)`, which now counts |
| 20 Codex sessions, 604 events | 3 | A file of an installed tool now counts as research, and two commands with only quoted text do not |
| 33 Antigravity sessions, 4,815 events | 51 | 44 refusals named `icm-architect`, although the agent read all of it. They do not name it now. In 2, the hook now sees the `Edits` list and asks for `asd-ste100`. In 5, a read of a library now counts |

The 43 commands:

- 26 are test results. Most of these commands contain a test name but do not start a test. Two real test runs now count. In three commands, a custom script got the names of the test files. These three do not count now. No other real test run lost its result.
- 17 are lookups. 11 commands read a library and now count. In the other 6, the search word or the path was only in the text of the command.

No difference is a new false alarm for a usual command (SC-003).

### Speed

The check before an edit takes 2.15 seconds with a real session file of 24 MB. The old version takes 2.05 seconds. The difference is 5 percent (SC-004).

### Full doctor run

The doctor shows 811 passed, 0 failed and 1 waiting in 421 seconds (SC-002, SC-005). The waiting item is the approval of the Codex hooks by the owner. The run includes the 39 cases of `hook_stress.py`, thus all 74 stress cases pass (SC-001).
