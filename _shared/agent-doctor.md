# Agent Doctor

Run from the repo root on Windows with PowerShell 7, Git and Python 3.12 or later on PATH. No extra Python packages are needed.

| Command | Use |
|---|---|
| `./scripts/agent-doctor.ps1 -Check` | Check routing, ICM, local HEAD, installed files, CLI paths and Codex settings. |
| `./scripts/agent-doctor.ps1 -Check -Online` | Also compare the current commit with the same branch on origin. This does not fetch or push. |
| `./scripts/agent-doctor.ps1 -DryRun` | List source files that differ, copy counts and any protected destinations. |
| `./scripts/agent-doctor.ps1 -Sync` | Apply a reviewed checkout to installed profiles. Back up changes first and verify writes. |
| `./scripts/agent-doctor.ps1 -Rollback` | Restore the most recent pending backup in this profile. Each successful invocation consumes one backup. |
| `./scripts/agent-doctor.ps1 -Benchmark` | Run offline regression tests, including seven routing examples and an isolated sync cycle. Reports elapsed time for the tests. |

## Routine update

1. Review the checkout and [registry](../personal-config/skills.json). After pulling, run the check. The [upstream importer](../scripts/sync-upstream.ps1) also runs it after a successful update. Review added, removed and renamed files before committing. The inventory uses tracked paths and reads their working tree contents.
2. Preview, then sync once. Avoid simultaneous updates from different shells. Recheck and open a new agent session for changed startup rules. No action here changes tool binaries, plugin activation, MCP credentials, permissions or the current model.
3. A check exits 2 for managed differences, 1 for errors and 0 for parity. CLI, config and remote warnings are advisory. CLI file presence does not prove the command works. Check local help when a package version differs. The benchmark tests rules and deployment mechanics. It does not measure model answer quality.

## Coverage and recovery

- The registry supplies the 14 core skills and five packs to the doctor and the budget organizer. A null source means external management. Only installed skill folders are targeted under Codex, shared agents, Claude and Antigravity. Files for global rules are included for existing profiles. Existing vault placement is retained. Plugin caches and unrelated folders stay untouched.
- Claude Code uses four documents from the installed REA 7.0.0 package when its version matches the repo and the registry pins. The package checks these files byte for byte. A hash mismatch blocks deployment. Other profiles retain the vendored sources. Recheck the pin when updating REA.
- Compare SHA-256 after normalizing CRLF for text. A different existing file must match an earlier Git blob at the same source path or a verified package digest in the registry. Unknown content blocks the entire sync. Review and merge local edits before retrying. No force option. Extra local files are retained, including stale upstream files.
- Backups stay in `~/.local/state/mcsock-agent/<id>/`. Keep the checkout that created the backup available. The journal records relative destinations and hashes. Rollback checks content first, refuses edited files, restores prior bytes and removes files created by the sync. It may leave empty directories. After interruption, run rollback before another sync. Preserve the backup and resolve conflicting edits separately.
- For a disposable profile, pass `-HomeDir` pointing at an existing folder. Run the [regression suite](../scripts/test_agent_doctor.py) before changing the deployment code. The legacy personal-config Apply command bypasses these protections.
