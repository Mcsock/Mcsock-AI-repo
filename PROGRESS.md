# Progress

This file tells the current state of the work. Replace old text. Do not add a history. The history to 2026-12-27 is in Git: `git show 918ac10bb:PROGRESS.md`.

## Verified
- The lean hook set (17 codes, constitution 4.0.0) is installed for Claude Code, Codex and Antigravity. The owner approved the six Codex hooks.
- Each working folder has a `CONTEXT.md`. `check-icm.ps1` finds zero broken links.
- Our documents obey ASD-STE100. `check-icm.ps1` runs the linter of the `asd-ste100` skill on them.

## Open uncertainties
- No test on a second computer. CLIs, MCP servers and Antigravity plugins need a manual installation there.
- No test of the REA 7.0.0 migration. No byte comparison of the vendored repos with upstream.
- No test with the real `agy` of `/gemini:rescue` through its subagent, the Gemini adversarial review or the Gemini review gate.
- No test of the Gemini plugin on macOS or Linux.
- Codex hooks: subagents, compaction and the desktop app were not seen in a real session.
- Antigravity hooks: a passed test, a run that Claude started and the Antigravity app were not seen in a real session.

## Known defects
- Claude Code: a very long word after `cat "$f"` can stop the research check by timeout. Then the edit passes.
- A failed log write shows no message. The audit does not find each missing Stop or SessionStart.
- The hooks do not read `CODEX_HOME` or `CLAUDE_CONFIG_DIR`.
- The [constitution](.specify/memory/constitution.md) has six codes without a hook: START-NAMED, GATE-SKILL, GATE-ICM, GATE-NAMED, STOP-ICM-LOAD, STOP-NAMED. Thus no hook makes an agent load `icm-architect`.
- The full hook doctor shows three failures of `test_every_code_has_a_test`, one for each agent. They stay until the six codes have hooks and tests.
- The hooks do not make an agent load `asd-ste100`. Only the linter finds an incorrect document.
- The linter does not find a document in another language, because it reads only English patterns.
- START-SKILL must apply only to subagents. The hook code still applies it to the main session.
- [Spec 002](specs/002-load-named-skills/spec.md) does not include GATE-SKILL or the new START-SKILL.

## Next actions
1. The owner answers FR-012 of spec 002: can an agent create `PROGRESS.md` before it loads `icm-architect`?
2. Update spec 002 to constitution 5. Then do `/speckit-plan`. In that phase, find how Antigravity loads a skill.
3. The owner froze `claude_hooks.py`. Spec 002 is the first change after that.
4. After the hook code changes, correct the text about "session start". It is in the `### Code` part of the global rules and in the hook guides.
5. From 2027-01-03, run `python -X utf8 scripts/hook_audit.py 7`. Make sure that the data is complete. Then read the reminders of each rule. Remove a rule if more than half of its reminders are wrong.

Known audit entries from 2026-12-27: EARLY 12, UNREAD 1 (`codex-hook-test`), NOBASE 1.
Sample projects, not committed, are next to this repo: `../hook-sample`, `../hook-sample-agy`, `../hook-sample-codex-a`, `../hook-sample-codex-b`.
