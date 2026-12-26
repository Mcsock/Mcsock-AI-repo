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
- Researched rule adherence: `_shared/rule-adherence.md`. No rule or hook changed; not committed.
- 2026-12-26: rule hooks built in `scripts/rule_hooks.py` (doc `_shared/rule-hooks.md`). Owner's decision: every code task needs research, `karpathy-guidelines` and `ponytail`; `graphify` only in large projects (300+ code files); Spec Kit only when already in use. The three rule files say the same and `ponytail` joined the core skills (15). Verified: 26 hook tests, 30 doctor tests, ICM check. Seven fresh Claude Code 2.1.358 sessions on made-up coding tasks (small, 322-file, Spec Kit): the first three exposed two faults, both fixed (a denied call counted as done; files written twice because the steps were announced only on refusal). In the last four, all tasks finished and three had no refusal. Installed in the live `settings.json` and rules synced on 2026-12-26 (0 differences); a fresh session with the live settings ran the hooks. Seven more sessions on the live hooks (Opus and Haiku) all behaved; one fix: the comment refusal now says comments the user asked for pass on resend. Open: with a "do nothing else" prompt the agent stops at the refusal.
