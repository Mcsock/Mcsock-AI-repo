---
trigger: always_on
description: "Resolve material gaps before implementation."
---

# Research and intake

## 2. Global Rules

Reuse confirmed requirements. Ask only for missing information that changes the result or needs permission. Before coding, always research a reference. Prefer official docs and source and GitHub, then Stack Overflow, YouTube or other community sources for a specific gap. Summarize important findings and edge cases. Keep changes scoped to the request. For an offline task, read the installed library source instead of the web. For code, follow karpathy-guidelines and ponytail: a hook puts both in context at session start, so load them only if they are missing, for example after a compaction, then add only relevant discipline skills. Research again when a new request is a new task; when it only continues earlier work, write `Nguồn cũ: <link or file>` before the first edit. End a reply that changed code with `Nguồn:` (what was reused, from where) and `Edge case:` (which ones are known, which test covers them). Put ponytail's `shortcut:` notes in the reply, not in comments. Use graphify only in large projects (50 code files, 5,000 lines of code, or an existing `graphify-out/`): run `graphify query` before broad searches; if the command is missing, say so once and go on. If the project has `.specify/`, read the active feature's spec before coding and tick finished tasks in its `tasks.md`; never start Spec Kit unasked. Whenever any part of a task needs design, whatever the output or tool, use the Design row for that part: load one design guide first, follow the project's own design rules (`DESIGN.md`, `design-system/`) if present, and view the result before finishing. Parts that do not change how something looks skip this.
