# ⚡ Mcsock AI Arsenal — Ultimate Vibe Coding Monorepo 🚀

> *"Every repo I need to vibe code"*  
> Kho hợp nhất **34 Upstream Repositories** (`8` Skill packs, `13` Design/Media repos, `4` MCP Servers, `9` Tools & Frameworks) + `personal-config/` dùng cho Google Antigravity, Codex CLI và Claude Code. Cursor không được cài tự động, cần tự copy rule.
>
> 🤖 **Dành cho AI Agent:** Bắt đầu từ [**`AGENTS.md`**](./AGENTS.md) -> [**`CONTEXT.md`**](./CONTEXT.md) và tuân theo đúng thứ tự ưu tiên: **1. ICM Architect** -> **2. Global Rules** -> **3. Combo theo nhánh (Design riêng | Backend riêng)**.

---


## Cài nhanh trên máy mới

Cần Git, Python 3.12+ và Windows PowerShell 5.1+. Mở mỗi agent bạn dùng ít nhất một lần trước khi cài.

```powershell
git clone https://github.com/Mcsock/Mcsock-AI-repo.git
Set-Location Mcsock-AI-repo
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -DryRun -Install
powershell -ExecutionPolicy Bypass -File .\scripts\agent-doctor.ps1 -Sync -Install
```

Lệnh cài không gồm CLI trong `~/.local/bin` và MCP server. `-Check` liệt kê những thứ còn thiếu.

## Agent tìm skill và tool ở đâu

| Cần gì | Chỗ đọc |
|---|---|
| Chọn skill cho việc đang làm | [routing-matrix.md](./_shared/routing-matrix.md) |
| Skill đã cài | `~/.claude/skills/`, `~/.codex/skills/` và `~/.codex/skills-vault/<pack>/` |
| Skill chưa cài | Tra đường dẫn trong [skills.json](./personal-config/skills.json), đọc thẳng `SKILL.md` trong repo |
| Lệnh CLI | Kiểm tra lệnh có trên máy trước khi gọi; `-Check` báo lệnh còn thiếu |
| Cấu hình MCP | [mcp-servers/CONTEXT.md](./mcp-servers/CONTEXT.md) |

Claude Code chỉ được cài core cùng `ui-ux-pro-max`, `tdd`, `research`, `game-recon`. Các skill khác như `grill-me`, `codebase-design`, `ponytail-audit` đọc từ repo.

## Đồng bộ agent trên máy

Chi tiết cài đặt: [mục New Machine](./_shared/agent-install.md#0-new-machine).

Dùng `-Check` để đối chiếu cấu hình và `-Probe` để chạy thử 22 lệnh. `-Probe -Registry` đối chiếu thêm 6 gói với bản `latest` trên npm. `-Probe -Online` kiểm tra cả npm và 5 kênh công khai của Agent Reach. Mỗi kết quả đối chiếu phiên bản ghi rõ nguồn. Agent Doctor không tự nâng hay hạ phiên bản.

Chọn một trong [7 nhóm công việc](./_shared/routing-matrix.md) rồi kiểm chứng kết quả. Xem [hướng dẫn Agent Doctor](./_shared/agent-doctor.md) để kiểm tra phiên bản, xem trước thay đổi, đồng bộ và hoàn tác.

```powershell
.\scripts\agent-doctor.ps1 -Check
.\scripts\agent-doctor.ps1 -Probe
.\scripts\agent-doctor.ps1 -DryRun
```

## 🧭 Mục lục

- [Cài nhanh trên máy mới](#cài-nhanh-trên-máy-mới)
- [Agent tìm skill và tool ở đâu](#agent-tìm-skill-và-tool-ở-đâu)

1. [Thứ tự sử dụng ưu tiên (ICM -> Rules -> Design | Backend)](#-thứ-tự-sử-dụng-ưu-tiên-icm---rules---design--backend)
   - [Bước 1: Kiến trúc ngữ cảnh ICM (`icm-architect`)](#bước-1-kiến-trúc-ngữ-cảnh-icm-icm-architect)
   - [Bước 2: Global Rules & Kỷ luật Agent (`personal-config/` + `karpathy` + `fable-5`)](#bước-2-global-rules--kỷ-luật-agent-personal-config--karpathy--fable-5)
   - [Bước 3: Cách Combo — Tách riêng 2 Nhánh (Design vs Backend)](#bước-3-cách-combo--tách-riêng-2-nhánh-design-vs-backend)
2. [Danh mục 34 Vũ khí (Core, Design 16 & Backend/Systems)](#-danh-mục-34-vũ-khí-core-design--backendsystems)
3. [Cấu trúc Monorepo](#-cấu-trúc-monorepo)
4. [Cài đặt chọn lọc & Đồng bộ Upstream](#-cài-đặt-chọn-lọc--đồng-bộ-upstream)

---

## 🎯 Thứ tự sử dụng ưu tiên (ICM -> Rules -> Design | Backend)

### Bước 1: Kiến trúc ngữ cảnh ICM (`icm-architect`)
Trước khi nạp bất kỳ skill/tool chuyên sâu nào, luôn định hình workspace theo chuẩn **Interpretable Context Methodology** ([`skills/icm-architect/SKILL.md`](./skills/icm-architect/SKILL.md), [`CONTEXT.md`](./CONTEXT.md)):
- **L0 (`AGENTS.md` / `CLAUDE.md` / `GEMINI.md`):** File điều hướng `< 60` dòng chỉ đường cho Agent đúng nơi cần đọc.
- **L1–L3 (`CONTEXT.md` & `_shared/`):** Mỗi thư mục chỉ giữ hợp đồng `Inputs -> Process -> Outputs -> Check`, giúp mỗi bước làm việc dưới **~8,000 tokens**.
- **Cấu hình ICM & kiểm tra tự động:** Kiểm chứng link nội bộ, độ gọn `AGENTS.md`, đầy đủ hợp đồng `CONTEXT.md` và token budget cho 2 nhánh (`Design Track` / `Backend Track`) bằng `./scripts/check-icm.ps1`.
- **Chỉ dùng ICM khi đúng bài toán:** Dùng cho workspace quy trình lặp lại, kho tri thức (knowledge bundle), context map, system map hoặc vault; **không** over-structure script nhỏ lẻ 1–2 file và không phá cấu trúc framework app chuẩn.

---

### Bước 2: Global Rules & Kỷ luật Agent (`personal-config/` + `karpathy` + `fable-5`)
Khóa cứng kỷ luật trước khi viết dòng code đầu tiên (xem chi tiết [`personal-config/CONTEXT.md`](./personal-config/CONTEXT.md)):
- **No Comments / Docstrings:** Không viết comment giải thích hay docstring thừa trong source code (trừ directive/shebang bắt buộc để chạy).
- **Pre-Code Intake + Prior-Art Search** — Chỉ hỏi khi thiếu thông tin ảnh hưởng kết quả. Ưu tiên tài liệu gốc và tìm nguồn cộng đồng theo nhu cầu.
- **400k Context Hygiene & Checkpoints:** Tự nén/nhắc `/compact` ở ngưỡng `400k` tokens, loại bỏ `node_modules`/`.venv` khỏi tìm kiếm định kỳ, ghi checkpoint theo chặng (`PROGRESS.md`).
- **Selective Skill Loading:** Chỉ nạp đúng những gì project hiện tại cần; không copy ồ ạt toàn bộ skill.
- **Zero-Overflow Token Budget & Auto-Routing:** Rút gọn global skills còn lõi `14–15` skill (Antigravity / Codex / `~/.agents/skills`), gom phần chuyên ngành thành `5` on-demand track packs (`disabled: true` / `skills-vault/`) và tách MCP `rea` (`263` tools) ra khỏi cấu hình nạp mặc định; global rules tự đọc `SKILL.md` và ưu tiên gọi CLI trong `~/.local/bin` theo đúng task mà không cần bật tay.
- **Kỷ luật thực thi:** Kết hợp [`karpathy-skills`](./skills/karpathy-skills/skills/karpathy-guidelines/SKILL.md) (surgical edits, tối giản, verify) và [`fable-5-skills`](./skills/fable-5-skills/SKILL.md) (`act-when-ready`, `no-gold-plating`, `grounded-progress`, `scope-guard`).

Đồng bộ các quy tắc và skill đã cài. Xem kết quả chạy thử trước khi áp dụng.

```powershell
.\scripts\agent-doctor.ps1 -DryRun
.\scripts\agent-doctor.ps1 -Sync
.\scripts\agent-doctor.ps1 -Check
```

---

### Bước 3: Cách Combo — Tách riêng 2 Nhánh (Design vs Backend)

> Xem sơ đồ Mermaid tổng thể tại [**`_shared/synergy-pipelines.md`**](./_shared/synergy-pipelines.md) và bảng định tuyến 34 công cụ tại [**`_shared/routing-matrix.md`**](./_shared/routing-matrix.md).

#### 🎨 Nhánh Design, UI, Motion, 3D & Media ([`_shared/design-guide.md`](./_shared/design-guide.md) | [`design/CONTEXT.md`](./design/CONTEXT.md))
Chỉ nạp cho dự án giao diện, design system, animation, video hoặc 3D (chọn **1** nền tảng component/motion để tránh chồng chéo):
- **Combo D1 — Design System & Anti-AI-Slop:** `ui-ux-pro-max` -> `design-md` (`DESIGN.md` + WCAG + Tailwind CSS) -> `impeccable` (critique/audit/polish nâng cao) **hoặc** `hallmark` (anti-slop gọn nhẹ).
- **Combo D2 — Figma-to-Code & Build UI:** `figma-context-mcp` (đọc layout thật từ Figma) -> `tailwindcss` + (`shadcn-ui` **hoặc** `astryx`) + `magicui` -> `chrome-devtools` (kiểm DOM, responsive, A11y, LCP).
- **Combo D3 — Web Motion & 3D:** Chọn đúng 1 theo nhu cầu: `motion` (micro-interaction React), `gsap-skills` (timeline & ScrollTrigger), hoặc `three.js` (3D WebGL/WebGPU).
- **Combo D4 — Video, Sơ đồ & Tách nền:** `remotion-skills` (video React), `manim` (video toán/thuật toán Python), `excalidraw` (diagram kiến trúc), `rembg` (tách nền ảnh).
- **Combo D5 — Clone & Redesign UI:** `replica-skills` (`recon`/`design`) -> `design-md` -> `shadcn-ui` + `impeccable` -> `chrome-devtools`.

#### ⚙️ Nhánh Backend, Architecture, Data, QA & Systems ([`_shared/backend-guide.md`](./_shared/backend-guide.md))
Chỉ nạp cho API, Database, Architecture, Kiểm toán code, Desktop/CLI automation và Reverse Engineering (tách khỏi toàn bộ `design/*`):
- **Combo B1 — Planning & Specs:** `grill-me` (chốt quyết định mơ hồ) -> `spec-kit` cho app lớn, hoặc `to-spec` + `tdd` cho feature nhỏ.
- **Combo B2 — Knowledge Sources:** `graphify` (đồ thị AST codebase nội bộ) + `auto-ontology` (Database schema & SQL) + `context7` (API docs chính thức bên thứ 3).
- **Combo B3 — QA, Debt & Security:** `code-review` + `diagnosing-bugs` (PR/bug vừa làm) / `ponytail` (audit toàn repo & nợ kỹ thuật) / `skillspector` (quét an toàn skill & MCP).
- **Combo B4 — Web Research & Desktop Automation:** `agent-reach` (cào web/Reddit/YouTube/GitHub) -> `chrome-devtools` (HTTP/cookies/runtime) -> `agent-desktop` (điều khiển GUI Windows/OS).
- **Combo B5 — CLI Harness:** `cli-anything` (sinh CLI JSON + REPL kèm test backend thật) + `rea` / `agent-desktop` nếu đóng nguồn.
- **Combo B6 — Reverse Engineering & Modding:** `universal-modder` (chiến thuật đa nền tảng) + `rea` (Ghidra, Rizin, Frida, JEB, APKTool).

---

## 🧰 Danh mục 34 Vũ khí (Core, Design & Backend/Systems)

### 🧭 Core (ICM & Rules)

| Vũ khí | Vị trí | Nguồn gốc | Vai trò chính |
| :--- | :--- | :--- | :--- |
| **`icm-architect`** | [`skills/icm-architect`](./skills/icm-architect/SKILL.md) | [RinDig/icm-architect](https://github.com/RinDig/icm-architect) | Thiết kế & tái cấu trúc workspace theo chuẩn ICM L0–L3, kèm scripts check link/index/viz. |
| **`personal-config`** | [`personal-config`](./personal-config/CONTEXT.md) | Nội bộ | Global rules cá nhân, template đã lọc secret cho Antigravity/Codex/Claude & 1-click sync. |
| **`karpathy-skills`** | [`skills/karpathy-skills`](./skills/karpathy-skills/skills/karpathy-guidelines/SKILL.md) | [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) | Kỷ luật viết code tối giản, surgical edits, không sửa lan và luôn verify. |
| **`fable-5-skills`** | [`skills/fable-5-skills`](./skills/fable-5-skills/SKILL.md) | [kpab/claude-fable-5-skills](https://github.com/kpab/claude-fable-5-skills) | 10 skills kiểm soát hành vi Agent (`act-when-ready`, `no-gold-plating`, `grounded-progress`, `scope-guard`). |
| **`skill-autopilot`** | [`tools/skill-autopilot`](./tools/skill-autopilot/skill-autopilot/SKILL.md) | [deepshal99/skill-autopilot](https://github.com/deepshal99/skill-autopilot) | Router skill tự động, nạp theo nhu cầu (`pack-dev-extra`), không thay cho routing matrix. |

---

### 🎨 Nhánh Design, UI, Motion, 3D & Media (16 Vũ khí — xem [`design/CONTEXT.md`](./design/CONTEXT.md))

| Nhóm | Tên | Nguồn gốc | Vai trò & Entrypoint |
| :--- | :--- | :--- | :--- |
| **Taste / Anti-Slop** | **`impeccable`** | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | Từ vựng thiết kế, critique/audit/polish UI chuyên sâu ([`SKILL.md`](./design/impeccable/.agents/skills/impeccable/SKILL.md)). |
| **Taste / Anti-Slop** | **`hallmark`** | [Nutlope/hallmark](https://github.com/Nutlope/hallmark) | Anti-AI-slop design skill gọn nhẹ ([`SKILL.md`](./design/hallmark/skills/hallmark/SKILL.md)). |
| **Taste / Tokens** | **`ui-ux-pro-max`** | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Phối màu WCAG, typography, layout & design system ([`SKILL.md`](./skills/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md)). |
| **Tokens CLI** | **`design-md`** | [google-labs-code/design.md](https://github.com/google-labs-code/design.md) | Chuẩn `DESIGN.md` + CLI kiểm WCAG & export Tailwind CSS ([`README.md`](./tools/design-md/README.md)). |
| **Design System** | **`astryx`** | [meta/astryx](https://github.com/meta/astryx) | Open-source design system agent-ready của Meta ([`SKILL.md`](./design/astryx/plugins/astryx/skills/astryx/SKILL.md)). |
| **UI Components** | **`shadcn-ui`** | [shadcn-ui/ui](https://github.com/shadcn-ui/ui) | Thư viện component React/Next.js chuẩn tùy biến ([`SKILL.md`](./design/shadcn-ui/skills/shadcn/SKILL.md)). |
| **CSS Engine** | **`tailwindcss`** | [tailwindlabs/tailwindcss](https://github.com/tailwindlabs/tailwindcss) | Framework utility-first CSS v4 ([`README.md`](./design/tailwindcss/README.md)). |
| **Animated UI** | **`magicui`** | [magicuidesign/magicui](https://github.com/magicuidesign/magicui) | Animated UI components & hiệu ứng cho design engineer ([`SKILL.md`](./design/magicui/skills/magic-ui/SKILL.md)). |
| **Figma MCP** | **`figma-context-mcp`** | [GLips/Figma-Context-MCP](https://github.com/GLips/Figma-Context-MCP) | MCP Server đọc trực tiếp layout & style từ Figma ([`README.md`](./mcp-servers/figma-context-mcp/README.md)). |
| **UI Animation** | **`motion`** | [motiondivision/motion](https://github.com/motiondivision/motion) | Motion library cho React/JS + agent skills ([`AGENTS.md`](./design/motion/AGENTS.md)). |
| **Scroll & Timeline** | **`gsap-skills`** | [greensock/gsap-skills](https://github.com/greensock/gsap-skills) | Skill GSAP chính thức cho timeline, ScrollTrigger, plugins ([`SKILL.md`](./design/gsap-skills/skills/gsap-core/SKILL.md)). |
| **Video (React)** | **`remotion-skills`** | [remotion-dev/skills](https://github.com/remotion-dev/skills) | Render video MP4/WebM lập trình bằng React ([`SKILL.md`](./design/remotion-skills/skills/remotion-best-practices/SKILL.md)). |
| **Video (Math)** | **`manim`** | [ManimCommunity/manim](https://github.com/ManimCommunity/manim) | Framework Python dựng video toán học, biểu đồ ([`README.md`](./design/manim/README.md)). |
| **3D WebGL/GPU** | **`three.js`** | [mrdoob/three.js](https://github.com/mrdoob/three.js) | Thư viện 3D WebGL/WebGPU kèm [`llms.txt`](./design/three.js/docs/llms.txt). |
| **Diagrams** | **`excalidraw`** | [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw) | Whiteboard & sơ đồ kiến trúc tay vẽ ([`AGENTS.md`](./design/excalidraw/AGENTS.md)). |
| **Asset Cutout** | **`rembg`** | [danielgatis/rembg](https://github.com/danielgatis/rembg) | CLI/Python tách nền ảnh tự động ([`README.md`](./design/rembg/README.md)). |

---

### ⚙️ Nhánh Backend, Architecture, Data, QA & Systems (13 Vũ khí chuyên biệt + Cross-tools)

| Nhóm | Tên | Nguồn gốc | Vai trò & Entrypoint |
| :--- | :--- | :--- | :--- |
| **Planning** | **`spec-kit`** | [github/spec-kit](https://github.com/github/spec-kit) | Đặc tả trước khi code: `constitution -> specify -> plan -> tasks` ([`README.md`](./skills/spec-kit/README.md)). |
| **TS / TDD / Review** | **`mattpocock-skills`** | [mattpocock/skills](https://github.com/mattpocock/skills) | `grill-me`, `tdd`, `code-review`, `codebase-design`, `diagnosing-bugs` ([`README.md`](./skills/mattpocock-skills/README.md)). |
| **Full-Stack Clone** | **`replica-skills`** | [Jakeschincariol/replica-skill](https://github.com/Jakeschincariol/replica-skill) | Tái tạo kiến trúc & backend/UI cho app mẫu ([`README.md`](./skills/replica-skills/README.md)). |
| **Code AST Graph** | **`graphify`** | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | Biến codebase thành đồ thị tri thức để query thay vì đọc thô ([`skill.md`](./tools/graphify/graphify/skill.md)). |
| **DB Semantics** | **`auto-ontology`** | [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology) | Sinh Semantic Knowledge Graph & MCP từ DB Schema giúp sinh SQL chính xác ([`README.md`](./tools/auto-ontology/README.md)). |
| **Live API Docs MCP** | **`context7`** | [upstash/context7](https://github.com/upstash/context7) | MCP tra cứu docs thư viện chính thức mới nhất, chống bịa API ([`SKILL.md`](./mcp-servers/context7/skills/context7-mcp/SKILL.md)). |
| **Browser Debug MCP** | **`chrome-devtools`** | [ChromeDevTools/chrome-devtools-mcp](https://github.com/ChromeDevTools/chrome-devtools-mcp) | Debug DOM, Network, Cookies, Auth, Core Web Vitals & A11y ([`README.md`](./mcp-servers/chrome-devtools/README.md)). |
| **CLI Harness** | **`cli-anything`** | [HKUDS/CLI-Anything](https://github.com/HKUDS/CLI-Anything) | Tạo CLI harness có JSON + REPL từ source code và test backend thật ([`SKILL.md`](./tools/cli-anything/codex-skill/SKILL.md)). |
| **Desktop GUI** | **`agent-desktop`** | [vercel-labs/agent-desktop](https://github.com/vercel-labs/agent-desktop) | Tự động hóa GUI OS, accessibility tree qua CLI/MCP ([`SKILL.md`](./tools/agent-desktop/skills/agent-desktop/SKILL.md)). |
| **Web Scraper** | **`agent-reach`** | [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach) | Cào nội dung Web, GitHub, Reddit, X, YouTube cho Agent ([`SKILL.md`](./tools/agent-reach/agent_reach/skill/SKILL.md)). |
| **Code Audit / Debt** | **`ponytail`** | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | Review, audit toàn repo & theo dõi nợ kỹ thuật ([`README.md`](./tools/ponytail/README.md)). |
| **Skill Security** | **`skillspector`** | [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) | Kiểm định an toàn & chất lượng Agent Skills / MCP mới ([`SKILL.md`](./tools/skillspector/skills/skill-inspector/SKILL.md)). |
| **Reverse Eng & Mod** | **`rea`** + **`universal-modder`** | [morluto/rea](https://github.com/morluto/rea) · [universal-modder](https://github.com/rehan-remade/universal-modder) | Dịch ngược APK/EXE/DLL/Firmware/Web + playbook mod ([`rea`](./mcp-servers/rea/.agents/skills/reverse-engineer-anything/SKILL.md), [`modder`](./skills/universal-modder/README.md)). |

---

## 📁 Cấu trúc Monorepo

```text
Mcsock-AI-repo/
├── AGENTS.md                   # [L0 Catalog] Điều hướng chính (<60 dòng): ICM -> Rules -> Design | Backend
├── CLAUDE.md                   # [L0 Pointer] @AGENTS.md cho Claude Code
├── GEMINI.md                   # [L0 Pointer] @./AGENTS.md cho Gemini CLI
├── CONTEXT.md                  # [L1 Contract] Hợp đồng tổng, đường dẫn đóng băng & kiểm tra ICM
├── _shared/                    # [L3 Playbooks]
│   ├── design-guide.md         # Nhánh Design chuyên biệt (Combos D1-D5 & nguyên tắc chọn UI/Motion/3D)
│   ├── backend-guide.md        # Nhánh Backend chuyên biệt (Combos B1-B6 & Systems/QA/RE)
│   ├── synergy-pipelines.md    # Sơ đồ Mermaid tổng thể (ICM -> Rules -> Design | Backend)
│   ├── routing-matrix.md       # Bảng phân loại project & định tuyến toàn bộ 34 vũ khí
│   ├── agent-doctor.md         # Kiểm tra, đồng bộ & hoàn tác cấu hình agent
│   └── agent-install.md        # Cài trên máy mới, cài chọn lọc & đồng bộ upstream
├── _tools/
│   └── links.py                # Script ICM kiểm tra link & input path
├── personal-config/            # [L2 Shelf] Global rules, MCP/runtime templates đã lọc secret
├── skills/                     # [L2 Shelf] 8 Agent Skill packs (icm-architect, karpathy, fable-5, spec-kit...)
├── design/                     # [L2 Shelf] 13 Design/UI/Motion/3D/Video repos (+ 3 cross-refs)
├── mcp-servers/                # [L2 Shelf] 4 MCP servers (figma-context-mcp, context7, chrome-devtools, rea)
├── tools/                      # [L2 Shelf] 9 Tools & CLI frameworks (graphify, design-md, ponytail, cli-anything...)
└── scripts/
    ├── sync-upstream.ps1        # Đồng bộ 34 upstream repos (tự tỉa cache/media nặng qua sparse-checkout)
    ├── sync-personal-config.ps1 # Export/Apply global rules & template cấu hình
    ├── optimize-agent-budget.ps1 # Đóng gói skill dư thành 5 on-demand packs & tách MCP rea
    ├── agent-doctor.ps1         # Kiểm tra, cài & đồng bộ rules/skills (agent_doctor.py, probe_tools.py)
    └── check-icm.ps1            # Kiểm tra toàn bộ liên kết ICM (bắt buộc 0 broken)
```

---

## 🔄 Cài đặt chọn lọc & Đồng bộ Upstream

- **Cài đặt chọn lọc theo từng project:** Xem chi tiết trong [`_shared/agent-install.md`](./_shared/agent-install.md) (nạp core trước, rồi chỉ copy phần **Design** hoặc phần **Backend** mà project cần).
- **Cập nhật cả 34 upstream repos và chạy ICM Walk-Test (link, hợp đồng & token budget):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\scripts\sync-upstream.ps1
  powershell -ExecutionPolicy Bypass -File .\scripts\check-icm.ps1
  ```
- **Cập nhật riêng một vài repo:**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\scripts\sync-upstream.ps1 -Only impeccable,shadcn-ui
  ```

---

*Curated with ❤️ by Mcsock.*
