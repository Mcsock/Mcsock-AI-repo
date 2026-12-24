# Progress

## 2026-12-24 - Claude rule paths and skills

- Branch `fix/rule-paths`. The repo part of this change is committed there; upstream sync changes in the working tree are not.
- Fixed `Downloads/code` to `Downloads/coding` in `personal-config/claude/CLAUDE.md` and `~/.claude/CLAUDE.md`.
- Copied 18 skills (14 core, `ui-ux-pro-max`, `tdd`, `research`, `game-recon`) into `~/.claude/skills`; 152 files, 0 mismatches.
- Open: the installed `~/.codex/AGENTS.md` and Antigravity routing rule on this machine still hold the old path until the next sync.
- Open: most CLIs listed in the rules are not in `~/.local/bin`; one protected file blocks `agent-doctor.ps1 -Sync`.

## 2026-12-24 - Portable install

- Rule templates use `<MCSOCK_REPO>`; `agent-doctor.ps1 -Sync -Install` sets up a new home. 25 tests pass; a throwaway home got 806 files with 0 differences on recheck.
- Committed with the upstream sync on `fix/rule-paths` and pushed; `main` is untouched. Upstream files matched by nested `.gitignore` files are force-added, so a later sync needs `git add -f` for new ones.
- Not covered: CLI tools in `~/.local/bin`, MCP servers, a clone on a second machine.

## 2026-12-24 - Docs check and merge

- Corrected the Python and PowerShell requirements, the `tdd` copy path, the `-Install` docs and the skill inventory in the repo's own Markdown files. Vendored files were not edited.
- Merged `fix/rule-paths` into `main`.

## 2026-12-24 - Agent guidance check

- README gained quick-install and skill-lookup sections; rules now point to `personal-config/skills.json` for skills that are not installed; Figma key moved to an environment variable.
- CLI names were checked against vendored source only, not run.
