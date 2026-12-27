# Research: Load asd-ste100 before a document edit

Sources: the code of the current hooks, the session files on this computer, and the hook documentation of [Claude Code](https://code.claude.com/docs/en/hooks), [Codex](https://learn.chatgpt.com/docs/hooks) and [Antigravity](https://antigravity.google/docs/hooks). Date of reading: 2026-12-27.

## R1. How the hook knows that a skill was loaded

- **Decision**: In Claude Code, the hook reads the transcript. A `Skill` call without an error, or the `/` command of the owner, is a load. In Codex and Antigravity, the hook compares the output of a read command with the installed `SKILL.md`. If the output contains the full text, the hook records a load.
- **Rationale**: `finished_calls` in `rule_hooks.py` already gives the `Skill` calls and the typed commands. In Codex, the agent uses `Get-Content` and similar commands. In the session files, a long output has the words "truncated output". A check of the command alone does not show that. Antigravity gives the plain text after a line "Showing lines 1-226 of 226".
- **Details**: The comparison uses only the letters and digits of ASCII. Windows PowerShell can change other characters when it reads a UTF-8 file.
- **Alternatives considered**: A pattern for each read command. It cannot see a truncated output. Two partial reads that together give the full file: rejected, because no session needed this.

## R2. What a "removal only" edit is

- **Decision**: Divide the old text and the new text into words and punctuation marks. If the new sequence is part of the old sequence in the same order, the edit adds no text. Before the comparison, each checkbox gets the same form.
- **Rationale**: This is the definition of a removal. It also covers a checkbox and white space. The function is short and has linear time.
- **Alternatives considered**: `difflib`. It is slow for a long file and gives more than the hook needs.

## R3. How the hook knows the changed lines

- **Decision**: At the start of the turn, the snapshot stores a checksum of each word for each document with uncommitted changes. For the other documents, the hook reads the old text from Git at the end. A line counts if its words were not in a line of the changed documents at the start.
- **Rationale**: The current snapshot does the same for comments. It stores no source text. The comparison across documents makes a move silent.
- **Alternatives considered**: `git diff`. It cannot separate the changes that the owner made before the request.

## R4. How the hook runs the linter

- **Decision**: Run the installed `ste-lint.py` in a separate process with `--json` and `--disable synonym-rotation`. Keep the findings with the level `advisory-free` that are in a changed line.
- **Rationale**: The time limit of the process protects the hook. The run takes 0.2 seconds for two documents.
- **Alternatives considered**: Import the linter as a module. Its regular expressions then have no time limit.

## R5. How the hook finds Vietnamese text

- **Decision**: Hide code, double quotation marks, block quotes, link targets and the fixed labels. Then look for a word that starts with a lower case letter and has a letter that only Vietnamese uses.
- **Rationale**: The letters `à`, `é` or `ô` are also in French. The Unicode range from U+1EA0 to U+1EF9 and the letters `ă`, `đ`, `ơ`, `ư` are typical of Vietnamese. The lower case rule keeps the names of people out.
- **Alternatives considered**: A language library. The hooks use only the standard library.

## R6. How the hook tells the user that the skill is not installed

- **Decision**: Claude Code and Codex get `systemMessage`. Antigravity gets `decision: allow` with a `reason`. A mark keeps the notice to one time for each session.
- **Rationale**: The Codex documentation says that `PreToolUse` supports `systemMessage`. Claude Code lists it as a field that every event accepts. The Antigravity documentation has no such field, but it says that `reason` is shown to the agent or the user, and that `allow` is the default.
- **Alternatives considered**: A line at session start. It also appears in sessions that change no document.

## R7. How to keep one finding out of two items

- **Decision**: `STOP-STE` runs first. The check for `STOP-ICM` then removes the linter lines that `STOP-STE` already reported. If no other line is left, that item does not appear.
- **Rationale**: `check-icm.ps1` prints the path, the line and the rule of each finding. It stops at the linter, thus there is no other result to lose in that run.
- **Alternatives considered**: An option in `check-icm.ps1` that skips the linter. It changes a script that the owner also runs by hand.

## R8. Which files of this repo do not count

- **Decision**: One pattern in `rule_hooks.py` for the three folders that are not on a shelf. A test compares it with `check-icm.ps1`.
- **Rationale**: The Codex hook runs a copy, but the test finds a difference before an installation.
- **Alternatives considered**: Read the pattern from the script at run time. The hook then depends on the form of a PowerShell line.
