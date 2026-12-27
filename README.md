# Mcsock AI Arsenal

Kho gộp **34 upstream repositories** (skill, design, MCP, tool) và `personal-config/` cho Claude Code, Codex CLI, Google Antigravity. Cursor không được cài tự động.

Agent: bắt đầu từ [AGENTS.md](./AGENTS.md).

## Cài trên máy mới

Cần Git, Python 3.12+, Windows PowerShell 5.1+. Mở mỗi agent ít nhất một lần trước khi cài.

```powershell
git clone https://github.com/Mcsock/Mcsock-AI-repo.git
Set-Location Mcsock-AI-repo
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -DryRun -Install
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -Sync -Install
```

5 gói skill Antigravity được cài sẵn nhưng tắt; cần gói nào thì bật gói đó. CLI, MCP server và plugin chính thức của Antigravity phải cài riêng.

Hook (research trước khi code, test, comment; Codex và Antigravity còn kiểm thiết kế) cũng cài riêng. Cài lại sau mỗi lần cập nhật hook, rồi mở chat mới. Claude Code:

```powershell
python scripts/claude_hooks.py install
```

Codex (cài xong phải duyệt bốn hook trong `/hooks`, nếu không Codex bỏ qua chúng):

```powershell
python -I -B scripts/codex_hooks.py install
```

Antigravity CLI:

```powershell
python -I scripts/agy_hooks.py install
```

`graphify` chỉ cần cho dự án lớn; thiếu thì hook chỉ nhắc, không chặn:

```powershell
uv tool install graphifyy
```

## Tài liệu

| Cần gì | Đọc |
|---|---|
| Cài đặt, đồng bộ upstream | [agent-install.md](./_shared/agent-install.md) |
| Kiểm tra, đồng bộ, hoàn tác | [agent-doctor.md](./_shared/agent-doctor.md) |
| Chọn skill theo việc | [routing-matrix.md](./_shared/routing-matrix.md) |
| Hook bắt agent theo rule code và thiết kế | [Claude Code](./_shared/rule-hooks.md), [Codex](./_shared/codex-hooks.md), [Antigravity](./_shared/agy-hooks.md) |
| Kiểm tra hook sau khi đổi mã | [Hook doctor](./_shared/rule-hooks.md#hook-doctor), [luật của hook](./.specify/memory/constitution.md) |
| Xem log hook và tìm chỗ bị lọt | [Log and audit](./_shared/rule-hooks.md#log-and-audit) |
| Nối Antigravity, Claude Code và Codex | [anti-claudex](./anti-claudex/CONTEXT.md) |
| Skill chưa cài | [skills.json](./personal-config/skills.json) |
| MCP server | [mcp-servers](./mcp-servers/CONTEXT.md) |

## Nguồn upstream

| Thư mục | Repo gốc |
|---|---|
| [`skills/`](./skills/CONTEXT.md) (8) | [karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills), [replica-skills](https://github.com/Jakeschincariol/replica-skill), [spec-kit](https://github.com/github/spec-kit), [universal-modder](https://github.com/rehan-remade/universal-modder), [mattpocock-skills](https://github.com/mattpocock/skills), [fable-5-skills](https://github.com/kpab/claude-fable-5-skills), [ui-ux-pro-max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill), [icm-architect](https://github.com/RinDig/icm-architect) |
| [`mcp-servers/`](./mcp-servers/CONTEXT.md) (4) | [context7](https://github.com/upstash/context7), [chrome-devtools](https://github.com/ChromeDevTools/chrome-devtools-mcp), [rea](https://github.com/morluto/rea), [figma-context-mcp](https://github.com/GLips/Figma-Context-MCP) |
| [`tools/`](./tools/CONTEXT.md) (9) | [graphify](https://github.com/Graphify-Labs/graphify), [agent-reach](https://github.com/Panniantong/Agent-Reach), [skillspector](https://github.com/NVIDIA/SkillSpector), [ponytail](https://github.com/DietrichGebert/ponytail), [skill-autopilot](https://github.com/deepshal99/skill-autopilot), [agent-desktop](https://github.com/vercel-labs/agent-desktop), [auto-ontology](https://github.com/NVIDIA/auto-ontology), [design-md](https://github.com/google-labs-code/design.md), [cli-anything](https://github.com/HKUDS/CLI-Anything) |
| [`design/`](./design/CONTEXT.md) (13) | [impeccable](https://github.com/pbakaus/impeccable), [hallmark](https://github.com/Nutlope/hallmark), [astryx](https://github.com/meta/astryx), [shadcn-ui](https://github.com/shadcn-ui/ui), [tailwindcss](https://github.com/tailwindlabs/tailwindcss), [magicui](https://github.com/magicuidesign/magicui), [remotion-skills](https://github.com/remotion-dev/skills), [manim](https://github.com/ManimCommunity/manim), [motion](https://github.com/motiondivision/motion), [gsap-skills](https://github.com/greensock/gsap-skills), [excalidraw](https://github.com/excalidraw/excalidraw), [three.js](https://github.com/mrdoob/three.js), [rembg](https://github.com/danielgatis/rembg) |
