# Progress

## 2026-12-26
- Reviewed nine Claude co-authored commits from `f204dab54` to `960ddc1f4`. Git fsck, 34 shelf folders, 111 tracked skill entries, 95 ICM links/inputs and 25 offline tests passed. Windows profile matched all 2,399 managed files. Graphify is 0.9.131 locally and 0.9.133 in the repo.
- Temporary profiles exposed missing Antigravity pack paths, an unexpanded MCP repo token and 809 sync targets after rollback versus 5 before installation. Simulated relocation protected three unedited rules.
- Next steps are migration and rollback tests, template fixes and clearer skill fallback routes. REA 7.0.0 migration and upstream byte parity remain unverified. No live sync ran.

## 2026-12-24
- Rules use `<MCSOCK_REPO>`; `agent-doctor.ps1 -Sync -Install` sets up a new home. Merged to `main`.
- Own Markdown files shortened to cut context use. Vendored files untouched.
- Open: CLIs and MCP servers are not installed; a protected Gemini file blocks `-Sync` on this machine; not tried on a second machine.
- Restored the ICM audit trigger and CLI names in the three rule files; `-Sync` applied, `-Check` 0 differences.
- Fixed four audit findings: rollback removes folders it created, unedited rules still sync after the repo moves, the Antigravity rule has a fallback for skills that are not installed, and the MCP JSON template expands `<MCSOCK_REPO>`. 30 offline tests and ICM check passed; rollback and move rechecked in temporary homes. No live sync ran.
- Restored guidance lost in the doc shortening: budgets are targets, uncertainties kept apart from plans, track skip rules, Agent Doctor safety notes. Added pack hints and the Codex fallback for skills that are not installed. Tests and ICM check passed; not synced to the live profile.
