---
title: Install and upstream sync
type: guide
description: New machine setup, per-project copy and upstream sync.
---

# Install and sync

## Inputs
- Reference: `../personal-config/CONTEXT.md`

## New Machine
You need Git, Python 3.12 or later and Windows PowerShell 5.1 or later. Start each agent one time. This makes `~/.claude`, `~/.codex` or `~/.gemini/config`. You can put the repo in any folder.

```powershell
git clone https://github.com/Mcsock/Mcsock-AI-repo.git
Set-Location Mcsock-AI-repo
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -DryRun -Install
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -Sync -Install
```

This installs:
- The global rules and the core skills.
- The Codex vault.
- The five Antigravity packs in `~/.gemini/config/plugins/pack-*`. They are off until you enable them.
- The pack skills that the Claude rules name.

This does not install CLI tools or MCP servers. `-Check` shows which ones are missing. If you move the repo, run `-Sync` again.

If you moved the config folder of an agent, set `CLAUDE_CONFIG_DIR` or `CODEX_HOME` before you install its hooks. The hooks use that folder. Agent Doctor and `sync-personal-config.ps1` use only the usual folders. Then copy the rules and the skills by hand.

## Optional
- Codex hooks: run `python -I -B -X utf8 scripts/codex_hooks.py install`. Then the owner approves all six entries in `/hooks`. Codex does not run a hook that is not approved. Thus approve them again after each installation. To check or remove them, read [Codex hooks](codex-hooks.md).
- Antigravity CLI hooks: run `python -I scripts/agy_hooks.py install`. They need no approval. Read [Antigravity hooks](agy-hooks.md).
- Claude Code hooks: run `python scripts/claude_hooks.py install`. Then start a new chat. If an update changes the tools or events that the hooks use, run it again. Read [rule-hooks.md](rule-hooks.md).
- Agent Doctor does not install or check the hooks.
- To use Codex or Gemini from Claude Code, install the CLIs and plugins. Read [anti-claudex](../anti-claudex/CONTEXT.md). Agent Doctor does not install them.
- Code tools: read [Code tools](#code-tools).
- For large projects, run `uv tool install graphifyy`. If it is missing, the hook only tells you.
- To upgrade `graphifyy` after a `uv` installation, run `uv tool upgrade graphifyy`. After a `pip` installation, run `py -m pip install --user --upgrade graphifyy`.
- To make the Antigravity, Codex and `~/.agents` installations smaller, run `scripts/optimize-agent-budget.ps1 -DryRun`. Read the result. Then run it without `-DryRun`.
- For the config templates, run `scripts/sync-personal-config.ps1 -Mode Apply -IncludeTemplates -DryRun`. Read the result. Then run it without `-DryRun`. `-Mode Apply` replaces the rule files, but it keeps the local rules.
- For one project only, copy the skill folder to its `.claude/skills/` or `.agents/skills/`.

## Code tools
The rules for bug fixes use these tools. Agent Doctor does not install or check them.

```powershell
npm install -g pyright typescript-language-server typescript@6 @ast-grep/cli @el4cteo/fast-anything
winget install --id LLVM.clangd --exact --scope user
winget install --id Rustlang.Rustup --exact --override "-y --profile minimal --default-toolchain stable-x86_64-pc-windows-msvc -c rustfmt -c clippy -c rust-analyzer -c rust-src"
```

- Keep `typescript` at version 6. Version 7 has no `tsserver.js`, and `typescript-language-server` needs that file.
- `tools/` has the skills of `ast-grep` and `fast-anything`. The programs come from npm.
- The skill `fast-anything` needs its MCP server. The [Codex template](../personal-config/codex/config.template.toml) has it. For Claude Code, run this command one time:
  ```powershell
  claude mcp add --scope user fast-anything -- node "$env:APPDATA\npm\node_modules\@el4cteo\fast-anything\dist\cli.js" mcp
  ```
- Get the program `fast-anything` only from npm. An issue of that project warns about malware on a website with almost the same name.
- Rust needs the MSVC linker. Thus install the C++ tools of Visual Studio and a Windows SDK first. The Rust tools use approximately 1 GB on the disk.
- Get `rust-anything` from its [GitHub releases](https://github.com/erkamyaman/rust-anything/releases/latest). Download the Windows zip and `SHA256SUMS`. Compare the full checksum. Then copy `rust-anything.exe` to `~/.local/bin`. Do not use the npm version on Windows, because an agent cannot start it.
- Do not run `rust-anything setup`. It changes the config of each agent. Do not use its paid Pro service, because that service sends data to a server.

Then add the plugins of Anthropic in Claude Code:

```powershell
claude plugin marketplace add anthropics/claude-plugins-official
claude plugin install pyright-lsp@claude-plugins-official
claude plugin install typescript-lsp@claude-plugins-official
claude plugin install clangd-lsp@claude-plugins-official
claude plugin install rust-analyzer-lsp@claude-plugins-official
```

Close the app fully and start it again. If you do not, it does not find `clangd` or `cargo` in `PATH`. Then start a new chat.

To test a plugin, add a type error in a sample project. Claude must see the error after a subsequent tool call. Do not use a temporary folder of Claude, because language servers do not open files there.

## Upstream sync
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-upstream.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\check-icm.ps1
```
To sync only some repos, add `-Only name,name`. If the `.gitignore` of a repo hides a new upstream file, use `git add -f`.

The sync does not commit. It keeps the previous folders in a temporary path and prints that path. Then update the installed copies:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -Sync
```
- `-Rollback` restores the last backup.
- After a sync, compare the programs with the repo: run `agent-doctor.ps1 -Probe`. It does not check `fast-anything` and `rust-anything`. For these two, compare `--version` with the version in the repo.
- An upstream folder comes from the main branch, and a program comes from a release. Thus a skill can name a tool that the newest release does not have.
- `-Check` compares the installed `graphify` with the repo version. It finds installations from `uv` and `pip install --user`. It does not find a custom `UV_TOOL_DIR` or a `pip` installation for all users.

## Add a vendored repo
1. Get the approval of the owner.
2. Clone the repo to a temporary folder. Read its license.
3. Run `skillspector scan <clone> --recursive --no-llm`. Read each finding.
4. Select the shelf: `skills`, `design`, `mcp-servers` or `tools`. Add a line with `Cat`, `Name`, `Url` and `Prune` to `scripts/sync-upstream.ps1`.
5. Run `scripts/sync-upstream.ps1 -Only <name>`. Make sure that the license file is in the new folder.
6. Add a row to the table in the `CONTEXT.md` of the shelf.
7. Correct the numbers in that `CONTEXT.md`, in `README.md` and in `AGENTS.md`.
8. If the name is a usual word, add it to `COMMON` in `scripts/rule_hooks.py`.
9. Run `scripts/check-icm.ps1`. If the route is too long, record it under `## Broken on purpose` in the shelf.

## Check
`scripts/agent-doctor.ps1 -Check` exits 0 and shows `0 differences`.
