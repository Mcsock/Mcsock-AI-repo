# Research: Load icm-architect before a new structure file

Sources: the hook code of [spec 003](../003-enforce-ste-documents/research.md), the Git documentation of [cat-file](https://git-scm.com/docs/git-cat-file) and [revisions](https://git-scm.com/docs/gitrevisions), and tests in temporary repos. Date of reading: 2026-12-27.

The research R1 (load) and R6 (notice) of spec 003 also applies to this feature. This page does not repeat it.

## R1. How the hook knows that the current commit does not have a file or a folder

- **Decision**: Send all paths to one `git cat-file --batch-check` process. The form is `<commit>:<path>`. A folder has `/` at its end. A line that ends with `missing` means that the commit does not have the path.
- **Rationale**: One process answers for the file and its folder. It takes 0.07 seconds. The documentation says that the process gives one line for each object, in the same sequence, and that the whole line is the object name. Thus a name with a space is correct.
- **Details**: The test showed these results. A repo with no commit gives `missing` and exit code 0. A path with `/` at its end does not match a file. A name with Vietnamese letters is correct. Upper case and lower case are different.
- **Alternatives considered**: `git ls-tree`. It fails in a repo with no commit. A check of the disk: rejected, because `mkdir` can make the folder before.

## R2. How the hook finds a structure file at the end of the turn

- **Decision**: Use `changed_code` with a filter for `.md` files that exist. Then compare the names with the commit at the start of the turn (R1).
- **Rationale**: `changed_code` already sees uncommitted files, commits of the turn and changes that the owner made before the request.
- **Alternatives considered**: The flag "new" that `changed_code` returns. It is true for a deleted file, and it does not know if the folder is new.

## R3. A move that the agent commits in the same turn

- **Decision**: In `changed_code`, count an `.md` file that a commit of the turn added, also if its time stamp is old. The file must not have been in the snapshot.
- **Rationale**: A move keeps the time stamp of a file. A test showed that `changed_code` loses `guides/a.md` after `git mv docs guides` and a commit. Without a commit, it finds the file.
- **Effect on the current codes**: `STOP-STE` also sees these files. It compares the text across documents, thus a move adds no text. Code files keep the current behavior, because a change there would change `STOP-TEST`.
- **Alternatives considered**: `git log --find-renames`. The hook would then need a second list of names.

## R4. One mechanism for two skills

- **Decision**: One tuple in `rule_hooks.py` names the two skills. One function tells which skills an edit needs. The load check, the refusal, the notice and the reminder take the name of the skill.
- **Rationale**: FR-011. The functions of spec 003 already do the work for one name.
- **Effect on the log**: `absent` was one name. It becomes a list, as `missing` is. No script reads this field.
- **Alternatives considered**: A class for each skill. Two entries do not need it.

## R5. The sequence of the missing steps

- **Decision**: Research, `icm-architect`, `asd-ste100`.
- **Rationale**: The agent selects the location of a file before it writes the text. The log field `rule` has the first missing step, thus a refusal with the two skills counts for `icm-architect`. The field `missing` has all steps.

## R6. A file that a patch deletes

- **Decision**: `edits()` in `codex_hooks.py` marks a file that the patch deletes or moves away. The gate ignores a marked file for the two skills.
- **Rationale**: The path of a deleted file that has no commit fits the definition of a structure file. A refusal is not useful there. The upstream guard still needs the path. The edit tools of Claude Code and Antigravity cannot delete a file.
- **Alternatives considered**: Use the empty new text as the mark. A move without a text change also has an empty text.

## R7. Known problems of the tools

- A search in the issues of Git for Windows for `cat-file batch-check` found two results. They are about a damaged clone and a very large clone. They do not affect this use.
- A path with a line break gives an incorrect sequence of lines. Windows does not permit such a name. The hook does not handle it.
