# design - Vendored Design, UI, Motion, 3D & Media Shelf (13 Repos + 3 Cross-Refs)

Nạp có chọn lọc đúng nhóm công cụ UI/Design mà project cần; không nạp trùng lặp các thư viện cùng vai trò (ví dụ: chỉ chọn 1 giữa `shadcn-ui` và `astryx`, hoặc 1 giữa `motion` và `gsap-skills`).

## Inputs
- Reference: `../_shared/design-guide.md`
- Reference: `../_shared/routing-matrix.md`

## A. Design Taste, Vocabulary & Anti-AI-Slop (4)

| Tool | Entrypoint | When to Load |
|---|---|---|
| `impeccable` | [impeccable](impeccable/.agents/skills/impeccable/SKILL.md) | Từ vựng thiết kế, critique/audit/polish UI nâng cao, chặn AI slop trước khi ship ([README](impeccable/README.md)). |
| `hallmark` | [hallmark](hallmark/skills/hallmark/SKILL.md) | Bộ anti-AI-slop gọn nhẹ cho web/landing page ([README](hallmark/README.md)). |
| `ui-ux-pro-max` | [ui-ux-pro-max](../skills/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) | Khởi tạo ý tưởng UI/UX, chọn palette màu WCAG, font pairing & bố cục trang (giữ ở `skills/`). |
| `design-md` | [design-md](../tools/design-md/README.md) | Khóa Design Tokens vào `DESIGN.md`, kiểm tra tương phản WCAG & export Tailwind CSS (giữ ở `tools/`). |

## B. Design Systems, CSS & Component Libraries (4)

| Tool | Entrypoint | When to Load |
|---|---|---|
| `astryx` | [astryx](astryx/plugins/astryx/skills/astryx/SKILL.md) | Open-source design system agent-ready trọn bộ của Meta ([AGENTS.md](astryx/AGENTS.md)). |
| `shadcn-ui` | [shadcn-ui](shadcn-ui/skills/shadcn/SKILL.md) | Thư viện component chuẩn React/Next.js có thể copy-paste & tùy biến sâu. |
| `tailwindcss` | [tailwindcss](tailwindcss/README.md) | Utility-first CSS v4 engine & chuẩn cấu hình `@theme` / styling. |
| `magicui` | [magicui](magicui/skills/magic-ui/SKILL.md) | Animated UI components & hiệu ứng điểm nhấn cho landing/marketing page. |

## C. Figma-to-Code Integration (1 Cross-Ref)

| Tool | Entrypoint | When to Load |
|---|---|---|
| `figma-context-mcp` | [figma-context-mcp](../mcp-servers/figma-context-mcp/README.md) | Đọc layout, token, component tree từ link Figma đưa thẳng cho AI code UI (giữ ở `mcp-servers/`). |

## D. Motion, Video & 3D Graphics (5)

| Tool | Entrypoint | When to Load |
|---|---|---|
| `motion` | [motion AGENTS](motion/AGENTS.md) | Micro-interaction, layout animation, gesture React/JS ([improve skill](motion/.agents/skills/improve/SKILL.md)). |
| `gsap-skills` | [gsap-core](gsap-skills/skills/gsap-core/SKILL.md) | Timeline phức tạp, ScrollTrigger, SVG morph & web storytelling. |
| `remotion-skills` | [remotion-best-practices](remotion-skills/skills/remotion-best-practices/SKILL.md) | Render video MP4/WebM lập trình bằng React & captions/elements. |
| `manim` | [manim](manim/README.md) | Render video minh họa toán học, đồ thị, thuật toán bằng Python. |
| `three.js` | [three.js llms.txt](three.js/docs/llms.txt) | Đồ họa 3D WebGL / WebGPU tương tác ([AGENTS.md](three.js/AGENTS.md)). |

## E. Diagrams & Visual Media Assets (2)

| Tool | Entrypoint | When to Load |
|---|---|---|
| `excalidraw` | [excalidraw](excalidraw/AGENTS.md) | Whiteboard, sơ đồ kiến trúc tay vẽ, nhúng hoặc tự động sinh diagram. |
| `rembg` | [rembg](rembg/README.md) | Công cụ Python/CLI tách nền ảnh tự động trước khi đưa vào UI hoặc video. |

## Naming & Sync Rule
Keep subfolder names in `design/` identical to [sync-upstream.ps1](../scripts/sync-upstream.ps1). Never copy ICM docs inside any upstream subfolder.

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root to verify all shelf links resolve.
