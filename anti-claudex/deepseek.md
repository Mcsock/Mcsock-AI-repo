---
title: DeepSeek Harness
type: guide
description: Give DeepSeek Harness (dsh) the global rules, skills and hooks of Claude Code.
---

# DeepSeek Harness with the Claude Code setup

## Inputs
- Reference: [global rules](../personal-config/claude/CLAUDE.md), [hook rules](../_shared/rule-hooks.md), [adapter](../scripts/dsh_hooks.py).

DeepSeek Harness is a separate lead agent. Claude Code does not give work to it. It uses the same rules, skills and hooks as Claude Code.

Tested on 2026-12-30 with `dsh` 0.4.0-rc.1 on Windows.

## Install

1. Copy `~/.claude/CLAUDE.md` to `~/.dsh/AGENTS.md`. Copy it again after each change.
2. Install the hooks bridge. Use the same version as your `dsh`. The command needs `pnpm`.

```powershell
dsh plugin --profile web add @deepseek-ai/dsh-hooks-claude-code@0.4.0-rc.1 @deepseek-ai/dsh-hook-protocol@0.4.0-rc.1
```

3. Write the hook config. This command makes `~/.dsh/mcsock-hooks.json`.

```powershell
python -I scripts/dsh_hooks.py install
```

4. Add these rows to `~/.dsh/profiles/web/cordis.patch.yml`. Replace `<USERPROFILE>` with your home folder.

```yaml
- id: skill-filesystem
  disabled: false
  config:
    includeDefaultRoots: false
    customSkillDirs:
      - <USERPROFILE>/.claude/skills
- insert:
    - id: hooks-claude-code
      name: "@deepseek-ai/dsh-hooks-claude-code"
      config:
        configPath: <USERPROFILE>/.dsh/mcsock-hooks.json
```

5. Start `dsh web` from `~/.local/state/mcsock-agent`. Make this folder first if it is missing.

```powershell
Set-Location "$env:USERPROFILE\.local\state\mcsock-agent"; dsh web
```

## Behavior

- The harness runs each hook in its sandbox. The folder where `dsh web` starts is the folder that the hook can write to.
- If you start `dsh web` from your home folder, the sandbox cannot start. The hooks then fail open and show no message.
- The adapter keeps its records in `~/.local/state/mcsock-agent/dsh`.
- The hooks cannot read the replies of the model. A `Nguồn cũ:` line does not count, and no hook examines the closing lines of a reply.
- The bridge does not use the `args` field of a hook. Thus the hook config has one command string.
- A new version of `dsh` can change tool names. Run the check after each update.

## Delete session button

The [dsh-session-delete](dsh-session-delete/index.js) plugin adds **Delete session** to the menu of a session. Install it from the root of this repo:

```powershell
dsh plugin --profile web add "$PWD\anti-claudex\dsh-session-delete"
```

Then start `dsh web` again.

- The button asks for confirmation. A deletion also deletes the subagent sessions, and you cannot undo it.
- The plugin uses the delete function of the harness. The harness keeps each open session in memory, so the plugin also releases it first.
- The plugin wraps two internal functions of `dsh`. Test the button after each update of `dsh`.
- The profile holds a link to this folder. Do not move the folder.

Test: `node --test anti-claudex/dsh-session-delete/test.mjs`.

## Jailbreak button

This plugin is for the DeepSeek Harness Uncensored desktop app, not for `dsh`. The [dshu-jailbreak-toggle](dshu-jailbreak-toggle/index.js) plugin puts a **Jailbreak on/off** button below the chat box. Install it from the root of this repo:

```powershell
& "$env:LOCALAPPDATA\Programs\DeepSeek Harness Uncensored\resources\runtime\cli\bin\dsh-uncensored.cmd" plugin --profile desktop add "$PWD\anti-claudex\dshu-jailbreak-toggle"
```

Then start the app again.

- A change applies from the next message. An old chat keeps its history.
- When the button is off, the automatic retry after a refusal also stops.
- The button replaces the spend pill below the chat box.
- The off state is the file `jailbreak-off` in `~/.dsh-uncensored`.
- The plugin finds the prompt sections by the `uncensored:` name prefix. Test the button after each update of the app.
- The profile holds a link to this folder. Do not move the folder.

Test: `node --test anti-claudex/dshu-jailbreak-toggle/test.mjs`.

## Check

1. Run `python -X utf8 scripts/test_dsh_hooks.py`.
2. In a new session, tell the model to write a code file without research. The hook must refuse the write.
3. Tell the model to do the steps that the message gives. The hook must accept the write.
