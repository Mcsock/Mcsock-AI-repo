# Task Routing Matrix & Selective Loading (34 Weapons)

Thứ tự áp dụng bắt buộc: **1. ICM Architect** -> **2. Global Rules** -> **3. Chọn riêng nhánh Design hoặc Backend**. Chỉ nạp đúng tập tối thiểu cho task hiện tại.

## 1. Selective Project Loading Guide

### A. Core (Luôn đi trước cho mọi project)

| Stage / Need | Load Now | Reference |
|---|---|---|
| **Mọi project / Workspace nhiều bước / Vault** | `icm-architect` -> quy chuẩn `AGENTS.md` + `CONTEXT.md` | [`icm-architect`](../skills/icm-architect/SKILL.md) |
| **Mọi task viết code** | `personal-config` Global Rules + `karpathy-guidelines` + `no-gold-plating` | [`personal-config`](../personal-config/CONTEXT.md) |

### B. Nhánh Design Profiles (UI / Figma / Motion / 3D / Media)

| Design Profile | Load Now | Skip |
|---|---|---|
| **Web UI / Landing Page (chuẩn Tailwind + React)** | `ui-ux-pro-max`, `design-md`, `shadcn-ui`, `tailwindcss`, `impeccable` (hoặc `hallmark`), `chrome-devtools` | Backend tools (`auto-ontology`, `rea`, `cli-anything`) |
| **Design System trọn bộ Agent-Ready** | `astryx`, `design-md`, `tailwindcss`, `impeccable` | `shadcn-ui`, `hallmark` |
| **Figma URL -> Production UI** | `figma-context-mcp`, `tailwindcss`, `shadcn-ui` (+ `magicui` nếu cần hiệu ứng) | `manim`, `remotion-skills`, `excalidraw` |
| **Animation & 3D Web** | `motion` (micro-UI) **hoặc** `gsap-skills` (scroll/timeline) **hoặc** `three.js` (3D) | Không bật chồng cả `motion` + `gsap-skills` khi không cần |
| **Video, Sơ đồ & Tách nền Asset** | `remotion-skills` (React video) / `manim` (Toán) / `excalidraw` (Sơ đồ) / `rembg` (Tách nền) | `spec-kit`, `rea` |

### C. Nhánh Backend & Systems Profiles (API / DB / Architecture / QA / RE)

| Backend / Systems Profile | Load Now | Skip |
|---|---|---|
| **Quick script / small bugfix (1-3 files)** | `karpathy-guidelines` + `no-gold-plating` | `spec-kit`, toàn bộ `design/*` |
| **Backend / API / Database Service** | `karpathy-guidelines`, `tdd`, `context7` (+ `auto-ontology` nếu schema SQL lớn) | Toàn bộ `design/*`, `ui-ux-pro-max`, `figma-context-mcp` |
| **Large Codebase Onboarding** | `graphify`, `karpathy-guidelines`, `codebase-design` | Toàn bộ `design/*`, `spec-kit` |
| **New App Architecture (Multi-Phase)** | `grill-me`, `spec-kit`, `karpathy-guidelines`, `tdd` | `replica-skills`, `universal-modder` |
| **QA, Tech Debt & Security Scan** | `code-review`, `diagnosing-bugs`, `ponytail`, `skillspector` | Toàn bộ `design/*` |
| **CLI Harness / Desktop / Reverse Engineering** | `cli-anything` / `agent-desktop` / `rea` + `universal-modder` | Toàn bộ `design/*` |

---

## 2. Complete 34-Weapon Routing Matrix

### Core (ICM & Rules)

| Task / Intent | Weapon | Entrypoint |
|---|---|---|
| Thiết kế workspace, map codebase, cấu trúc ICM L0-L3 | `icm-architect` | [`icm-architect/SKILL.md`](../skills/icm-architect/SKILL.md) |
| Global rules (No-Comments, 400k, Intake + Prior-Art, Configs) | `personal-config` | [`personal-config/CONTEXT.md`](../personal-config/CONTEXT.md) |
| Kỷ luật viết code tối giản, surgical edits, xác minh | `karpathy-skills` | [`karpathy-guidelines/SKILL.md`](../skills/karpathy-skills/skills/karpathy-guidelines/SKILL.md) |
| Kỷ luật phiên làm việc, chống over-plan & nói dối tiến độ | `fable-5-skills` | [`fable-5-skills/SKILL.md`](../skills/fable-5-skills/SKILL.md) |
| Tự động định tuyến & xâu chuỗi skill theo ngữ cảnh | `skill-autopilot` | [`skill-autopilot/SKILL.md`](../tools/skill-autopilot/skill-autopilot/SKILL.md) |

### Nhánh Design (16 Weapons)

| Task / Intent | Weapon | Entrypoint |
|---|---|---|
| Từ vựng thiết kế, critique/audit/polish UI nâng cao | `impeccable` | [`impeccable/SKILL.md`](../design/impeccable/.agents/skills/impeccable/SKILL.md) |
| Anti-AI-slop gọn nhẹ cho web/landing page | `hallmark` | [`hallmark/SKILL.md`](../design/hallmark/skills/hallmark/SKILL.md) |
| Gợi ý style UI/UX, palette WCAG, typography | `ui-ux-pro-max` | [`ui-ux-pro-max/SKILL.md`](../skills/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) |
| Khóa `DESIGN.md` YAML tokens, check WCAG & xuất Tailwind | `design-md` | [`design-md/README.md`](../tools/design-md/README.md) |
| Open-source design system agent-ready (Meta) | `astryx` | [`astryx/SKILL.md`](../design/astryx/plugins/astryx/skills/astryx/SKILL.md) |
| Component library React/Next.js chuẩn tùy biến | `shadcn-ui` | [`shadcn/SKILL.md`](../design/shadcn-ui/skills/shadcn/SKILL.md) |
| CSS utility engine v4 & `@theme` tokens | `tailwindcss` | [`tailwindcss/README.md`](../design/tailwindcss/README.md) |
| Animated UI & hiệu ứng landing/marketing page | `magicui` | [`magic-ui/SKILL.md`](../design/magicui/skills/magic-ui/SKILL.md) |
| MCP đọc layout, style & nodes trực tiếp từ Figma | `figma-context-mcp` | [`figma-context-mcp/README.md`](../mcp-servers/figma-context-mcp/README.md) |
| Animation React/JS mượt cho UI & gesture | `motion` | [`motion/AGENTS.md`](../design/motion/AGENTS.md) |
| GSAP timeline, ScrollTrigger & SVG animations | `gsap-skills` | [`gsap-core/SKILL.md`](../design/gsap-skills/skills/gsap-core/SKILL.md) |
| Tạo video lập trình bằng React & captions | `remotion-skills` | [`remotion-best-practices/SKILL.md`](../design/remotion-skills/skills/remotion-best-practices/SKILL.md) |
| Render video minh họa toán học, biểu đồ bằng Python | `manim` | [`manim/README.md`](../design/manim/README.md) |
| Đồ họa 3D WebGL / WebGPU tương tác | `three.js` | [`three.js/docs/llms.txt`](../design/three.js/docs/llms.txt) |
| Whiteboard & sơ đồ kiến trúc tay vẽ | `excalidraw` | [`excalidraw/AGENTS.md`](../design/excalidraw/AGENTS.md) |
| Xóa/tách nền ảnh tự động trước khi dựng UI/Video | `rembg` | [`rembg/README.md`](../design/rembg/README.md) |

### Nhánh Backend, Architecture, QA & Systems (13 Remaining Weapons)

| Task / Intent | Weapon | Entrypoint |
|---|---|---|
| Kế hoạch app mới nhiều chặng (Spec -> Plan -> Tasks) | `spec-kit` | [`spec-kit/README.md`](../skills/spec-kit/README.md) |
| TypeScript, TDD, `grill-me`, `code-review`, `codebase-design` | `mattpocock-skills` | [`mattpocock-skills/README.md`](../skills/mattpocock-skills/README.md) |
| Clone app end-to-end (tách kiến trúc Backend & UI) | `replica-skills` | [`replica-skills/README.md`](../skills/replica-skills/README.md) |
| Hiểu nhanh codebase lớn qua đồ thị AST | `graphify` | [`graphify/skill.md`](../tools/graphify/graphify/skill.md) |
| Semantic DB graph & sinh SQL chính xác | `auto-ontology` | [`auto-ontology/README.md`](../tools/auto-ontology/README.md) |
| Tra cứu API docs chính thức live của mọi thư viện | `context7` | [`context7-mcp/SKILL.md`](../mcp-servers/context7/skills/context7-mcp/SKILL.md) |
| Debug trình duyệt, DOM, Network, Cookie, LCP, A11y | `chrome-devtools` | [`chrome-devtools/README.md`](../mcp-servers/chrome-devtools/README.md) |
| Tạo JSON/REPL CLI harness kiểm thử backend thật | `cli-anything` | [`cli-anything/SKILL.md`](../tools/cli-anything/codex-skill/SKILL.md) |
| Điều khiển GUI Windows/Desktop (click, type, a11y tree) | `agent-desktop` | [`agent-desktop/SKILL.md`](../tools/agent-desktop/skills/agent-desktop/SKILL.md) |
| Đọc nội dung Web, YouTube, Reddit, X, GitHub | `agent-reach` | [`agent_reach/SKILL.md`](../tools/agent-reach/agent_reach/skill/SKILL.md) |
| Kiểm toán repo, nợ kỹ thuật, review tối giản | `ponytail` | [`ponytail/README.md`](../tools/ponytail/README.md) |
| Quét bảo mật & đánh giá chất lượng Skill/MCP mới | `skillspector` | [`skill-inspector/SKILL.md`](../tools/skillspector/skills/skill-inspector/SKILL.md) |
| Dịch ngược & mod APK/EXE/DLL/Firmware/Web bundle | `rea` + `universal-modder` | [`rea/SKILL.md`](../mcp-servers/rea/.agents/skills/reverse-engineer-anything/SKILL.md) / [`universal-modder`](../skills/universal-modder/README.md) |
