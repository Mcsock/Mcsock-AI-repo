# Mcsock AI Arsenal

This repo contains **37 upstream repositories** (skills, design, MCP, tools) and `personal-config/`. It is for Claude Code, Codex CLI and Google Antigravity. The installer does not support Cursor.

Agents: start with [AGENTS.md](./AGENTS.md).

## Install on a new computer

You need Git, Python 3.12 or later and Windows PowerShell 5.1 or later. Start each agent one time before you install.

```powershell
git clone https://github.com/Mcsock/Mcsock-AI-repo.git
Set-Location Mcsock-AI-repo
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -DryRun -Install
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -Sync -Install
```

This installs the five Antigravity skill packs, but they are off. Enable a pack when you need it. Install the CLIs, the MCP servers and the official Antigravity plugins separately.

The hooks also have a separate installation. They check research before code, tests and comments. Install them again after each hook update. Then start a new chat. For Claude Code:

```powershell
python scripts/claude_hooks.py install
```

For Codex, approve the six hooks in `/hooks` after the installation. If you do not, Codex does not run them:

```powershell
python -I -B -X utf8 scripts/codex_hooks.py install
```

For Antigravity CLI:

```powershell
python -I scripts/agy_hooks.py install
```

You need `graphify` only for large projects:

```powershell
uv tool install graphifyy
```

The rules for bug fixes and slow code use more tools, for example language servers. To install them, read [Code tools](./_shared/agent-install.md#code-tools).

## Documents

All documents of this repo use ASD-STE100 Simplified Technical English. [asd-ste100](./skills/asd-ste100/SKILL.md) contains the writing rules.

| Task | Read |
|---|---|
| Install, or sync from upstream | [agent-install.md](./_shared/agent-install.md) |
| Check, sync or roll back | [agent-doctor.md](./_shared/agent-doctor.md) |
| Select a skill for a task | [routing-matrix.md](./_shared/routing-matrix.md) |
| Learn what the hooks do | [Claude Code](./_shared/rule-hooks.md), [Codex](./_shared/codex-hooks.md), [Antigravity](./_shared/agy-hooks.md) |
| Test the hooks after a code change | [Hook doctor](./_shared/rule-hooks.md#hook-doctor), [hook rules](./.specify/memory/constitution.md) |
| Review the hook log | [Log and audit](./_shared/rule-hooks.md#log-and-audit) |
| Use Codex or Gemini from Claude Code | [anti-claudex](./anti-claudex/CONTEXT.md) |
| Find a skill that is not installed | [skills.json](./personal-config/skills.json) |
| MCP servers | [mcp-servers](./mcp-servers/CONTEXT.md) |

## Upstream sources

| Folder | Original repos |
|---|---|
| [`skills/`](./skills/CONTEXT.md) (9) | [asd-ste100](https://github.com/danyuchn/asd-ste100-skill), [karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills), [replica-skills](https://github.com/Jakeschincariol/replica-skill), [spec-kit](https://github.com/github/spec-kit), [universal-modder](https://github.com/rehan-remade/universal-modder), [mattpocock-skills](https://github.com/mattpocock/skills), [fable-5-skills](https://github.com/kpab/claude-fable-5-skills), [ui-ux-pro-max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill), [icm-architect](https://github.com/RinDig/icm-architect) |
| [`mcp-servers/`](./mcp-servers/CONTEXT.md) (4) | [context7](https://github.com/upstash/context7), [chrome-devtools](https://github.com/ChromeDevTools/chrome-devtools-mcp), [rea](https://github.com/morluto/rea), [figma-context-mcp](https://github.com/GLips/Figma-Context-MCP) |
| [`tools/`](./tools/CONTEXT.md) (11) | [graphify](https://github.com/Graphify-Labs/graphify), [agent-reach](https://github.com/Panniantong/Agent-Reach), [skillspector](https://github.com/NVIDIA/SkillSpector), [ponytail](https://github.com/DietrichGebert/ponytail), [agent-desktop](https://github.com/vercel-labs/agent-desktop), [auto-ontology](https://github.com/NVIDIA/auto-ontology), [design-md](https://github.com/google-labs-code/design.md), [cli-anything](https://github.com/HKUDS/CLI-Anything), [rust-anything](https://github.com/erkamyaman/rust-anything), [fast-anything](https://github.com/EL4CTEO/fast-anything), [ast-grep](https://github.com/ast-grep/agent-skill) |
| [`design/`](./design/CONTEXT.md) (13) | [impeccable](https://github.com/pbakaus/impeccable), [hallmark](https://github.com/Nutlope/hallmark), [astryx](https://github.com/meta/astryx), [shadcn-ui](https://github.com/shadcn-ui/ui), [tailwindcss](https://github.com/tailwindlabs/tailwindcss), [magicui](https://github.com/magicuidesign/magicui), [remotion-skills](https://github.com/remotion-dev/skills), [manim](https://github.com/ManimCommunity/manim), [motion](https://github.com/motiondivision/motion), [gsap-skills](https://github.com/greensock/gsap-skills), [excalidraw](https://github.com/excalidraw/excalidraw), [three.js](https://github.com/mrdoob/three.js), [rembg](https://github.com/danielgatis/rembg) |

These tools are not in this repo. You install them on the computer:

| Tool | Job | Source |
|---|---|---|
| `pyright-lsp`, `typescript-lsp`, `clangd-lsp`, `rust-analyzer-lsp` | Claude Code plugins that connect to the language servers | [claude-plugins-official](https://github.com/anthropics/claude-plugins-official) |
| `pyright` | Type checker and language server for Python | [pyright](https://github.com/microsoft/pyright) |
| `typescript-language-server` | Language server for JavaScript and TypeScript | [typescript-language-server](https://github.com/typescript-language-server/typescript-language-server) |
| `clangd` | Language server for C and C++ | [clangd](https://github.com/clangd/clangd) |
| `rustup` | Installs Rust, `cargo`, `clippy` and the language server `rust-analyzer` | [rustup](https://github.com/rust-lang/rustup) |
