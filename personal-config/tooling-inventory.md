# Global Toolchain & Cross-Agent Inventory

Non-secret summary of machine-level CLI wrappers, MCP wiring, plugins, and skill parity installed alongside `Mcsock-AI-repo`.

## 1. Git Global Defaults

- `user.name = Mcsock`
- `init.defaultbranch = main`

## 2. Local CLI Wrappers (`<USERPROFILE>\.local\bin`)

- Reverse engineering & Android: `adb.cmd`, `apktool.cmd`, `objdump.cmd`, `rea.cmd`, `rizin.cmd` (backed by toolchains under `<USERPROFILE>\.local\share\rea-tools` and `<USERPROFILE>\.local\share\codex-tools`)
- Agent tools & CLIs: `agent-reach.exe`, `auto-ontology-mcp.exe`, `cli-hub.exe`, `graphify.cmd`, `skillspector.exe`, `specify.exe`, `um.exe`
- Python tooling: `uv.exe`, `uvw.exe`, `uvx.exe`

## 3. Shared MCP Servers

Configured across both Codex ([codex/config.template.toml](codex/config.template.toml)) and Antigravity ([antigravity/mcp_config.template.json](antigravity/mcp_config.template.json)):

| MCP Server | Purpose | Notes |
|---|---|---|
| `context7` | Official library documentation lookup | HTTPS endpoint in Codex; `npx @upstash/context7-mcp` in Antigravity |
| `rea` | Reverse Engineering Anything (`ghidra`, `jadx`, `apktool`, `adb`, `wabt`, `rizin`, `objdump`) | Reads local toolchain paths from `<USERPROFILE>\.local\share\rea-tools` |
| `chrome-devtools` | Browser DOM, network, console, performance & a11y debugging | `--isolated --no-usage-statistics --no-performance-crux` |
| `agent-desktop` | Windows desktop UI automation & accessibility tree | Global npm package `@vercel/agent-desktop` binary |

## 4. Antigravity Plugins & Preferences

Recorded in [antigravity/plugins-and-settings.template.json](antigravity/plugins-and-settings.template.json):

- Marketplace plugins (`15` tracked in `config.json` plus `data-agent-kit-plugin` and `structural-biology` directories): `android-cli-plugin`, `cloudflare`, `firebase`, `flutter`, Google Workspace (`gcalendar`, `gdocs`, `gdrive`, `gsheets`, `gslides`), `gemini-api`, `google-antigravity-sdk`, `google-cloud-developer`, `google-developer-knowledge`, `google_maps_platform`, `modern-web-guidance-plugin`.
- Portable settings: `autoExecutionPolicy = CASCADE_COMMANDS_AUTO_EXECUTION_EAGER`, `enableTerminalSandbox = false`, `nonWorkspaceFileAccessPolicy = AGENT_SETTING_POLICY_ALLOW`, `permissionPreset = AGENT_PERMISSION_PRESET_TURBO`.

## 5. Cross-Agent Skills Parity

- **Antigravity (`~/.gemini/config/skills/`) & Claude Code (`~/.claude/skills/`):** `119` active global skill folders matching across both clients.
- **Codex (`~/.codex/skills/`):** Mirrors the core skill suite (with `ponytail` loaded via `[marketplaces.ponytail]` pointing to `tools/ponytail`, and `slides` / `ponytail*` managed on the Antigravity/Claude side), plus built-in `.system` helpers (`create-statusline`, `imagegen`, `openai-docs`, `review-agent`, `skill-creator`, `skill-installer`).
