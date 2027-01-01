---
title: Codex collab
type: guide
description: Install and use Codex from Claude Code with the official OpenAI plugin.
---

# Claude Code with Codex

## Inputs
- Reference: [Plugin openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc), [prices and Fast multiplier](https://learn.chatgpt.com/docs/pricing).
- Reference: [Model rules](../personal-config/claude/CLAUDE.md), [Codex config template](../personal-config/codex/config.template.toml).

Claude is the lead agent. Codex does a review or a task in the same folder. It uses the sign-in and the `config.toml` of Codex CLI.

## Install

You need Node.js 18.18 or later and a ChatGPT account or an OpenAI API key.

1. Install the CLI. The desktop app has its own `codex.exe`, but it is not in PATH. The plugin calls the command `codex`, thus you must install the CLI separately.

```powershell
npm install -g @openai/codex
codex login status
```

If you are not signed in, run `codex login`.

2. Install the plugin in Claude Code:

```text
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

3. Set the defaults at the top of `~/.codex/config.toml`. `default` means the Standard speed. `priority` means Fast. Do not delete the `service_tier` line, because Codex can then use the default speed of the model.

```toml
model = "gpt-6.3-astra"
model_reasoning_effort = "medium"
service_tier = "default"
```

Agent Doctor does not install the plugin. It does not replace a `config.toml` that exists.

## Select the model

| Work | Flag |
|---|---|
| Light: small edits, lookups, quick checks | `--model gpt-6.2-sol --effort high` |
| Normal | No flag. The default is Astra 6.3 medium |
| Heavy, for example two agents write code for one task | You can use `--model gpt-6.3-astra --effort high` |

Claude selects the level when it gives the task. Codex does not change the model for a heavier task. With the ChatGPT Business plan, Fast costs 2 times as much for the two models above. The owner set Fast to off on 2027-01-01.

## Use

| Command | Result |
|---|---|
| `/codex:review [--base main] [--background]` | Read-only review of the changes |
| `/codex:adversarial-review <focus>` | Read-only review that questions the design |
| `/codex:rescue [--model ...] [--effort ...] <task>` | Codex finds an error or changes code. By default, it can edit files. If you want only an analysis, write "do not edit files" |
| `/codex:status`, `/codex:result`, `/codex:cancel` | Show the state, get the result or cancel a background task |
| `/codex:transfer` | Move the Claude session to Codex |

The usual sequence:

1. Claude writes the code and runs the tests.
2. The owner runs `/codex:review --background` and then `/codex:result`.
3. Claude makes sure that each reported error is real. Then Claude fixes it.

If Claude cannot continue, use `/codex:rescue`.

## Notes

- The two agents use the same folder. Do not let them edit the same file at the same time.
- The review commands need a Git repo.
- The review gate (`/codex:setup --enable-review-gate`) can start a long Claude/Codex loop and use much of the usage limit. Keep it off, unless you look at the session all the time.
- Codex keeps its chats in `~/.codex/sessions`. Claude can read them if you ask. The text that Claude reads is sent to Claude.
- To move settings and chats from Claude to the Codex app, use **Settings > Import**.

## Check
`/codex:setup` reports that it is ready. Then `/codex:rescue --wait Do not read or edit files. Reply only CODEX_OK` returns `CODEX_OK`.
