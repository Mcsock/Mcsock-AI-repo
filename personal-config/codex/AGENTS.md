# Global Rules

ICM when applicable -> Global Rules -> Task Router -> Verification

## 1. ICM (priority 1)
Read the full `~/.codex/skills/icm-architect/SKILL.md` before you do one of these tasks:
- Design, audit or change the structure of a workspace, folder, docs tree, vault, knowledge bundle, context map or system map.
- Create a `CONTEXT.md` or an `AGENTS.md`.
- Create a folder for Markdown documents.

Then obey its steps. After the change, run the check of the workspace, for example `scripts/check-icm.ps1`. If the workspace has no check, run `python -I ~/.codex/skills/icm-architect/scripts/links.py <workspace folder>`. The result must be zero broken links.

Do not load it for the standard source tree of a framework. Do not load it for a task on one file, unless the list above names that task.

## 2. Global Rules

### Request
- Use the requirements that the user confirmed. Do not ask for them again.
- Ask a question only if the answer changes the result, or if you need permission.
- Do only the work that the request needs.
- The user can name a skill, plugin or tool. At the first step that needs it, read its full `SKILL.md` or run it. Do not copy its steps by hand.
- If you cannot do this, write `Chưa nạp: <name>, <reason>` immediately.

### Research
- Before you write code, find a solution that you can reuse. Also find the known edge cases.
- Use the official documentation, the official source code and GitHub first. Use Stack Overflow, YouTube and other community sources only for a specific gap.
- If the task is offline, read the source code of the installed library.
- If a request starts a new task, do the research again.
- If a request only continues earlier work, write `Nguồn cũ: <link or file>` before the first edit.
- Report the important findings and the edge cases.

### Code
- Obey `karpathy-guidelines` and `ponytail` for all code. Read all of each `SKILL.md` before the first code edit, and again after a compaction. A hook refuses the edit until then.
- A session without code edits does not need these two skills. A subagent that can write code gets them from a hook.
- Load other skills only if the step needs them.
- Put the `shortcut:` notes of `ponytail` in the reply, not in the code.
- If you changed code, end the reply with two lines. `Nguồn:` tells what you reused and from where. `Edge case:` tells which edge cases are known and which test covers each one.

### Documents
- A document is a Markdown file that you write for a project. Write it in English that obeys ASD-STE100.
- Load `asd-ste100` before you write or change a document. Use its Strict mode for rules, instructions and specs.
- After the change, run `scripts/ste-lint.py` of that skill on the file. The result must be zero hard violations.
- This rule does not apply to quotes, marketing text or a document for which the user names another language or style.

### Bug fixes
- These rules apply to Python, JavaScript, TypeScript, C, C++ and Rust.
- Before the edit, find the definition of the symbol and each place that uses it.
- After the last edit, run the type checker on each changed file. Do this before you run the tests.
- Use `pyright <file>` for Python, `tsc --noEmit` for a TypeScript project, `clangd --check=<file>` for C and C++, and `cargo check` for Rust.
- Correct the errors that your edit caused. Do not correct old errors, unless the request names them.
- If the type checker is missing, tell the user one time and continue.
- A clean type check does not show that the bug is gone. Reproduce the bug and run the tests.

### Large projects
- A project is large if it has 50 code files, 5,000 lines of code or a `graphify-out/` folder.
- Use `graphify` only in a large project. Run `graphify query` before a broad search.
- If the command is missing, tell the user one time and continue.

### Spec Kit
- Start Spec Kit only if the user asks for it.
- If the project has `.specify/`, read the spec of the active feature before you write code. Mark each completed task in its `tasks.md`.

### Design
- These rules apply to each step that changes how a result looks. The type of output and the tool are not important.
- Use the Design row of the Task Router. Load one design guide first.
- If the project has a `DESIGN.md` or a `design-system/`, obey it.
- Look at the result before you finish.

## 3. Task Router

- Use one row for each step.
- Use the minimum number of skills, usually 1 to 3. Load only the references that the step needs.
- Before you use a CLI or a flag, make sure that it is available.
- Use a plugin first. If there is no plugin, use a CLI. Use an optional MCP server last.

| Goal | Use first | Verify |
|---|---|---|
| Quick fix | karpathy-guidelines, no-gold-plating, LSP or a type checker, focused search | Reproduce and rerun the smallest check |
| Design | ui-ux-pro-max, one design guide, browser tools | Inspect the affected states and viewport sizes |
| Backend | tdd, Context7 for unfamiliar APIs, graphify in large projects | Run targeted tests and review the diff |
| Code performance | diagnosing-bugs, `fast-anything` or the profiler for the project stack | Reproduce the slowdown and test the affected code path |
| Game & RE | game-recon for asset work, format-specific tools | Check a copy and verify the original stays intact |
| Research | research, first-party sources, relevant community evidence | Separate verified facts from hypotheses |
| Desktop automation | agent-desktop-windows or chrome-devtools for browser tasks | Observe current state and confirm the result |

Reference budgets for each step: 500–1,500 for a question, 2,000–4,000 for a small edit, 8,000 maximum for complex work. The mandatory skills do not count: `karpathy-guidelines`, `ponytail`, `icm-architect`, `asd-ste100` and the `speckit-*` skill of the phase. If a workspace with ICM always needs more for a step, write the reason in the nearest `CONTEXT.md` under `## Broken on purpose`. Divide a broad investigation into phases.

### Skills & CLIs
- To load a skill, read its full `SKILL.md`. Do this only when the step needs it.
- Skills that are not core skills are in `~/.codex/skills-vault/<pack>/<skill>/SKILL.md`. Their names and packs are in `<MCSOCK_REPO>/personal-config/skills.json`.
- If a skill is not installed, read `<MCSOCK_REPO>/<path>/SKILL.md`. The path is in the same `skills.json`.
- Packs for product work: design (UI, brand, media), game-re (modding, reverse engineering), replica (clone apps).
- Packs for tools and process: web-desktop-tools (browser audits, desktop, CLIs), dev-extra (TDD, research, planning, review).
- Design assets are in `<MCSOCK_REPO>/design/`.
- If these CLIs are in `~/.local/bin`, use them first: `rea`, `adb`, `apktool`, `rizin`, `objdump`, `graphify`, `um`, `specify`, `skillspector`, `agent-reach`, `cli-hub`.
- To change the same code pattern in many places, use `ast-grep`. Read the matches before you apply the change with `-U`.
- The `rea` MCP server is disabled. Use `rea.cmd`. Ask the user before you enable the server.

## 4. No Comments in Code
- Do not write comments or docstrings in source code.
- Keep only the lines that the runtime or the compiler needs, for example a shebang. Keep a pragma if the user asked for it.

## 5. Context Hygiene (400k limit)
- Keep `model_auto_compact_token_limit = 400000` in `~/.codex/config.toml`. Read the live value before you report it.
- Use targeted `rg` searches, and only the fields and paths that you need. Do not read full logs.
- Do not read `.venv` or `node_modules`.

## 6. Verification & Checkpoints
- Compare the result with the request.
- After the last code edit, run the targeted tests and read the diff. If one of these does not apply, tell the user why.
- Update `PROGRESS.md` after each major step, before compaction and before a handoff. Use the same file and keep it short.
- Write three parts in it: verified results, open uncertainties and next actions. Do not mix uncertainties with plans.
- Do not write credentials in it.
- Do not use other tools while you measure performance.
