# Agent Doctor

Run from the repo root on Windows with Windows PowerShell 5.1 or later, Git and Python 3.12 or later on PATH. No extra Python packages are needed.

| Command | Use |
|---|---|
| `./scripts/agent-doctor.ps1 -Check` | Check routing, ICM, local HEAD, installed files, CLI paths and Codex settings. |
| `./scripts/agent-doctor.ps1 -Check -Online` | Also compare the current commit with the same branch on origin. This does not fetch or push. |
| `./scripts/agent-doctor.ps1 -DryRun` | List source files that differ, copy counts and any protected destinations. |
| `./scripts/agent-doctor.ps1 -Sync` | Apply a reviewed checkout to installed profiles. Back up changes first and verify writes. |
| `./scripts/agent-doctor.ps1 -Sync -Install` | Also create the missing rule and skill folders, for a new profile. Preview with `-DryRun -Install`. See [New Machine](agent-install.md#0-new-machine). |
| `./scripts/agent-doctor.ps1 -Rollback` | Restore the most recent pending backup in this profile. Each successful invocation consumes one backup. |
| `./scripts/agent-doctor.ps1 -Benchmark` | Run offline regression tests, including seven routing examples and an isolated sync cycle. Reports elapsed time for the tests. |

## Runtime checks

Use `./scripts/agent-doctor.ps1 -Probe` from the installed Windows profile. It runs 22 checks using [the local probe definitions](../scripts/probe_tools.py). Use `-Check` for a file and configuration audit without launching the installed tools.

- The basic commands check startup, output and the version where a matching manifest exists. The other checks use temporary inputs to exercise Graphify symbol lookup, Spec Kit readiness, SkillSpector scanning without an LLM, Agent Reach channel discovery, Auto Ontology tool registration in memory, Agent Desktop directory permissions, Design.md lint and CSS export, and offline UI UX Pro Max installation.
- A successful probe covers only its stated operation. It does not prove a connected Android device, an authenticated Figma session, a live Auto Ontology deployment or the state of an already running MCP process. Some CLIs make their own update checks.
- By default, 13 version checks use files in the checkout. UI Pro uses `skills/ui-ux-pro-max/skill.json` because the CLI package version changes during publication. The other nine commands check behavior or startup, including two aliases for packages already covered.
- Run `./scripts/agent-doctor.ps1 -Probe -Registry` to compare six installed packages against the public npm `latest` tag. The output also shows the checkout version and file. The six packages are `ui-ux-pro-max-cli`, `chrome-devtools-mcp`, `ctx7`, `@google/design.md`, `agent-desktop` and `rea-agents`. A registry timeout or invalid reply produces a warning with the local comparison. The seven remaining version checks keep their checkout sources. An unrelated PyPI project uses the same name as Agent Reach.
- Use `-Probe -Online` for the npm comparisons and the public Agent Reach checks for GitHub, web, YouTube, Bilibili and V2EX. These can contact third-party services and update Agent Reach's own status. A failed sample video is retried with a current public result. A missing login, a fallback backend or a version difference is reported as a warning. A blocked service, timeout, invalid result or failed probe gives a nonzero exit code.
- Compare installed versions before updating. Keep newer local versions when intentional. Run the target version on fixtures first, then repeat the probe after installing. The doctor does not install upgrades.
- For template recovery, use a disposable profile first. `./scripts/sync-personal-config.ps1 -Mode Apply -IncludeTemplates -HomeDir <test-folder>` expands Windows path separators according to the template and preserves existing config files by writing adjacent `.from-repo` files. Apply still replaces rule files, so use a fresh folder.

## Reddit search

Agent Doctor syncs the [Reddit search adapter](../personal-config/opencli/clis/reddit/search.js) to `~/.opencli/clis/reddit/search.js` when `~/.opencli` exists. Initialize OpenCLI before running `-DryRun` and `-Sync`. Only the search command is overridden. The adapter reads visible result cards in order and stops on access restrictions. A result may contain just a preview. Use `agent-reach reddit read <post-id> --backend opencli` for the full post.

Tested with OpenCLI 2.1.0 and Agent Reach 1.6.2. Run `node scripts/test_reddit_search.mjs` for the offline checks, also included in `-Benchmark` when Node.js is available. With Reddit enabled, run `agent-reach check reddit` to verify search and subreddit listings after updates. Recheck the override when upgrading OpenCLI because it takes precedence over the packaged search command. Login data stays outside the repo.

## Routine update

1. Review the checkout and [registry](../personal-config/skills.json). After pulling, run the check. The [upstream importer](../scripts/sync-upstream.ps1) also runs it after a successful update. Review added, removed and renamed files before committing. The inventory uses tracked paths and reads their working tree contents.
2. Preview, then sync once. Avoid simultaneous updates from different shells. Recheck and open a new agent session for changed startup rules. No action here changes tool binaries, plugin activation, MCP credentials, permissions or the current model.
3. A check exits 2 for managed differences, 1 for errors and 0 for parity. CLI, config and remote warnings are advisory. CLI file presence does not prove the command works. Check local help when a package version differs. The benchmark tests rules and deployment mechanics. It does not measure model answer quality.

## Coverage and recovery

- The registry supplies the 14 core skills and five packs to the doctor and the budget organizer. A null source means external management. Without `-Install`, only installed skill folders are targeted under Codex, shared agents, Claude and Antigravity. `<MCSOCK_REPO>` in the rule templates is replaced with the checkout path on install. Files for global rules are included for existing profiles. Existing vault placement is retained. Plugin caches and unrelated folders stay untouched.
- Claude Code uses four documents from the installed REA 7.1.0 package when its version matches the repo and the registry pins. The package checks these files byte for byte. A hash mismatch blocks deployment. Other profiles retain the vendored sources. Recheck the pin when updating REA.
- Compare SHA-256 after normalizing CRLF for text. A different existing file must match an earlier Git blob at the same source path or a verified package digest in the registry. Unknown content blocks the entire sync. Review and merge local edits before retrying. No force option. Extra local files are retained, including stale upstream files.
- Backups stay in `~/.local/state/mcsock-agent/<id>/`. Keep the checkout that created the backup available. The journal records relative destinations and hashes. Rollback checks content first, refuses edited files, restores prior bytes and removes files created by the sync. It may leave empty directories. After interruption, run rollback before another sync. Preserve the backup and resolve conflicting edits separately.
- For a disposable profile, pass `-HomeDir` pointing at an existing folder. Run the [regression suite](../scripts/test_agent_doctor.py) before changing the deployment code. The legacy personal-config Apply command bypasses these protections.
