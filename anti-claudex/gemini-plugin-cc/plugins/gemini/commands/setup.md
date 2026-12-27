---
description: Check whether the local Antigravity CLI is ready and optionally toggle the stop-time review gate
argument-hint: '[--enable-review-gate|--disable-review-gate]'
allowed-tools: Bash(node:*)
---

Run:

```bash
node "${CLAUDE_PLUGIN_ROOT}/scripts/gemini-companion.mjs" setup --json $ARGUMENTS
```

Output rules:
- Present the final setup output to the user.
- If `agy` is missing, give the user the install link from `nextSteps`. Do not install it yourself.
- If `agy` is installed but not signed in, tell the user to run `agy` in a terminal and sign in themselves. Never sign in, read tokens, or switch accounts for them.
