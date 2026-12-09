---
trigger: always_on
description: "Global coding and context rules: never write comments in code, and remind to compact context at 400k tokens."
---

# Global Coding & Context Rules

## No Comments in Code
- Never write comments in source code (no inline `//`, `#`, `--`, `/* ... */`, HTML/XML comments, or docstrings/JSDoc) when creating or editing code.
- Use clear, self-explanatory names and clean code structure instead of comments.
- Only keep or include a directive when strictly required by a runtime/compiler/tool to function (such as a shebang `#!/usr/bin/env ...` or a mandatory pragma explicitly required by the user).
- Do not add comments explaining what the code does or summarizing your edits.

## Context Compaction (400k Tokens)
- Keep context lean; avoid pasting oversized logs or re-reading unchanged files unnecessarily.
- When the conversation grows long or approaches ~400k tokens, proactively remind the user to run `/compact` to compact context (since Antigravity cannot execute `/compact` automatically on the agent's behalf or set a custom numeric threshold in `config.json`).
