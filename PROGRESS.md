# Progress

This file tells the current state of the work. Replace old text. Do not add a history. The history to 2026-12-27 is in Git: `git show 918ac10bb:PROGRESS.md`.

## Verified
- The hook code now has a hook for each code of the [constitution](.specify/memory/constitution.md). [Spec 002](specs/002-load-named-skills/spec.md) added START-NAMED, GATE-SKILL, GATE-NAMED and STOP-NAMED for the three agents. START-SKILL now applies only to subagents that can write code. The tests pass, and each new behavior has a test that fails without it.
- The hooks also find the names in the tables of `skills/`, `design/`, `mcp-servers/` and `tools/` (constitution 6.0.0). This applies in each project, also if the item is not installed. The hooks find 34 of the 34 names for the three agents. A library name, for example `motion`, needs `/` before it, or the word skill, tool or plugin next to it.
- The names are loose (constitution 7.0.0). `speckit` counts for `spec-kit`. For a name in an ICM table, a short form and one incorrect letter also count. In 102 old requests, the new search found one more name, and it was correct.
- A request after a note of the app in tags is now a new request. Before this fix, the hook kept the names and the research of the earlier request. This occurred in linked sessions of the desktop app.
- If such an item is not an installed skill, the agent must read its full entry file. A call of the server with that name also counts. One read in a real Claude Code session was found in its transcript.
- The global rules in `personal-config/` and the hook guides describe the new behavior. All tasks of spec 002 are complete.
- `check-icm.ps1` now fails for each structure defect of [spec 006](specs/006-fix-icm-defects/spec.md), for example a missing contract, a missing row, a wrong anchor or a wrong number. Each rule has a test. The repo passes.
- The files of a step must have less than 8,000 tokens. The mandatory skills do not count (decision of the owner). Three long routes are recorded exceptions: `graphify`, `rea` and `rembg`. The global rules tell the agents to run the check of the workspace first, and `links.py` only without such a check.
- A call of `LSP` counts for a plugin with a language server (constitution 8.0.0). The research check is fast after long output. The Claude hooks and the doctor use `CLAUDE_CONFIG_DIR`.
- `pyright` finds 188 errors in `scripts/`: 2 real defects and 186 that are noise. The two defects are corrected and have a test. The number did not change, because `pyright` does not understand the two corrections.
- `GATE-ICM` refused a new `CONTEXT.md` in a real session of Codex and of Antigravity on 2026-12-28 ([evidence](specs/006-fix-icm-defects/research.md)).
- The hook code is live for the three agents. The owner approved the six Codex hooks of spec 009 on 2026-12-28, and `LIVE-TRUST` passes. The global rules on this computer are the same as `personal-config/`.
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
- Not seen in a real session: `GATE-PATTERN` and `STOP-LANGUAGE` in each agent, and `GATE-LANGUAGE` in Codex and Antigravity. Simulated events cover them.
- The first refusal took 2.4 seconds with a session file of 18.8 MB. The limit is 3 seconds. A larger file can go above it.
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
- Agent Doctor and `sync-personal-config.ps1` use only the usual config folders.

## Next actions
1. Do the steps "Real session" of [the quickstart](specs/002-load-named-skills/quickstart.md) for each agent.
2. Do the work in [todo.md](todo.md): the check of `demolab` and the work for Rust. The owner paused the work for Rust on 2026-12-28. Continue it only after the owner asks.
3. From 2027-01-03, run `python -X utf8 scripts/hook_audit.py 7`. Make sure that the data is complete. Then read the reminders of each rule. Remove a rule if more than half of its reminders are wrong.

Known audit entries on 2026-12-28: EARLY 3, UNREAD 1 (`local ai`), OPEN 10, NOSTART 1 (Antigravity session `66c07e17`).
The sample projects next to this repo are gone. Make new ones for a test in a real session.
