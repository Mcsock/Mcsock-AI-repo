# Synergy Pipelines & Execution Order (ICM -> Rules -> Design | Backend)

Thực thi mọi project theo đúng 3 tầng ưu tiên để không bị quá tải ngữ cảnh và tách bạch hoàn toàn phần **Design** khỏi phần **Backend**:

```mermaid
flowchart TD
    Req["1. Yêu cầu từ Người dùng"] --> ICM["Bước 1: ICM Architect (skills/icm-architect + CONTEXT.md)<br/>Xác định phạm vi, chọn shelf & giới hạn <= 8k tokens"]
    ICM --> Rules["Bước 2: Global Rules & Kỷ luật (personal-config + karpathy + fable-5)<br/>Hỏi User Domain + Search Prior Art + No Comments + 400k Hygiene"]

    Rules --> DesignTrack["Bước 3A: Nhánh DESIGN (_shared/design-guide.md)"]
    Rules --> BackendTrack["Bước 3B: Nhánh BACKEND & SYSTEMS (_shared/backend-guide.md)"]

    DesignTrack --> D1["D1: ui-ux-pro-max -> design-md -> impeccable / hallmark"]
    DesignTrack --> D2["D2: figma-context-mcp -> tailwindcss + shadcn-ui / astryx + magicui -> chrome-devtools"]
    DesignTrack --> D3["D3: motion (UI) / gsap-skills (Scroll) / three.js (3D)"]
    DesignTrack --> D4["D4: remotion-skills (Video) / manim (Math) / excalidraw (Diagram) / rembg (Cutout)"]
    DesignTrack --> D5["D5: replica-design -> design-md -> shadcn-ui -> impeccable polish"]

    BackendTrack --> B1["B1: grill-me -> spec-kit / (to-spec + tdd)"]
    BackendTrack --> B2["B2: graphify (AST Code) + auto-ontology (DB/SQL) + context7 (Docs)"]
    BackendTrack --> B3["B3: code-review + diagnosing-bugs / ponytail / skillspector"]
    BackendTrack --> B4["B4: agent-reach (Web) / chrome-devtools (HTTP/Auth) / agent-desktop (GUI)"]
    BackendTrack --> B5["B5: cli-anything (JSON/REPL CLI) / rea"]
    BackendTrack --> B6["B6: universal-modder + rea (APK/Binary/Firmware)"]
```

## Tầng 1: ICM Architect (Ưu tiên số 1)
- Thiết lập cấu trúc workspace có thứ tự & hợp đồng `CONTEXT.md`: xem [`icm-architect`](../skills/icm-architect/SKILL.md) và [`CONTEXT.md`](../CONTEXT.md).
- Chỉ nạp từng shelf cần thiết; luôn giữ token mỗi bước dưới ~8,000 và kiểm tra link bằng `scripts/check-icm.ps1`.

## Tầng 2: Global Rules & Kỷ luật Agent (Ưu tiên số 2)
- Luật cá nhân thống nhất cho Antigravity, Codex, Claude Code: [`personal-config/CONTEXT.md`](../personal-config/CONTEXT.md) (No Comments/Docstrings, 400k context, Checkpoint `PROGRESS.md`, Pre-Code User Knowledge Intake + Search Prior Art).
- Kỷ luật coding & runtime: [`karpathy-skills`](../skills/karpathy-skills/skills/karpathy-guidelines/SKILL.md) + [`fable-5-skills`](../skills/fable-5-skills/SKILL.md).

## Tầng 3: Tách riêng 2 Nhánh Combo

### 🎨 Nhánh Design, UI, Motion, 3D & Visual Media
- Mở playbook chi tiết: [**`design-guide.md`**](design-guide.md) & kệ [**`design/CONTEXT.md`**](../design/CONTEXT.md).
- Tóm tắt 5 Combo (`D1`-`D5`):
  - **D1 (`ui-ux-pro-max` -> `design-md` -> `impeccable` / `hallmark`):** Chọn style/màu, khóa `DESIGN.md` WCAG AA + Tailwind, rồi polish chống AI slop.
  - **D2 (`figma-context-mcp` -> `tailwindcss` + `shadcn-ui` / `astryx` + `magicui` -> `chrome-devtools`):** Đọc layout thật từ Figma -> code component -> kiểm tra DOM/LCP/a11y.
  - **D3 (`motion` / `gsap-skills` / `three.js`):** Chọn đúng 1 engine cho micro-interaction React, timeline scroll phức tạp, hoặc cảnh 3D WebGL/WebGPU.
  - **D4 (`remotion-skills` / `manim` / `excalidraw` / `rembg`):** Xuất video React/Python, dựng diagram Excalidraw và tách nền asset.
  - **D5 (`replica-skills` + `design-md` + `impeccable`):** Clone và nâng cấp thẩm mỹ giao diện từ app mẫu.

### ⚙️ Nhánh Backend, Architecture, Data, QA & Systems
- Mở playbook chi tiết: [**`backend-guide.md`**](backend-guide.md) & các kệ [`skills/CONTEXT.md`](../skills/CONTEXT.md), [`mcp-servers/CONTEXT.md`](../mcp-servers/CONTEXT.md), [`tools/CONTEXT.md`](../tools/CONTEXT.md).
- Tóm tắt 6 Combo (`B1`-`B6`):
  - **B1 (`grill-me` -> `spec-kit` / `to-spec` + `tdd`):** Làm rõ kiến trúc & test-first.
  - **B2 (`graphify` + `auto-ontology` + `context7`):** Bản đồ code nội bộ, schema DB/SQL và API docs bên thứ 3.
  - **B3 (`code-review` + `diagnosing-bugs` / `ponytail` / `skillspector`):** Review, audit nợ kỹ thuật, debug & quét bảo mật skill.
  - **B4 (`agent-reach` / `chrome-devtools` / `agent-desktop`):** Cào tài liệu web, debug network/cookies và điều khiển desktop GUI.
  - **B5 (`cli-anything` + `agent-desktop` / `rea`):** Sinh JSON/REPL CLI harness kiểm thử backend thật.
  - **B6 (`universal-modder` + `rea`):** Dịch ngược APK/EXE/ELF/Firmware/Web bundle và mod.
