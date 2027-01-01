---
title: Global Toolchain & Cross-Agent Inventory
type: reference
description: Non-secret summary of machine CLI wrappers, shared/optional MCP wiring, plugins, and skill parity alongside Mcsock-AI-repo.
tags: [inventory, toolchain, mcp, cli]
---

# Global Toolchain & Cross-Agent Inventory

Non-secret reference for the full setup of CLI wrappers, MCP wiring, plugins and skills used with `Mcsock-AI-repo`. The installer does not install all of it on a new computer. `agent-doctor.ps1 -Check` shows what is missing.

## 1. Git Global Defaults

- `user.name = Mcsock`
- `init.defaultbranch = main`

## 2. Local CLI Wrappers (`<USERPROFILE>\.local\bin`)

- Reverse engineering & Android: `adb.cmd`, `apktool.cmd`, `objdump.cmd`, `rea.cmd`, `rizin.cmd` (backed by `<USERPROFILE>\.local\share\rea-tools` and `<USERPROFILE>\.local\share\codex-tools`)
- Agent tools & CLIs: `agent-reach.exe`, `auto-ontology-mcp.exe`, `cli-hub.exe`, `graphify.cmd` (`graphify.exe` when installed with `uv`), `skillspector.exe`, `specify.exe`, `um.exe`
- Python tooling: `uv.exe`, `uvw.exe`, `uvx.exe`

Code tools that are not in that folder ([installation](../_shared/agent-install.md#code-tools)):
- From npm: `pyright`, `typescript-language-server`, `typescript` 6, `ast-grep`, `fast-anything`
- From WinGet: `clangd`, `rustup`
- From `rustup`: `rustc`, `cargo`, `clippy`, `rustfmt`, `rust-analyzer`
- From GitHub Releases, in `<USERPROFILE>\.local\bin`: `rust-anything`
- Claude Code plugins that use the language servers: `pyright-lsp`, `typescript-lsp`, `clangd-lsp`, `rust-analyzer-lsp`

## 3. Shared & Optional MCP Servers

Core baseline configured across Codex ([codex/config.template.toml](codex/config.template.toml)) and Antigravity ([antigravity/mcp_config.template.json](antigravity/mcp_config.template.json)):

| MCP Server | Track | Purpose | Notes |
|---|---|---|---|
| `context7` | Backend + UI Libs | Official library documentation lookup | HTTPS endpoint in Codex. `npx @upstash/context7-mcp` in Antigravity |
| `rea` *(on-demand RE)* | Backend / RE | Reverse Engineering (`ghidra`, `jadx`, `apktool`, `adb`, `wabt`, `rizin`, `objdump`) | In Antigravity, it is in the disabled plugin `pack-game-re/mcp_config.json`. In Codex, `config.toml` has `enabled = false` by default. The CLI `rea.cmd` is in `<USERPROFILE>\.local\bin` |
| `chrome-devtools` | Design + Web QA | Browser DOM, network, console, performance & a11y debugging | `--isolated --no-usage-statistics --no-performance-crux --memoryDebugging` |
| `agent-desktop` | Desktop Auto | Windows desktop UI automation & accessibility tree | Global npm package `agent-desktop` |
| `fast-anything` | Code performance | Find slow code and measure a change | Global npm package. In Codex and Claude Code (user scope), not in Antigravity. It uses the folder of the session |
| `figma-context-mcp` *(optional per project)* | Design Track | Extract live Figma layout, tokens & component trees | Vendored in `mcp-servers/figma-context-mcp`. For a Figma project, enable it with `FIGMA_API_KEY` |

## 4. Antigravity Plugins & Preferences

Recorded in [antigravity/plugins-and-settings.template.json](antigravity/plugins-and-settings.template.json):

- Official plugins and preferences are listed in that template and installed by hand.
- The five `pack-*` plugins come from [skills.json](skills.json). `agent-doctor.ps1 -Sync -Install` installs them. They are off until you enable them.

## 5. Skills

See [skills.json](skills.json) and [install](../_shared/agent-install.md).
