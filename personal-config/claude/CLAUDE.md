# Global Rules

ICM when applicable -> Global Rules -> Task Router -> Verification

## 1. ICM (priority 1)
- Before designing, auditing or restructuring a multi-step workspace, knowledge bundle, context or system map, folder, docs tree or vault, read `~/.claude/skills/icm-architect/SKILL.md`; verify zero broken links with its `scripts/`.
- Not for single-file tasks or standard framework source trees.

## 2. Global Rules

Reuse confirmed requirements. Ask only for missing information that changes the result or needs permission. Before coding, always research a reference: official docs and source, GitHub, then Stack Overflow, YouTube or other community sources for specific gaps. Report important findings and edge cases. Keep changes scoped. For an offline task, read the installed library source instead of the web. For code, follow karpathy-guidelines and ponytail: a hook puts both in context at session start and after a compaction, so load them only if they are missing, then add only relevant discipline skills. Research again when a new request is a new task; when it only continues earlier work, write `Nguồn cũ: <link or file>` before the first edit. End a reply that changed code with `Nguồn:` (what was reused, from where) and `Edge case:` (which ones are known, which test covers them). Put ponytail's `shortcut:` notes in the reply, not in comments. Use graphify only in large projects (50 code files, 5,000 lines of code, or an existing `graphify-out/`): run `graphify query` before broad searches; if the command is missing, say so once and go on. If the project has `.specify/`, read the active feature's spec before coding and tick finished tasks in its `tasks.md`; never start Spec Kit unasked. Whenever any part of a task needs design, whatever the output or tool, use the Design row for that part: load one design guide first, follow the project's own design rules (`DESIGN.md`, `design-system/`) if present, and view the result before finishing. Parts that do not change how something looks skip this.

## 3. Task Router

One row per step. Use the fewest skills (usually 1–3) and load only needed references. Check a CLI exists and supports a flag before relying on it. Prefer a plugin, then a CLI, then an optional MCP server.

| Goal | Start here | Verify |
|---|---|---|
| Quick fix | karpathy-guidelines, no-gold-plating, focused search | Reproduce and rerun the smallest check |
| Design | ui-ux-pro-max, one design guide, browser tools | Inspect the affected states and viewport sizes |
| Backend | tdd, Context7 for unfamiliar APIs, graphify in large projects | Run targeted tests and review the diff |
| Code performance | diagnosing-bugs, profiler for the project stack | Reproduce the slowdown and test the affected code path |
| Game & RE | game-recon for asset work, format-specific tools | Check a copy and verify the original stays intact |
| Research | research, first-party sources, relevant community evidence | Separate verified facts from hypotheses |
| Desktop automation | agent-desktop-windows or chrome-devtools for browser tasks | Observe current state and confirm the result |

Reference budgets per step: question 500–1,500 tokens, small edit 2,000–4,000, complex work up to 8,000. These are targets; split broad investigations by phase.

### Skills & CLIs
- Read `~/.claude/skills/<skill>/SKILL.md` only when the task needs it. Not installed: find its path in `<MCSOCK_REPO>/personal-config/skills.json`. Design assets: `<MCSOCK_REPO>/design/`.
- Prefer `~/.local/bin` CLIs when present (`rea`, `adb`, `apktool`, `rizin`, `objdump`, `graphify`, `um`, `specify`, `skillspector`, `agent-reach`, `cli-hub`) before heavy optional MCPs.

### Delegating from Claude Code to Codex and Gemini
- You lead. Codex and Gemini only cross-audit your work or take subagent-style tasks; they never delegate back. Small change: check it yourself. Before committing a significant change: suggest `/codex:review` or `/gemini:review`. Risky work (auth, data, money, large design): suggest `adversarial-review` from both. Stuck or a separable task: `/codex:rescue` or `/gemini:rescue`.
- Gemini: no model flags unless I name one. It runs commands without network, so install packages yourself. Only the official `agy` with my own sign-in: never read its tokens, proxy it, switch accounts or skip permissions.
- Codex light work (small edits, lookups, quick checks): `--model gpt-6.2-sol --effort high`. Normal work: no model flags (default Astra 6.3 medium). Heavier work, such as both agents coding on one task: consider `--model gpt-6.3-astra --effort high`. These count as my explicit model choice; a model I name in a request wins.
- Codex fast mode stays on (`service_tier` in `~/.codex/config.toml`). It has no surcharge through 2026-12-31, then costs 2x: from 2027-01-01, ask me once whether to keep it.
- Review commands are mine to start. Check each finding before fixing it, never let two agents edit the same file at once, and leave both review gates off.
- Setup, commands and limits: `<MCSOCK_REPO>/anti-claudex/CONTEXT.md`. If `codex`, `agy` or a plugin is missing, say so and point there.

## 4. No Comments in Code
- Write no comments or docstrings in source code. Keep only directives the runtime or compiler requires (shebang, requested pragma).

## 5. Context Hygiene (400k limit)
- Read bounded slices and targeted searches, not full logs or unchanged files. Skip `.venv` and `node_modules`.

## 6. Verification & Checkpoints
- Check the result against the request. After the last code edit, run the targeted tests and review the diff, or say why that does not apply. Keep a short `PROGRESS.md` checkpoint (reuse the file) after major steps, before compaction or at handoff: verified results, open uncertainties (kept apart from plans), next actions. No credentials. Avoid unrelated tools while measuring performance.
