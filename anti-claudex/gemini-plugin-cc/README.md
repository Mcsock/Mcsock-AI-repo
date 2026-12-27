# Gemini plugin for Claude Code

A local port of OpenAI's [Codex plugin](https://github.com/openai/codex-plugin-cc) 1.0.6 that calls Gemini through Google's official Antigravity CLI (`agy`).

It only starts the unmodified `agy` program. It never reads tokens, proxies a model, switches accounts or uses `--dangerously-skip-permissions`. You sign in to `agy` yourself.

## Install

Install `agy` from [Google's page](https://antigravity.google/docs/cli/install), run `agy` once to sign in, then add this folder in Claude Code:

```
/plugin marketplace add <path to this folder>
/plugin install gemini@local-gemini
/reload-plugins
/gemini:setup
```

## Commands

### `/gemini:review`

Read-only review of uncommitted changes, or of a branch with `--base <ref>`. Supports `--wait` and `--background`.

### `/gemini:adversarial-review`

Challenges the design. It uses the same review target selection as `/gemini:review` and accepts focus text:

```
/gemini:adversarial-review --base main challenge whether this was the right caching and retry design
```

### `/gemini:rescue`

Hands a task to Gemini through the `gemini:gemini-rescue` subagent. Use it to investigate, fix, or continue a previous Gemini task (`--resume`, `--fresh`). If you do not pass `--model` or `--effort`, Gemini chooses its own defaults.

```
/gemini:rescue --model gemini-4-neon --effort medium investigate the failing test
```

`agy models` lists the model names.

### `/gemini:status`

Shows running and recent jobs.

### `/gemini:result`

Shows a finished job's output and the `agy --conversation <id>` command that reopens it.

### `/gemini:cancel`

Stops a background job.

### `/gemini:setup`

Checks `agy` and the sign-in. The stop-time review gate is off by default:

```
/gemini:setup --enable-review-gate
/gemini:setup --disable-review-gate
```

The gate runs Gemini each time Claude stops, so it can use up quota quickly.

## What Gemini may do

| Run | Files | Commands | Network |
|---|---|---|---|
| Reviews, review gate, read-only tasks | Read only | Denied | Denied |
| `rescue` with edits | Edits in the workspace; Google also allows the system temp folder | In Google's sandbox | None in the sandbox |

If Gemini asks for anything more, `agy` ends the run because nobody can approve it. The plugin reports that as a failure and keeps the edits already made.

## Differences from the Codex plugin

- No `/codex:transfer` equivalent: `agy` cannot import a Claude session.
- `review` uses a prompt in this plugin, because `agy` has no counterpart to the Codex built-in reviewer.
- Gemini cannot run git in a review, so the plugin sends the diff. Above 512 KB or 200 files it sends the file list and Gemini reads the current files.
- Each task starts its own `agy` process; there is no shared background server.

Set `AGY_PATH` if `agy` is not on `PATH` or in its default folder. Run the tests with `npm test`.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
