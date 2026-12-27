# Progress

This file tells the current state of the work. Replace old text. Do not add a history. The history to 2026-12-27 is in Git: `git show 918ac10bb:PROGRESS.md`.

## Verified
- The lean hook set is installed for Claude Code, Codex and Antigravity. The owner approved the six Codex hooks.
- `GATE-STE` and `STOP-STE` ([spec 003](specs/003-enforce-ste-documents/spec.md)) are live for Claude Code and Antigravity. An agent must load `asd-ste100` before it adds text to a document. The tests pass, and each new behavior has a test that fails without it.
- `GATE-ICM` and `STOP-ICM-LOAD` ([spec 004](specs/004-enforce-icm-load/spec.md)) are live for Claude Code and Antigravity. An agent must load `icm-architect` before it creates a structure file, for example a `CONTEXT.md` or a document in a new folder. The same functions serve the two skills. The tests pass, and each new behavior has a test that fails without it.
- At the end of the turn, the hook now also sees an `.md` file that the agent moved and committed in the same turn. Before this fix, it did not see that file.
- The hook now sees a skill command that the owner types. Before this fix, it missed the usual format of Claude Code.
- Each working folder has a `CONTEXT.md`. `check-icm.ps1` finds zero broken links.
- Our documents obey ASD-STE100. `check-icm.ps1` runs the linter of the `asd-ste100` skill on them.
- The hook doctor ([spec 005](specs/005-independent-hook-doctor/spec.md)) now has its own cases. They come from the constitution, not from the suites. Its option `--prove` breaks the hook code on purpose, and the cases find each break. The cases include a Git worktree of this repo, a clone and a different project. They found defects there, and the hook code is now corrected. The cases show no open defect in `GATE-STE`, `STOP-STE`, `GATE-ICM` and `STOP-ICM-LOAD` for the three agents.
- Stop now also checks work that another Stop hook (for example `/goal`) continues. Before this fix, that work had no check. The tests pass for the three agents.

## Open uncertainties
- No test on a second computer. CLIs, MCP servers and Antigravity plugins need a manual installation there.
- No test of the REA 7.0.0 migration. No byte comparison of the vendored repos with upstream.
- No test with the real `agy` of `/gemini:rescue` through its subagent, the Gemini adversarial review or the Gemini review gate.
- No test of the Gemini plugin on macOS or Linux.
- The four codes for `asd-ste100` and `icm-architect` were tested only with simulated events. The hook log shows no refusal and no reminder of these codes in a real session of an agent.
- The constitution does not tell what STOP-STE and STOP-ICM-LOAD do if the skill is not installed. The hook then gives no reminder about the load. It still finds Vietnamese text.
- The constitution does not settle four more points. They are in R7 of [the research](specs/005-independent-hook-doctor/research.md).
- The doctor has no case for 18 rules. Its report names them. Most of them belong to the codes without a hook.
- GATE-ICM also applies to an uncommitted file that is on the disk, because the constitution uses the commit. Thus a new session needs the skill also to mark a task in an uncommitted `tasks.md`. We do not know if the owner wants this.
- Codex hooks: subagents, compaction and the desktop app were not seen in a real session.
- Antigravity hooks: a passed test, a run that Claude started and the Antigravity app were not seen in a real session.

## Known defects
- Claude Code: a very long word after `cat "$f"` can stop the research check by timeout. Then the edit passes.
- A failed log write shows no message. The audit does not find each missing Stop or SessionStart.
- The hooks do not read `CODEX_HOME` or `CLAUDE_CONFIG_DIR`.
- The [constitution](.specify/memory/constitution.md) has four codes without a hook: START-NAMED, GATE-SKILL, GATE-NAMED, STOP-NAMED.
- The hook doctor shows these four codes as `GAP`. The `GAP` lines stay until the four codes have hooks and tests.
- The hooks find Vietnamese text in a document. They do not find other languages.
- START-SKILL must apply only to subagents. The hook code still applies it to the main session. Thus the hook doctor shows three failures, one for each agent. To repeat one: `python -X utf8 scripts/hook_doctor.py --case start_skill_main_session claude`.
- [Spec 002](specs/002-load-named-skills/spec.md) does not include GATE-SKILL or the new START-SKILL. It still describes GATE-ICM and STOP-ICM-LOAD, but spec 004 replaces that part.
- Codex still runs the hook copies from before the Stop fix, spec 003, spec 004 and the worktree fix. The owner must install them again and approve them in `/hooks`.

## Next actions
1. The owner installs the Codex hooks again: `python -I -B -X utf8 scripts/codex_hooks.py install`. Then the owner approves them in `/hooks`.
2. The owner answers FR-012 of spec 002: can an agent create `PROGRESS.md` before it loads `icm-architect`? The hook now refuses it, because the constitution has no exemption.
3. Update spec 002 to constitution 5. Then do `/speckit-plan`. In that phase, find how Antigravity loads a skill.
4. Spec 002 is the next change to the hook code.
5. After the hook code changes, correct the text about "session start". It is in the `### Code` part of the global rules and in the hook guides.
6. From 2027-01-03, run `python -X utf8 scripts/hook_audit.py 7`. Make sure that the data is complete. Then read the reminders of each rule. Remove a rule if more than half of its reminders are wrong.

Known audit entries from 2026-12-27: EARLY 12, UNREAD 1 (`codex-hook-test`), NOBASE 1.
Sample projects, not committed, are next to this repo: `../hook-sample`, `../hook-sample-agy`, `../hook-sample-codex-a`, `../hook-sample-codex-b`.
