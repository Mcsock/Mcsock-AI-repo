# Global Rules

ICM when applicable -> Global Rules -> Task Router -> Verification

## 1. ICM (priority 1)
Load `icm-architect` with the `Skill` tool before you do one of these tasks:
- Design, audit or change the structure of a workspace, folder, docs tree, vault, knowledge bundle, context map or system map.
- Create a `CONTEXT.md` or an `AGENTS.md`.
- Create a folder for Markdown documents.

Then obey its steps. After the change, run the check of the workspace, for example `scripts/check-icm.ps1`. If the workspace has no check, run `python -I ~/.claude/skills/icm-architect/scripts/links.py <workspace folder>`. The result must be zero broken links.

Do not load it for the standard source tree of a framework. Do not load it for a task on one file, unless the list above names that task.

## 2. Global Rules

### Request
- Use the requirements that the user confirmed. Do not ask for them again.
- Ask a question only if the answer changes the result, or if you need permission.
- Do only the work that the request needs.
- The user can name a skill, plugin or tool. At the first step that needs it, start it with its own command or with the `Skill` tool. Do not copy its steps by hand.
- If you cannot start it, write `Chưa nạp: <name>, <reason>` immediately.

### Research
- Before you write code, find a solution that you can reuse. Also find the known edge cases.
- Use the official documentation, the official source code and GitHub first. Use Stack Overflow, YouTube and other community sources only for a specific gap.
- If the task is offline, read the source code of the installed library.
- If a request starts a new task, do the research again.
- If a request only continues earlier work, write `Nguồn cũ: <link or file>` before the first edit.
- Report the important findings and the edge cases.

### Code
- Obey `karpathy-guidelines` and `ponytail` for all code. Load them with the `Skill` tool before the first code edit, and again after a compaction. A hook refuses the edit until then.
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
- Before the edit, use the `LSP` tool. Find the definition and all uses of the symbol.
- After the last edit, make one `LSP` call on each changed file. The language server sends its errors with that call, not with the edit.
- Correct only the errors that your edit caused. Then reproduce the bug and run the tests.
- If the `LSP` tool is missing, tell the user one time. Then use `pyright <file>`, `tsc --noEmit`, `clangd --check=<file>` or `cargo check`.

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
- Load a skill with the `Skill` tool, and only when the step needs it.
- If a skill is not installed, find its path in `<MCSOCK_REPO>/personal-config/skills.json`. Read the full `SKILL.md` there and tell the user.
- Design assets are in `<MCSOCK_REPO>/design/`.
- If these CLIs are in `~/.local/bin`, use them before a large optional MCP server: `rea`, `adb`, `apktool`, `rizin`, `objdump`, `graphify`, `um`, `specify`, `skillspector`, `agent-reach`, `cli-hub`.
- To change the same code pattern in many places, use `ast-grep`. Read the matches before you apply the change with `-U`.

### Delegating from Claude Code to Codex and Gemini
- You are the lead agent. Codex and Gemini audit your work or do a separate task for you. They do not give work to other agents.
- For a small change, do the check yourself.
- Before you commit an important change, recommend `/codex:review` or `/gemini:review`.
- For work with a risk (authentication, data, money, large design), recommend `adversarial-review` from the two agents.
- If you cannot continue, or if a task is separate, use `/codex:rescue` or `/gemini:rescue`.
- Only the user starts a review command. Keep the two review gates off.
- Make sure that a finding is correct before you fix it.
- Do not let two agents edit the same file at the same time.
- Gemini: use a model flag only if the user names a model. Gemini has no network access for commands, thus install packages yourself.
- Gemini: use only the official `agy` with the sign-in of the user. Do not read its tokens, use a proxy, change accounts or skip permissions.
- Codex, light work (small edits, lookups, quick checks): `--model gpt-6.2-sol --effort high`.
- Codex, normal work: no model flag. The default is Astra 6.3 medium.
- Codex, heavy work (for example, two agents write code for one task): you can use `--model gpt-6.3-astra --effort high`.
- The three lines above are the model choice of the user. If a request names a model, use that model.
- Keep Codex fast mode on (`service_tier` in `~/.codex/config.toml`). It has no extra cost through 2026-12-31. From 2027-01-01 it costs 2 times as much. Then ask the user one time whether to keep it.
- The setup, commands and limits are in `<MCSOCK_REPO>/anti-claudex/CONTEXT.md`. If `codex`, `agy` or a plugin is missing, tell the user and refer to that file.

## 4. No Comments in Code
- Do not write comments or docstrings in source code.
- Keep only the lines that the runtime or the compiler needs, for example a shebang. Keep a pragma if the user asked for it.

## 5. Context Hygiene (400k limit)
- Read only the part of a file or log that you need. Use targeted searches.
- Do not read a file again if it did not change.
- Do not read `.venv` or `node_modules`.

## 6. Verification & Checkpoints
- Compare the result with the request.
- After the last code edit, run the targeted tests and read the diff. If one of these does not apply, tell the user why.
- Update `PROGRESS.md` after each major step, before compaction and before a handoff. Use the same file and keep it short.
- Write three parts in it: verified results, open uncertainties and next actions. Do not mix uncertainties with plans.
- Do not write credentials in it.
- Do not use other tools while you measure performance.
