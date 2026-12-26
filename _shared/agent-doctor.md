# Agent Doctor

Run from the repo root. Needs Windows PowerShell 5.1+, Git and Python 3.12+.

| `./scripts/agent-doctor.ps1` | Use |
|---|---|
| `-Check` (`-Online` also compares origin) | Audit rules, skills, CLI paths, Codex settings. Exit 0 same, 2 differs, 1 error |
| `-DryRun` | List differences and protected files |
| `-Sync` | Apply, with backup |
| `-Sync -Install` | Also create missing folders on a new profile, with the five Antigravity packs |
| `-Rollback` | Undo the latest backup |
| `-Probe` (`-Registry`, `-Online`) | Run the installed tools; compare with npm or public services |
| `-Benchmark` | Offline tests |

## Behavior
- Without `-Install`, only existing skill folders are updated. `<MCSOCK_REPO>` becomes the checkout path.
- A destination that matches no earlier repo version is protected and blocks the whole sync. Merge it by hand; there is no force option. Extra local files are kept.
- Backups: `~/.local/state/mcsock-agent/<id>/`. Keep the checkout that made them. After an interrupted sync, roll back first.
- Claude gets four REA 7.1.0 documents from the installed package when version and hashes match; a mismatch blocks.
- `-Probe` success covers only the probed operation, not devices, logins or running MCP servers. `-Online` contacts third-party services. Nothing is upgraded.
- Each `-Rollback` consumes one backup and removes the folders that sync created if they are still empty.
- `-Check` finding a CLI file does not prove it runs; use `-Probe`. `-Benchmark` tests deployment mechanics, not model quality.
- `sync-personal-config.ps1 -Mode Apply` bypasses these protections and replaces rule files.
- `-HomeDir <folder>` targets a disposable profile. Try deployment changes there first. Setting `USERPROFILE` does not redirect the script.
- A new Antigravity pack gets a `plugin.json` that is switched off. An existing `plugin.json` is kept.

## Reddit search
`-Sync` installs the [adapter](../personal-config/opencli/clis/reddit/search.js) when `~/.opencli` exists; it overrides OpenCLI's search command. Offline test: `node scripts/test_reddit_search.mjs`. After updates run `agent-reach check reddit`.
