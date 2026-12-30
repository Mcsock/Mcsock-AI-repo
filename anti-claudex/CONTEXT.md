---
title: anti-claudex
type: contract
description: Claude Code gives work to Codex and Gemini (Antigravity) and asks them for audits. DeepSeek Harness uses the same setup.
---

# anti-claudex: Antigravity + Claude Code + Codex

## Inputs
- Reference: [codex.md](codex.md) to give work to Codex, [gemini.md](gemini.md) to give work to Gemini, [deepseek.md](deepseek.md) to set up DeepSeek Harness. Open only the file that you need.

Claude Code is the lead agent. Codex and Gemini (through Antigravity CLI, `agy`) work in the same folder and send the result to Claude. Work goes in one direction only. Claude keeps the context and controls the work, because Claude has the largest usage limit. Codex and Gemini audit the work or do a task as a subagent.

| Direction | Command |
|---|---|
| Claude → Codex | `/codex:...`, the plugin from OpenAI |
| Claude → Gemini | `/gemini:...`, the plugin in [gemini-plugin-cc](gemini-plugin-cc/README.md) |
| Codex, Gemini → Claude, Codex ↔ Gemini | Not connected, on purpose. For more questions about a task, Claude uses `rescue --resume` |

## When to use a command

| Situation | Command |
|---|---|
| Small change | None. Claude does the check |
| Before a commit of an important change | `/codex:review` or `/gemini:review` |
| Work with a risk: sign-in, data, money, large design | `adversarial-review` from the two agents. Read first the errors that the two agents report |
| Claude cannot continue, or a task is separate | `/codex:rescue` or `/gemini:rescue` |

## General rules

- Do not let two agents edit the same file at the same time.
- If Codex or Gemini reports an error, Claude makes sure that it is real before a fix.
- Only the owner starts a review command. Keep the review gates of the two plugins off.
- Use only the official CLI with the sign-in of the owner. Do not use a proxy. Do not copy tokens. Do not change accounts.

## Check
`/codex:setup` and `/gemini:setup` report that they are ready.
