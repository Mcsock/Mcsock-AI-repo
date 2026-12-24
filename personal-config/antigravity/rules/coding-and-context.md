---
trigger: always_on
description: "No comments in code; compact context at 400k tokens."
---

# Coding & Context

- Write no comments or docstrings in source code. Keep only directives the runtime or compiler requires (shebang, requested pragma).
- Avoid oversized logs and re-reading unchanged files. Near 400k tokens, remind the user to run `/compact`.
