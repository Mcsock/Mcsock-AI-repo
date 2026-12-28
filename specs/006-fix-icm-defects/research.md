# Research: Fix the ICM defects and the other open defects

The date of all measurements is 2026-12-28. The commit is `62287a0d5`.

## R1. Where the structure rules go

- **Decision**: Make one new script, `scripts/icm_structure.py`. `check-icm.ps1` calls it after the link check and the linter. It replaces the fixed list of ten contracts. It prints one line for each error and exits with 1.
- **Rationale**: The owner, the hook and Agent Doctor already call `check-icm.ps1`. Python is easier for anchors than PowerShell 5.1.
- **Details**: The script reads the folder that `-Root` names and runs no code of that folder. The hook uses `-Root` for a worktree, and `rule-hooks.md` gives this rule.
- **Alternatives considered**: To add the rules to `_tools/links.py` is not possible, because it is an exact copy of an upstream file.

## R2. How an anchor is made

- **Decision**: Use the method of GitHub. Remove the markup of the heading and change it to lower case. Remove each character that is not a letter, a digit, a space, `-` or `_`. Then change each space to `-`. A second equal anchor gets `-1`.
- **Rationale**: The owner reads the documents on GitHub. All anchors that the repo uses now follow this method.
- **Details**: An HTML `id` or `name` is also an anchor. The check ignores links in code and links to a file that is not Markdown. The link checker already finds a missing file.

## R3. What a route is

- **Decision**: The size of a route is `AGENTS.md`, plus the contract of the shelf, plus the entry in the table. The limit is 8,000 tokens. The exceptions are a list under `## Broken on purpose` in the contract of the shelf.
- **Rationale**: ICM tells to write the reason for a broken rule in the nearest contract. The hooks already read these tables.
- **Result now**: Three routes are too long: `graphify` (13,900), `rea` (10,000) and `rembg` (8,500). The audit also named `auto-ontology`. Its route has 7,900 tokens, because a skill does not count. A line end counts as one byte.

## R4. A call of `LSP`

- **Decision**: Read the language servers of a plugin from three places: `.lsp.json`, `lspServers` in `.claude-plugin/plugin.json`, and the record of the installation. Compare the end of the file name with the keys of `extensionToLanguage`.
- **Rationale**: The [documentation of plugins](https://code.claude.com/docs/en/plugins-reference) names the first two places. If a plugin has no `plugin.json`, the entry of the marketplace is the manifest. Claude Code copies that entry to `installed_plugins.json`.
- **Details**: `lspServers` can be a map, a path or a list of the two. For a file type without a server, the tool answers `No LSP server available for file type: .md`, and this is not an error in the transcript. Thus the hook must read the text of the answer. We saw this answer in this session.
- **Not stated**: The documentation does not tell if the comparison is sensitive to upper case. The hook accepts the two forms.

## R5. The time of the research check

| Input after `cat "$f"` | Time now |
|---|---|
| One word of 20,000 characters | 3 seconds |
| One word of 80,000 characters | 49 seconds |
| 2,000 different paths | 4 seconds |
| One path with 400 folders | 10 seconds |

- **Decision**: Start a match only at the start of a word. For the text that a command showed, use each different path one time. Ignore a path longer than 1,000 characters. Make the path absolute from its text, without a read of the disk. Look for a checkout only at the folder that contains a folder with the name of a shelf.
- **Rationale**: The old pattern tried each character of a word as a start. The old check also read the disk for each path, at about 1 ms for each one.
- **Limit**: The check does not follow a symbolic link in the text that a command showed. It follows one in a path that is in the command.
- **Time after the change**: less than 0.1 seconds for a word of 1,000,000 characters. Approximately 1 second for 10,000 paths, also in a folder with the name of a shelf.
- **Comparison**: In 125 files of this repo with 3,353 paths, the old and the new pattern found the same paths. In two files, the new pattern keeps a path with `~` in one part.
- **Alternatives considered**: A limit on the number of paths would make the check miss a source.

## R6. A moved config folder

- **Decision**: One function gives a path in the config folder of an agent. It uses `CLAUDE_CONFIG_DIR` or `CODEX_HOME` if the variable has a value.
- **Rationale**: The [documentation](https://code.claude.com/docs/en/claude-directory) tells that `CLAUDE_CONFIG_DIR` moves settings, session history, plugins and `.claude.json`.
- **Test on this computer**: Claude Code 2.1.358 made `.claude.json` in the folder of the variable. A SessionStart hook in the settings of that folder started, and it had the variable.
- **Details**: The transcript path comes from the event. Thus it needs no change. The hook log stays in the home folder. `hook_audit.py` is not in the scope and reads only the usual folders.

## R7. The 188 errors of the type checker

| Group | Number | Result |
|---|---|---|
| `tests_in` in `hook_doctor.py` reads a test that is not a suite | 1 | Real defect. A file that cannot be imported stops the doctor |
| `expected` in `probe_tools.py` reads a version that is not found | 1 | Real defect. `AttributeError` is not in the list of caught errors |
| Methods in `hook_doctor.py` that a subclass of `Agent` supplies | 17 | Noise |
| A match, a pipe or a table in other code that an earlier line makes sure of | 27 | Noise |
| Code of the test files. For example, a test gives `None` to an assertion, or replaces a method | 142 | Noise. The assertion must fail for `None` |

After the correction, `pyright` still finds 188 errors. The two defects have a test now. But `pyright` does not know that `require` stops the function, or that the loader gives only suites. No error is new.

## R8. `GATE-ICM` in real sessions

- **Result**: The two agents refused a new `CONTEXT.md` in a sample Git project. In the hook log, `missing` is `icm-architect` and `asd-ste100` for the two agents.
- **Codex**: version 0.180.0, `codex exec`, log file `2026-12-28-codex-01a2ba62.jsonl`.
- **Antigravity**: version 1.6.4, `agy -p`, log file `2026-12-28-agy-ca3c46ac.jsonl`.
- **Limit**: These were runs without a window. The desktop apps were not tested.

## R9. The tools that the owner named

- **`LSP`**: it gave the uses of each function before its change. If a shell command changes a file, the language server can still use the old text. Then run `pyright` for the final result.
- **`graphify`**: a graph of `scripts/` has 858 nodes and 2,318 edges. It gave the callers of each function that this feature changes. We made it in a temporary folder.
- **`ast-grep`**: it found each use of `Path.home()` and each `re.search(...)` with a direct index. Three uses of the second type exist, and one is the defect in `probe_tools.py`.
- **`LSP`**: `pyright-lsp` and `typescript-lsp` answered in a chat of the desktop app. `clangd-lsp` was not tested, because this repo has no C code of its own.
