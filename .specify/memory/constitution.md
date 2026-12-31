# Mcsock Hooks Constitution

This is the rule set for the three agents. It has 28 codes. Each code in bold is one rule that a test can check. There are no codes outside this list.

- Hook code: the core and Claude Code are in `scripts/claude_hooks.py`. Codex is in `scripts/codex_hooks.py`. Antigravity CLI (agy) is in `scripts/agy_hooks.py`. The shared checks are in `scripts/rule_hooks.py`.
- The test suite of each agent MUST run the same scenarios for each code, except for the differences in section VI.

## Core Principles

There are four principles:

- Enforce only a rule that has no exception and that a machine can check.
- Do not predict which files a shell command will write. Read Git at the end of the turn.
- At session start, give only the catalog. Load content at the step that needs it.
- Remind a maximum of one time for each turn.

### I. Start a session with the minimum

The catalog contains names, descriptions and paths. The skill list with its full descriptions is part of the catalog. The owner accepts its token cost, because the agent then selects the correct skill.

At session start, after `/clear` and after compaction, the hook gives only the summary of the code rules and the note lines. This text MUST NOT be longer than 2,000 characters. It MUST NOT contain the content of a skill, a spec, the constitution or a document.

- **START-SKILL**: A subagent that can write code MUST get the content of `karpathy-guidelines` and `ponytail`. The reason: it does not see the skills of the main session, and some types cannot load a skill. If the content is longer than 9,500 characters, the hook MUST name the skills to load. A read-only subagent MUST NOT get this content.
- **START-NOTES**: The hook MUST give one line for each item that exists. The line only points to the file. The items are `PROGRESS.md`, a Spec Kit feature with open tasks, a graphify graph and a design document. The hook MUST NOT name an item that does not exist, or a Spec Kit feature with no open tasks.
- **START-NAMED**: If the request names a skill, plugin or tool, the hook MUST immediately give the correct name and the way to load it. It MUST NOT give the content of the skill.

### II. Complete the steps before a file edit

In this section, "refuse" means that the hook stops the file edit tool. The same call sent again is also refused. One refusal MUST name all missing steps and the skills to load. Thus the agent stops only one time.

- **GATE-RESEARCH**: The hook MUST refuse an edit of a code file if the agent did no research for this request. The code of the project itself is not research. A line `Nguồn cũ:` that names a source from earlier in the session MUST count as research. A failed search MUST NOT count.
- **GATE-SKILL**: The hook MUST refuse an edit of a code file if the main session did not load `karpathy-guidelines` and `ponytail`. After compaction, the session MUST load the two skills again, because they can be gone from the context. If code changed in another way before the load, the hook MUST name it at the end of the turn. A session without code edits MUST NOT need these skills.
- **GATE-LANGUAGE**: The hook MUST refuse an edit of an existing code file without a use of its language tool in this request. One use MUST be sufficient for all files of that language in the request.
- **GATE-PATTERN**: The hook MUST refuse the same change in a third place of one request if the agent did not run `ast-grep` in this request. One run MUST be sufficient for the request.
- **GATE-ICM**: The hook MUST refuse a new structure file if the session did not load `icm-architect`. This also applies in a Spec Kit phase. One load MUST be sufficient for the full session.
- **GATE-STE**: The hook MUST refuse an edit of a document if the session did not load `asd-ste100`. This also applies in a Spec Kit phase. One load MUST be sufficient for the full session.
- **GATE-NAMED**: This code applies to a request that names one or more items. If the agent loaded none of them, the hook MUST refuse a file edit in the project. A line `Chưa nạp: <name>, <reason>` for each missing name MUST be sufficient for this code. That line MUST NOT open GATE-SKILL, GATE-ICM or GATE-STE.
- **GUARD-UPSTREAM**: A file edit tool MUST NOT change an upstream folder. If an upstream file changes in another way, the hook MUST name it at the end of the turn.

If a skill for GATE-SKILL, GATE-ICM or GATE-STE is not installed, that code MUST let the edit pass. It MUST write this to the log and tell the user one time. These three codes refuse an edit and do not preload the skills, because only some sessions need them. A pointer line in `AGENTS.md` was not sufficient, because agents ignored it.

If a tool for GATE-LANGUAGE or GATE-PATTERN is not installed or cannot start, that code MUST also let the edit pass. It MUST write this to the log and tell the user one time.

#### Language tool

| Language | Files | Language server | Type checker |
|---|---|---|---|
| Python | `.py` | `pyright-lsp` | `pyright` |
| JavaScript and TypeScript | `.js`, `.mjs`, `.cjs`, `.jsx`, `.ts`, `.tsx` | `typescript-lsp` | `tsc` |
| C and C++ | `.c`, `.h`, `.cpp`, `.hpp` | `clangd-lsp` | `clangd` |
| Rust | `.rs` | `rust-analyzer-lsp` | `cargo check` or `cargo clippy` |

A use of the language tool is one of these:

- A call of the `LSP` tool on an existing file of that language. The call must find a server. A call with an empty result also counts.
- A run of the type checker of that language, if a call of `LSP` on such a file failed before in this request. If no language server is installed for that language, the failed call is not necessary.

These rules apply:

- A run that finds errors in the code MUST count. A run that shows only the version or the help MUST NOT count.
- GATE-LANGUAGE MUST NOT refuse a file type that is not in the table, a new file, a deletion, an upstream file or a temporary file.

#### Same change

- A change is the words that an edit removes and adds, without the equal words around them. A change without a word, for example only spaces or punctuation, MUST NOT count.
- A place is a file and the text that the edit replaces. The same edit sent again is the same place. One edit that replaces all matches in a file is one place.
- A run of `ast-grep` that finds nothing MUST also count. A run that shows only the version or the help MUST NOT count.
- GATE-PATTERN applies only to a language that `ast-grep` can read. It MUST NOT apply to an edit that writes a full file.

#### Structure file

A structure file is an `.md` file that is not in the current commit of a Git project. One or more of these conditions MUST also be true. A file that Git ignores and an upstream file MUST NOT count.

- Its name is `CONTEXT.md` or `AGENTS.md`.
- It is in a subfolder that the current commit does not have. This is also true if `mkdir` made the folder before.
- It is in this repo, in any folder.

#### Document

A document is an `.md` file in a Git project. An agent MUST write each document in English that obeys ASD-STE100. The reason: each agent must read a rule in only one way.

- A file that Git ignores and an upstream file MUST NOT count. In this repo, a file that `check-icm.ps1` does not check MUST NOT count.
- An edit that only removes text or changes a checkbox MUST NOT count.
- Quotes, code and the fixed labels of this constitution, for example `Nguồn:`, can stay in another language.
- The owner can name another language or style for a document. The agent then writes this in the last reply. GATE-STE still applies, because a hook cannot check this exception.

#### Load

A load is a call that completes without an error. If the agent reads a `SKILL.md`, a template or a document and then does the steps by hand, this MUST NOT count. The only exceptions are the entry file of an ICM table, as this section tells, and the differences in section VI.

- Skill: the agent starts it with the `Skill` tool, or the owner types its `/` command. The load is valid for the full session.
- Plugin: the agent starts a command, a skill or an agent of that plugin in this request. A call of the `LSP` tool in this request also counts. A language server of that plugin must handle that type of file, and the call must find a server.
- Tool: the agent runs that CLI, or calls a tool of that MCP server, in this request.
- Item of an ICM table: this applies if no installed skill has the name of the item.
  - If the entry file in the table is the `SKILL.md` of an installed skill, the agent loads that skill.
  - If not, the agent reads the full entry file. The read is valid for the full session.
  - A load of an installed skill of the same family also counts. For `spec-kit`, this is each `speckit-*` skill.
  - If the item is also a plugin, CLI or MCP server on this computer, its use in this request also counts.

#### Name

A request names an item if the words that the owner typed contain one of these:

- The name of a skill, plugin, CLI or MCP server on this computer.
- A name in the first column of an ICM table. The ICM tables are the tables in the `CONTEXT.md` of `skills/`, `design/`, `mcp-servers/` and `tools/` of this repo. This applies in each project, also if the item is not installed.
- A command in the form `/name`, also if it is not installed.

These rules apply:

- Upper case and lower case, and `/` and `／` MUST be equal. `icm` means `icm-architect`.
- The separator is not important. `spec-kit`, `spec kit` and `speckit` MUST be equal.
- For a name in an ICM table, a short form MUST also count. It has two or more words of the name in the same order, for example `demo lab` for `google-demo-lab`. The name without the words skill, skills and mcp is also a short form, for example `karpathy` for `karpathy-skills`.
- For a name in an ICM table, one incorrect letter in a word of seven or more letters MUST NOT prevent the match, for example `hallmrak`.
- A short form that fits two items MUST NOT count.
- Some names are also common words (`research`, `run`, `docs`), names of agents (`codex`, `gemini`, `claude`) or names of software libraries (`tailwindcss`, `three.js`, `motion`). Some short forms are also usual words (`ui ux`, `replica`). They count only with `/` before them, or with the word skill, tool or plugin next to them.
- A name of a CLI or an MCP server MUST NOT count if it is only the target of the work. An example is "add a button for deepseek harness". A name is only the target if each use of the name comes immediately after `cho`, `của`, `for` or `of`.
  - One or two of these words can be between them: `cái`, `con`, `bản`, `app`, `the`, `my`, `this`.
  - This rule MUST NOT apply to a skill, a plugin, a name in an ICM table or a command in the form `/name`.
- The agent loads each item at the first step that needs it. Thus GATE-NAMED needs only one loaded item, and STOP-NAMED needs all of them.
- If an item is not in the session, the agent MUST write the line `Chưa nạp:` immediately. It MUST NOT do the work by hand without that line.

### III. End of the turn

In this section, a change to a file MUST count if it comes from a file edit tool, a shell command or a script.

- **STOP-TEST**: If code changed and no test passed after the last change, the hook MUST remind. If a test runs in the background, the hook waits and does not remind.
- **STOP-COMMENT**: If the changed code of this turn has a new comment or docstring, the hook MUST remind. It does not remind about an old comment.
- **STOP-LANGUAGE**: This code applies to a turn that changed a file in the table "Language tool". If the agent did not use its language tool in this request, the hook MUST remind. A new file also counts. A use after the change MUST be sufficient. If the tool is not installed or cannot start, the hook MUST NOT remind.
- **STOP-SOURCE**: If code changed without research, the hook MUST remind. It MUST also remind if the last reply has no `Nguồn:` or no `Edge case:`.
- **STOP-ICM**: If an `.md` or `.json` file changed in this repo, the hook MUST run `check-icm.ps1`. It MUST report a failure.
- **STOP-ICM-LOAD**: If there is a new structure file and the session did not load `icm-architect`, the hook MUST remind. The agent then loads the skill and examines those files.
- **STOP-STE**: This code applies to a turn that changed a document. The hook MUST remind if one or more of these conditions are true:
  - The session did not load `asd-ste100`.
  - The linter `ste-lint.py` of that skill finds a hard violation in a changed line. The rule `synonym-rotation` MUST NOT count, because it also reports correct words.
  - A changed line has Vietnamese text that is not a quote, code or a fixed label. The linter does not find this error.
- **STOP-NAMED**: This code applies to a turn that changed a file. If a named item is not loaded and the last reply has no `Chưa nạp:` line for it, the hook MUST remind.
- **STOP-ONCE**: One reminder MUST contain all open items. The hook MUST remind only one time for each request.
- **STOP-SILENT**: If the turn changed nothing, the hook MUST show nothing. A change by the owner between two requests MUST NOT count for the agent.

### IV. A failed hook does not stop the work

- **SAFE-OUTPUT**: Each run MUST end with exit code 0. It MUST print the correct JSON for that agent, or nothing. If the hook fails, the error MUST show in a warning or in stderr.
- **SAFE-INPUT**: Incorrect input MUST NOT cause a refusal. The hook MUST write it to the log as an error.
- **SAFE-SPEED**: The check before an edit MUST take less than 3 seconds when the computer does no other work.
- **SAFE-LOG**: Each run MUST have a start line and an end line in the log. If the hook cannot write the log, it MUST tell the user one time for each session. The hook MUST hide tokens and passwords with a known format in a command. Quoted comments, file content and chat content MUST NOT go into the log.
- **SAFE-INSTALL**: Install and uninstall MUST NOT change other hooks and settings of the user.

### V. The live hooks are the tested hooks

- **LIVE-MATCH**: For each agent, the registered commands, tool filters, time limits and script copies MUST be the same as the current source installs. The hooks MUST be on. For Claude, they MUST NOT run together with the older set.
- **LIVE-TRUST**: The six Codex hooks MUST be `trusted` and on. Codex does not run a hook that is not approved, and it shows no error.

Only the owner can approve a Codex hook. Thus, if one of these two codes does not pass for Codex, the doctor MUST show `WAIT` and the necessary action. `WAIT` is not a failure. For Claude and agy, the result MUST be `FAIL`. It MUST also be `FAIL` if the check itself fails.

### VI. Permitted differences

| Agent | Difference | Reason |
|---|---|---|
| Claude | Permission rules in `.claude/settings.json` do GUARD-UPSTREAM, not the hook | Codex and agy have no equivalent permission rules |
| Codex, agy | If the hook cannot read the transcript, the seven GATE codes let the edit pass and write `blind` to the log | The hook does not refuse without data |
| Codex, agy | A full read of the `SKILL.md` of an installed skill counts as a load | There is no `Skill` tool |
| Codex, agy | A call of `LSP` never counts as a load of a plugin | There is no `LSP` tool |
| Codex, agy | A run of the type checker always counts as a use of the language tool | There is no `LSP` tool |
| Codex | STOP-TEST does not know about a test in the background | The `Stop` event of Codex has no such list |
| agy | GATE-SKILL does not need a new load after compaction | There is no compaction event |
| agy | There is no START-SKILL. GATE-SKILL applies to a subagent as to the main session | The hook cannot identify a subagent |
| agy, a run that Claude started (`<run_permissions>`) | GATE-RESEARCH, STOP-SOURCE, STOP-ICM, GATE-LANGUAGE, STOP-LANGUAGE, GATE-PATTERN and the three NAMED codes do not apply. For a read-only run, no STOP code applies | There is no network, and a command that needs a permission ends the run. Claude writes the prompt and does those steps |

Add a new code only after the same real error occurs two times, or if the owner asks for it. Remove a code if more than half of its reminders are wrong.

## Safety limits

- The doctor MUST write only to its own temporary folder. It MUST NOT change the real config, state or log of an agent. There are two exceptions. Codex can write its log and state when LIVE-TRUST starts `codex app-server`. Python can write `__pycache__` next to the source.
- An agent MUST NOT change `trusted_hash` or approve a hook in Codex. Only the owner approves hooks.
- A hook reminds about work. It is not a security boundary. The hook guides show the known limits.

## Procedure to change hook code

1. If the new behavior has no code, change the constitution first.
2. Write a test that shows the error. Then change the code. If you change the core or the shared checks, test the three agents.
3. Run `python -X utf8 scripts/hook_doctor.py`. The result MUST have no `FAIL` about behavior.
4. If `LIVE-MATCH` is `FAIL` or `WAIT`, tell the owner to install again. For Codex, the owner approves the hooks again in `/hooks`.
5. Run the doctor again. Report the work as complete only if all items pass. If an item waits for the owner, name it.

## Governance

This constitution has priority over the hook guides and the hook code. If they do not agree, correct the guides or the code.

- **Amendment**: Change this file only when the owner asks for it. If you add or remove a code, you MUST also add or remove its test in `scripts/test_claude_hooks.py`.
- **Version**: MAJOR if you remove a code or change its meaning. MINOR if you add a code or a section. PATCH if you change only the words.
- **Compliance**: Each change to hook code MUST include the result of the doctor. Do not make a rule weaker to get a pass.

**Version**: 11.0.0 | **Ratified**: 2026-12-27 | **Last Amended**: 2026-12-30
