---
title: Gemini collab
type: guide
description: Install and use Gemini from Claude Code through the official Antigravity CLI.
---

# Claude Code with Gemini

## Inputs
- Reference: [README of the plugin](gemini-plugin-cc/README.md) for permissions and the differences from the Codex plugin.
- Reference: [Antigravity CLI](https://antigravity.google/docs/cli/install), [headless mode](https://antigravity.google/docs/cli/headless).

The `gemini` plugin comes from [openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc) 1.0.6. It runs only the original `agy` from Google.

## Install

You need Node.js 18.18 or later and a Google account that can use Antigravity.

1. Install `agy` from the Google page. Open a new terminal, run `agy` and sign in.
2. Install the plugin in Claude Code. Replace `<MCSOCK_REPO>` with the path of this repo:

```text
/plugin marketplace add <MCSOCK_REPO>/anti-claudex/gemini-plugin-cc
/plugin install gemini@local-gemini
/reload-plugins
/gemini:setup
```

Claude Code reads the plugin from this folder. If you move the repo, add the marketplace again. Agent Doctor does not install `agy` or the plugin.

## Use

| Command | Result |
|---|---|
| `/gemini:review [--base main] [--background]` | Read-only review of the changes |
| `/gemini:adversarial-review <focus>` | Read-only review that questions the design |
| `/gemini:rescue [--model ...] [--effort ...] <task>` | Gemini finds an error or changes code. By default, it can edit files |
| `/gemini:status`, `/gemini:result`, `/gemini:cancel` | Show the state, get the result or cancel a background task |

`agy models` shows the model names.

## Notes

- Gemini edits files only in the project and in the Temp folder. It runs commands in a sandbox without network. Claude installs packages and downloads files.
- `agy` stops the full run if a permission is missing. The plugin reports the error and keeps the edits.
- The [agy hooks](../_shared/agy-hooks.md) also run when the plugin starts `agy`.
- Google permits other tools to run the original `agy`. Google does not permit the use of its token in other software or as a proxy.

## Check
`/gemini:setup` reports that it is ready. To run the tests, use `npm test` in `gemini-plugin-cc/`.
