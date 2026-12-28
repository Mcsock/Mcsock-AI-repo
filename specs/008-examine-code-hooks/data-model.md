# Data model: research and test runs

Nothing new goes into the log or the state folder. This document describes the decisions that the hooks make from existing data.

## Lookup

| Field | Source | Rule |
|---|---|---|
| Word | The path of `Read` or `Grep`, or each word after a reader command such as `cat` | It must have a slash |
| Known value | A variable that the command sets, or a folder variable such as `TEMP` | It replaces the variable in the word |
| Shown path | A path in the output | Only for a word that still starts with a variable. Its end must agree with the text after the variable |
| Result | Library folder or vendored repo | True opens GATE-RESEARCH for this request |

A path is in a vendored repo if it is below `skills/<name>/`, `design/<name>/`, `mcp-servers/<name>/` or `tools/<name>/`. A folder with that name also counts. A file directly in a shelf does not count.

## Test run

| Field | Rule |
|---|---|
| Suites | The number of test commands that start. `check-icm.ps1` is one |
| Passes | The number of lines that show a pass. The last line of `check-icm.ps1` is one, only in a parallel run |
| Failure | A line that shows a failure. "N errors of" is not a failure |
| Result | Failed if there is a failure. Passed if passes are equal to or more than suites. If not, unknown |
