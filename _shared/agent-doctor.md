---
title: Agent Doctor
type: guide
description: Check, sync, roll back and probe the installed rules and skills.
---

# Agent Doctor

## Inputs
- Reference: `../personal-config/skills.json`

Run it from the repo root. You need Windows PowerShell 5.1 or later, Git and Python 3.12 or later.

| `./scripts/agent-doctor.ps1` | Use |
|---|---|
| `-Check` | Compare rules, skills, CLI paths and Codex settings with the repo. Add `-Online` to compare with origin. Exit code: 0 same, 2 different, 1 error |
| `-DryRun` | Show the differences and the protected files |
| `-Sync` | Apply the changes and make a backup |
| `-Sync -Install` | Do a sync and also make the missing folders on a new profile, with the five Antigravity packs |
| `-Rollback` | Undo the latest backup |
| `-Probe` | Run the installed tools. Add `-Registry` or `-Online` to compare with npm or public services |
| `-Benchmark` | Run the offline tests |

## Behavior
Sync:
- Without `-Install`, the sync updates only skill folders that exist. It replaces `<MCSOCK_REPO>` with the path of the checkout.
- If an installed file is different from each earlier repo version, it is protected. One protected file stops the full sync. Merge that file by hand. There is no force option.
- The sync keeps other local files.
- `sync-personal-config.ps1 -Mode Apply` does not have these protections. It replaces the rule files, but it keeps the local rules.
- A new Antigravity pack gets a `plugin.json` that is off. The sync does not change a `plugin.json` that exists.
- Claude gets four REA 7.1.0 documents from the installed package. If the version or a hash is different, the sync stops.

Local rules:
- Some rules apply to only one computer. Put them at the end of the installed rule file, below the line `<!-- mcsock:local-rules -->`.
- The sync and `-Mode Apply` keep that line and all text below it. `-Mode Export` does not copy them to this repo.
- An edit above that line is still protected.

Backup:
- The backups are in `~/.local/state/mcsock-agent/<id>/`. Do not remove the checkout that made them.
- After an interrupted sync, do a rollback first.
- Each `-Rollback` uses one backup. It also removes the folders that the sync made, if they are empty.

Limits:
- `-Check` finds a CLI file but does not run it. To run it, use `-Probe`.
- `-Probe` tests only one operation of each tool. It does not test devices, logins or MCP servers that run. It does not upgrade a tool.
- `-Online` sends requests to third-party services.
- `-Benchmark` tests the sync. It does not test the quality of a model.
- To test a change, use `-HomeDir <folder>` with a temporary profile first. A different `USERPROFILE` does not change the target of the script.

## Reddit search
If `~/.opencli` exists, `-Sync` installs the [adapter](../personal-config/opencli/clis/reddit/search.js). The adapter replaces the search command of OpenCLI. To test it offline, run `node scripts/test_reddit_search.mjs`. After an update, run `agent-reach check reddit`.

## Check
`-Check` exits 0.
