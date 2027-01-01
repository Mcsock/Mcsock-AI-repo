# Progress

This file tells the current state of the work. Replace old text. Do not add a history. The history to 2026-12-27 is in Git: `git show 918ac10bb:PROGRESS.md`.

## Verified
- DeepSeek Harness made an audit of the hooks on 2027-01-01, and Claude compared each finding with the code.
  - The 16 main findings are closed. Finding 8 was half correct: the constitution requires the `WAIT` status of Codex, thus that part did not change.
  - Six of the ten small findings have a correction. The other four did not change.
  - Each correction in the hook code has a test or a case of the doctor.
  - The doctor did not fail for a break that only stops the hook. It now shows `FAIL` for such a break, also in its fast mode.
  - The export of `sync-personal-config.ps1` now hides secrets by key name, flag, URL, header and token prefix. The export of the current templates did not change.
  - `optimize-agent-budget.ps1` now moves a removed skill folder to `skills-removed`. Before, it deleted the folder.
  - The complete doctor on the final code gives 827 passed, 0 failed, 5 skipped and 1 that waits for the owner (Codex). It takes 458 seconds.
  - After that run, the new copy for Codex was installed and the owner approved its six hooks. `LIVE-MATCH` and `LIVE-TRUST` pass.
  - The old code and the new code gave the same answer for 4,256 of 4,258 recorded calls. The two differences are changes of only punctuation.
- All 37 vendored repos were synced on 2027-01-01 (commit `13c64d4e7`), and 23 of them changed. The installed skills are equal to the repo (0 differences). `graphify` on this PC is 0.9.139.
  - After the sync, three programs on this PC were older than the repo. `fast-anything` is now 4.5.0, `ctx7` is 0.13.10 and `rust-anything` is 6.5.0. The skill `fast-profile` is now in `skills.json`.
  - The new skill `fast-anything` needs its MCP server. Claude Code and Codex now have it. Each agent called `fast_inspect` in a sample project, and the server used the correct folder. Without the server, use [the CLI](tools/CONTEXT.md#fast-anything-without-its-mcp-server).
- A line `Nguồn cũ:` that names only files of the project itself does not count as research now (2026-12-31). Before, the hook accepted such a file if its name was in the output of an earlier search. In 18 real lines, the hook now refuses the 7 lines that name only files of the project.
- The hooks and their checks are faster ([spec 012](specs/012-faster-checks/spec.md), 2026-12-31). The complete doctor gives 664 passed, 0 failed and 1 that waits for the owner (Codex). The answers for the recorded sessions of Claude Code are equal ([all numbers](specs/012-faster-checks/research.md#results)).
  - The complete doctor takes 319 to 350 seconds in two runs (before: 434 to 454). It shows a defect in a list or a document after 4 seconds and stops.
  - `check-icm.ps1` takes 1.9 seconds (before: 3.9). It now also accepts a document with a letter that is not ASCII in its name.
  - A hook starts in 65 to 69 ms (before: 85 to 92).
  - The owner approved [method A](specs/012-faster-checks/research.md#methods-that-check-less) on 2026-12-31. A break in the shared code now plays for one agent. Before, the number of results was 1003. No break was removed. Methods B, C and D are not applied.
- The review of the hook log on 2026-12-30 found three defects. Each one now has a correction and a test that fails on the old code:
  - Antigravity puts a notice before a long command output. The hook did not read that output, thus it refused six edits after a correct run of `pyright`.
  - In DeepSeek Harness, the check before an edit also ran for other tools. It failed for `skill`, `bash`, `grep` and `web_fetch`, and it refused `read` for a code file.
  - The audit and the doctor did not read the sessions of the Antigravity app. The audit now compares 158 edits of Antigravity, and 0 are without a hook record.
  - The live hooks of Claude Code, Antigravity and DeepSeek Harness start from this repo, thus no new installation is necessary.
- A name of a CLI or an MCP server does not count if it is only the target of the work (constitution 11.0.0). An example is "add a button for deepseek harness". The owner approved this rule on 2026-12-30. In 358 real requests, the rule removes 3 of 56 names, and all 3 were incorrect. The full doctor on the final code gives 1003 results with 0 failures, and 1 waits for the owner (Codex).
- Work on the hooks has faster checks ([spec 011](specs/011-faster-hook-work/spec.md)). `hook_doctor.py --only <rule>` checks one rule in approximately 60 seconds or less. The run without an option now does all checks before a commit: cases, breaks, all Python tests in `scripts/` and `check-icm.ps1`. It takes approximately 7 minutes (the owner accepted this on 2026-12-28) and gives 990 results with 0 failures ([all numbers](specs/011-faster-hook-work/research.md#results)). The owner approved the open Python programs for the tests and the breaks on 2026-12-28.
- The hooks ask Git each question one time in a run. No rule changed its decision: 801 answers from real sessions are equal, and 819 answers for the final code.
- The hooks are faster ([spec 010](specs/010-faster-hooks/spec.md)). No rule changed its decision: 915 answers from real sessions are equal. The end of a turn with changed files takes 4.9 seconds or less (before: 9.5 or more). The first edit in a long session takes 1.1 seconds (before: 3.4). The full doctor takes 374 seconds (before: 450) ([all numbers](specs/010-faster-hooks/research.md#results)).
- The doctor has the option `--fast` for the time of a change. It takes 249 seconds, 67% of the time of the full run. The owner accepted this on 2026-12-28. The full run stays necessary before a commit. All tasks of spec 010 are complete.
- The owner selected small corrections in Python and no port of the hooks to Rust, after a measurement on 2026-12-28.
- The Rust tools are installed: Rust 1.101.0 with `clippy` and `rust-analyzer`, the CLI `rust-anything` and the plugin `rust-analyzer-lsp`. In a sample project, `rust-analyzer` and `cargo check` found an error on purpose. `GATE-LANGUAGE` and `STOP-LANGUAGE` now include `.rs` files (constitution 10.0.0).
- `rust-anything` is in `tools/`. `skillspector` found nothing dangerous in its skill and its plugin.
- `fast-anything` (commit `3663054`) and the skills of `ast-grep` (commit `eeaf83b`) are in `tools/`. The owner approved them on 2026-12-28. The registry has 18 core skills. In a temporary clone with all files in Git, `check-icm.ps1` and `test_agent_doctor.py` pass.
- [demolab](https://github.com/google-gemini/demolab) (commit `19edd06`) is not in this repo. This is a decision of the owner on 2026-12-28.
  - `gemini-frontend-design` and `deep-research` do almost the same work as `hallmark`, `impeccable` and `research`.
  - `nano-banana-parallax` and the image part of `research-visuals` need a Gemini API key. The environment variables of this computer have no such key.
  - `skillspector` gave a high risk to these two skills. We read each finding, and all of them were false. It did not examine `gemini-frontend-design` and `nano-banana-parallax` completely.
- [markitdown](https://github.com/microsoft/markitdown) is not in this repo. This is a decision of the owner on 2027-01-01.
  - Git tracks no PDF, Office or EPUB file in this repo. Thus the tool has nothing to convert here.
  - The skills `pdf`, `docx`, `pptx` and `xlsx` of Claude Code and the tool `graphify` already read most of these formats.
  - The repo of markitdown has no `SKILL.md`. It is a Python library with a CLI. If a task needs it, run it with `uvx --from "markitdown[pdf,docx,pptx,xlsx]" markitdown <file>`. Do not add it to `tools/`.
- An installed rule file can have [local rules](_shared/agent-doctor.md#behavior) for only one computer. The two sync scripts keep them, and the export does not copy them to this repo. The owner asked for this on 2026-12-30.
- Results on the final code of spec 010: doctor 413 passed and 0 failed, `--prove` 569 passed, and all hook test files pass. `pyright` finds 198 errors. The 3 new ones are not defects.
- [Spec 013](specs/013-fix-stress-defects/spec.md) corrected the 35 defects of the hooks. Astra and Neon wrote the code, and Claude corrected and merged it. Results on the final code: doctor 811 passed, 0 failed and 1 waiting, in 421 seconds.
- The hook code now has a hook for each code of the [constitution](.specify/memory/constitution.md). [Spec 002](specs/002-load-named-skills/spec.md) added START-NAMED, GATE-SKILL, GATE-NAMED and STOP-NAMED for the three agents. START-SKILL now applies only to subagents that can write code. The tests pass, and each new behavior has a test that fails without it.
- The hooks also find the names in the tables of `skills/`, `design/`, `mcp-servers/` and `tools/` (constitution 6.0.0). This applies in each project, also if the item is not installed. The hooks find 35 of the 35 names for the three agents. A library name, for example `motion`, needs `/` before it, or the word skill, tool or plugin next to it.
- The names are loose (constitution 7.0.0). `speckit` counts for `spec-kit`. For a name in an ICM table, a short form and one incorrect letter also count. In 102 old requests, the new search found one more name, and it was correct.
- A request after a note of the app in tags is now a new request. Before this fix, the hook kept the names and the research of the earlier request. This occurred in linked sessions of the desktop app.
- If such an item is not an installed skill, the agent must read its full entry file. A call of the server with that name also counts. One read in a real Claude Code session was found in its transcript.
- The global rules in `personal-config/` and the hook guides describe the new behavior. All tasks of spec 002 are complete.
- `check-icm.ps1` now fails for each structure defect of [spec 006](specs/006-fix-icm-defects/spec.md), for example a missing contract, a missing row, a wrong anchor or a wrong number. Each rule has a test. The repo passes.
- The files of a step must have less than 8,000 tokens. The mandatory skills do not count (decision of the owner). Three long routes are recorded exceptions: `graphify`, `rea` and `rembg`. The global rules tell the agents to run the check of the workspace first, and `links.py` only without such a check.
- A call of `LSP` counts for a plugin with a language server (constitution 8.0.0). The research check is fast after long output. The Claude hooks and the doctor use `CLAUDE_CONFIG_DIR`.
- `pyright` finds 188 errors in `scripts/`: 2 real defects and 186 that are noise. The two defects are corrected and have a test. The number did not change, because `pyright` does not understand the two corrections.
- `GATE-ICM` refused a new `CONTEXT.md` in a real session of Codex and of Antigravity on 2026-12-28 ([evidence](specs/006-fix-icm-defects/research.md)).
- The hook code is live for the three agents. The owner approved the six Codex hooks of spec 011 on 2026-12-28, and `LIVE-TRUST` passes. The global rules on this computer are the same as `personal-config/`.
- `GATE-STE` and `STOP-STE` ([spec 003](specs/003-enforce-ste-documents/spec.md)) are live for the three agents. An agent must load `asd-ste100` before it adds text to a document. The tests pass, and each new behavior has a test that fails without it.
- `GATE-ICM` and `STOP-ICM-LOAD` ([spec 004](specs/004-enforce-icm-load/spec.md)) are live for the three agents. An agent must load `icm-architect` before it creates a structure file, for example a `CONTEXT.md` or a document in a new folder. The same functions serve the two skills. The tests pass, and each new behavior has a test that fails without it.
- At the end of the turn, the hook now also sees an `.md` file that the agent moved and committed in the same turn. Before this fix, it did not see that file.
- The hook now sees a skill command that the owner types. Before this fix, it missed the usual format of Claude Code.
- Each working folder has a `CONTEXT.md`. `check-icm.ps1` finds zero broken links.
- Our documents obey ASD-STE100. `check-icm.ps1` runs the linter of the `asd-ste100` skill on them.
- The hook doctor ([spec 005](specs/005-independent-hook-doctor/spec.md)) now has its own cases. They come from the constitution, not from the suites. Its option `--prove` breaks the hook code on purpose, and the cases find each break. The cases include a Git worktree of this repo, a clone and a different project. They found defects there, and the hook code is now corrected. The cases show no open defect in `GATE-STE`, `STOP-STE`, `GATE-ICM` and `STOP-ICM-LOAD` for the three agents.
- Stop now also checks work that another Stop hook (for example `/goal`) continues. Before this fix, that work had no check. The tests pass for the three agents.
- The code tools are installed: `pyright`, `typescript-language-server`, `clangd`, `ast-grep` and `fast-anything`. The three LSP plugins of Anthropic are on in Claude Code. In a sample project, each language server found an error on purpose and the uses of a function. The rules for bug fixes now use them ([installation](_shared/agent-install.md#code-tools)).
- The owner increased the size limit of the global rule files from 8,000 bytes to 32 KiB, the default limit of Codex. The limit is in `test_profiles_and_budget`. The test measures each file alone. Codex adds the sizes of all its `AGENTS.md` files.
- The six codes for code work were examined ([spec 008](specs/008-examine-code-hooks/spec.md)). `GATE-SKILL`, `START-SKILL` and `STOP-COMMENT` had no defect. Five small corrections repair the others:
  - A read of a routing file such as `tools/CONTEXT.md` is not research.
  - A library path in the output of a command is not research, unless the command names that file.
  - `check-icm.ps1` next to a test suite does not cause an incorrect reminder.
  - The text "188 errors of" is not a failed test.
  - A change of only punctuation in a document is new text again.
- The hooks now require the code tools ([spec 009](specs/009-require-code-tools/spec.md), constitution 9.1.0, approved by the owner). There are three new codes:
  - `GATE-LANGUAGE`: an edit of an existing Python, JavaScript, TypeScript, C or C++ file needs a use of its language tool in the request.
  - `GATE-PATTERN`: the same change in a third place needs a run of `ast-grep`.
  - `STOP-LANGUAGE`: a reminder at the end of the turn, also for a new file.
  - If a tool is not installed, the edit passes and the hook tells the user one time.
- `GATE-LANGUAGE` refused an edit in a real session of Claude Code. After one call of `LSP` and the other steps, the same edit passed. On the old session files, all 7 refusals and 14 reminders were correct ([numbers](specs/009-require-code-tools/research.md#r9-real-sessions)).
- Results on the final code of spec 009: doctor 413 passed, `--prove` 569 passed, and all hook test files pass. `pyright` finds 195 errors. The 7 new ones are in the test files and are of the same types as the old ones.
- `GATE-SKILL` refused an edit in a real session of Claude Code on 2026-12-28, and `START-SKILL` gave its text to a real subagent. Both were small sessions that we started for this purpose.
- Results on the final code of spec 008: doctor 370 passed and 1 waits for the owner (`LIVE-TRUST`), `--prove` 479 passed, and all seven test files pass. `pyright` still finds 188 errors.
- The hook log and its audit are correct ([spec 007](specs/007-correct-hook-log/spec.md), constitution 9.0.0). A refusal names each missing step, and the audit counts each step. LOOP counts each step separately. The audit finds a missing SessionStart (`NOSTART`) and a request without a Stop (`NOSTOP`). It also reads `CLAUDE_CONFIG_DIR` and `CODEX_HOME`. If the hook cannot write the log, it tells the user one time for each session. No rule changed its decision. Old log files stay readable. On the real log, the counts are equal to a direct count of the log lines.

## Open uncertainties
- The comparison of recorded calls had a time limit. Thus it does not include all sessions.
- Nobody saw the corrections of 2027-01-01 in a real session of Codex, Antigravity or DeepSeek Harness. Simulated events cover them.
- Nobody marked the 11 items of [the checklist](specs/013-fix-stress-defects/checklists/decisions.md) for the requirements of spec 013. They are for a reviewer.
- The corrections of spec 013 were tested with simulated events and recorded sessions. Only Claude Code used them in a real session.
- The time of the checks for one piece of hook work is an estimate of 11 minutes for one rule. No such work happened after spec 011.
- Nobody marked the 12 items of [the checklist](specs/011-faster-hook-work/checklists/coverage.md) for the requirements of spec 011. They are for a reviewer.
- `skillspector` did not examine `tests/` and most of `docs/` of `fast-anything`. Another session read only a sample of its findings in `scripts/`, `src/` and `crates/`.
- Not seen in a real session: `GATE-PATTERN` and `STOP-LANGUAGE` in each agent, and `GATE-LANGUAGE` in Codex and Antigravity. Simulated events cover them.
- A Codex session file can have more than 90 MB. We did not measure the first refusal with such a file.
- `skillspector` did not examine the folders `src/` and `tests/` of `rust-anything` completely, because it stopped at its time limit. We read the list of its dependencies, and it has no network library.
- Nobody saw `GATE-LANGUAGE` with a `.rs` file in Codex and Antigravity. Simulated events cover it.
- Nobody marked the 10 items of [the checklist](specs/010-faster-hooks/checklists/equality.md) for the requirements of spec 010. They are for a reviewer.
- Nobody marked the 20 items of [the checklist](specs/009-require-code-tools/checklists/decisions.md) for the requirements of spec 009. They are for a reviewer.
- The message about a failed log write was tested with simulated events, not in a real session. Antigravity shows it only in stderr.
- We know no record of an interruption in Antigravity. Thus an interrupted request there shows as `NOSTOP`.
- Not seen in a real session: a reminder of `STOP-COMMENT` in each agent, a refusal of `GATE-SKILL` in Codex, and `STOP-TEST` and `STOP-SOURCE` in Codex and Antigravity. Simulated events cover them.
- Stop still reminds a session about files that another session changed. The hook cannot separate the two sessions.
- Nobody marked the 17 items of [the checklist](specs/008-examine-code-hooks/checklists/decisions.md) for the requirements of spec 008. They are for a reviewer.
- Nobody marked the 20 items of [the checklist](specs/007-correct-hook-log/checklists/log-and-audit.md) for the requirements of spec 007. They are for a reviewer.
- In a chat of the desktop app, we saw `pyright-lsp` and `typescript-lsp`. We did not see `clangd-lsp` there.
- Nobody marked the 19 items of [the checklist](specs/006-fix-icm-defects/checklists/check-and-hooks.md) for the requirements of spec 006. They are for a reviewer.
- If a shell command changes a file, the language server can still use the old text. Run `pyright` for the final result.
- No test on a second computer. CLIs, MCP servers and Antigravity plugins need a manual installation there.
- No test of the REA 7.0.0 migration. No byte comparison of the vendored repos with upstream.
- No test with the real `agy` of `/gemini:rescue` through its subagent, the Gemini adversarial review or the Gemini review gate.
- No test of the Gemini plugin on macOS or Linux.
- The codes of spec 002, and the four codes for `asd-ste100` and `icm-architect`, were tested with simulated events. In the log of real sessions, we saw START-NAMED, GATE-NAMED, GATE-ICM and GATE-STE.
- The constitution does not tell what STOP-STE and STOP-ICM-LOAD do if the skill is not installed. The hook then gives no reminder about the load. It still finds Vietnamese text.
- The constitution does not settle four more points. They are in R7 of [the research](specs/005-independent-hook-doctor/research.md).
- GATE-ICM also applies to an uncommitted file that is on the disk, because the constitution uses the commit. Thus a new session needs the skill also to mark a task in an uncommitted `tasks.md`. We do not know if the owner wants this.
- Spec 002: the search for names was compared with 92 old requests. The agent made the list for that comparison, and the owner did not check it. A request that only talks about an item, for example "the plugin codex", also counts.
- Spec 002: the output of a shell command can be cut in Codex. Then a read of a long entry file does not count. The longest one is `design/rembg/README.md`, with 30,000 characters. The agent can write the `Chưa nạp:` line.
- Codex hooks: subagents, compaction and the desktop app were not seen in a real session.
- Antigravity hooks: a passed test, a run that Claude started and the Antigravity app were not seen in a real session.

## Known defects
- Two skills are newer than the newest release of their program after the sync of 2027-01-01:
  - `memory-leak-debugging` names `get_memory_metrics`. `chrome-devtools-mcp` 1.17.0 does not have it. The other memory tools work, because Codex and Antigravity now start the server with `--memoryDebugging`.
  - `reverse-engineer-anything` names `inspect_cpp_classes` and `read_file_bytes`. REA 7.1.0 (installed) and 7.2.0 (newest) do not have them. The owner decided on 2027-01-01 to keep 7.1.0.
- The hooks have no known defect that a [stress case](_shared/rule-hooks.md#stress-cases) shows. Their known limits are in [the hook guide](_shared/rule-hooks.md#limits).
- Agent Doctor and `sync-personal-config.ps1` use only the usual config folders.

## Next actions
0. After a pull of spec 010 on another computer, run `scripts/agent-doctor.ps1 -Sync -Install`. It installs the six new skills.
1. Do the steps "Real session" of [the quickstart](specs/002-load-named-skills/quickstart.md) for each agent.
2. From 2027-01-03, run `python -X utf8 scripts/hook_audit.py 7`. Make sure that the data is complete. Then read the reminders of each rule. Remove a rule if more than half of its reminders are wrong.

Known audit entries on 2026-12-28: EARLY 3, UNREAD 1 (`local ai`), OPEN 10, NOSTART 1 (Antigravity session `66c07e17`).
The sample projects next to this repo are gone. Make new ones for a test in a real session.
