---
trigger: always_on
description: "Resolve material gaps before implementation."
---

# Research and intake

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
- Obey `karpathy-guidelines` and `ponytail` for all code. Read all of each `SKILL.md` before the first code edit. A hook refuses the edit until then. Do this also in a subagent, and again after compaction.
- A session without code edits does not need these two skills.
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
