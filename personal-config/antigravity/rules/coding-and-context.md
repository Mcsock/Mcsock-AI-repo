---
trigger: always_on
description: "No comments in code. Compact the context at 400k tokens."
---

# Coding & Context

- Do not write comments or docstrings in source code.
- Keep only the lines that the runtime or the compiler needs, for example a shebang. Keep a pragma if the user asked for it.
- Do not read very large logs. Do not read a file again if it did not change.
- When the context is near 400k tokens, tell the user to run `/compact`.
