# Synergy Pipelines (Combos 1-9)

Coordinate overlapping skills in order instead of invoking redundant tools blindly. Only load the combo relevant to the active project task.

```mermaid
flowchart TD
    User["Yêu cầu từ Người dùng"] --> Autopilot["skill-autopilot (Định tuyến & chọn lọc theo Project)"]

    subgraph Base["Lớp Nền Kỷ Luật (Luôn giữ gọn)"]
        K["karpathy-skills (Kỷ luật Code)"]
        F["fable-5-skills (Kỷ luật Hành vi)"]
    end

    Autopilot --> UI["Nhánh UI/UX & Frontend"]
    Autopilot --> Plan["Nhánh Quy hoạch & Kiến trúc"]
    Autopilot --> Context["Nhánh Đồ thị Tri thức"]
    Autopilot --> Workspace["Nhánh Workspace & Tri thức (ICM)"]
    Autopilot --> Audit["Nhánh Review & Kiểm toán"]

    UI --> UI1["1. ui-ux-pro-max -> 2. design-md -> 3. Tailwind CSS"]
    Plan --> P1["1. grill-me -> 2. spec-kit / replica-skills -> 3. tdd"]
    Context --> C1["graphify (Code AST) / auto-ontology (DB SQL) / context7 (Docs)"]
    Workspace --> W1["icm-architect: Build / Restructure (AGENTS.md + CONTEXT.md + Check)"]
    Audit --> A1["code-review / ponytail / skillspector"]
```

## Combo 1: UI/UX & Frontend (`ui-ux-pro-max` + `design-md` + `replica-design`)
1. Khởi tạo ý tưởng bằng `ui-ux-pro-max` (dự án mới) hoặc `replica-design` (clone app).
2. Khóa tokens vào `DESIGN.md` và chạy `npx @google/design.md lint DESIGN.md` kiểm tra WCAG AA.
3. Xuất CSS/Tailwind bằng `npx @google/design.md export --format css-tailwind DESIGN.md > theme.css`.

## Combo 2: Planning & Specs (`grill-me` vs `spec-kit` vs `replica-skills`)
- **Mơ hồ:** chạy `grill-me` trước để chốt quyết định thiết kế.
- **App mới lớn:** chuyển sang `spec-kit` (`constitution -> specify -> clarify -> plan -> tasks -> implement`).
- **Clone app:** chuyển sang `replica-skills` (`replica-recon -> replica-architect -> replica-build...`).
- **Task nhỏ (1-3 file):** bỏ qua `spec-kit`, dùng `to-spec` + `tdd`.

## Combo 3: Code & Agent Discipline (`karpathy-skills` + `fable-5-skills`)
- `karpathy-skills` kiểm soát tầng code (tối giản, surgical changes, không sửa lan).
- `fable-5-skills` kiểm soát tầng phiên làm việc (`act-when-ready`, `no-gold-plating`, `grounded-progress`, `scope-guard`).

## Combo 4: Knowledge Sources (`graphify` + `auto-ontology` + `context7`)
- Code nội bộ của repo -> `graphify`.
- Schema Database & SQL -> `auto-ontology`.
- Tài liệu thư viện bên thứ 3 -> `context7`.

## Combo 5: QA, Debt & Security (`code-review` vs `ponytail` vs `skillspector`)
- Review PR/bug vừa làm -> `mattpocock/code-review` + `diagnosing-bugs`.
- Kiểm toán toàn repo / nợ kỹ thuật -> `ponytail` (`ponytail-audit`, `ponytail-debt`, `ponytail-review`).
- Kiểm tra an toàn skill/MCP mới -> `skillspector`.

## Combo 6: External Environments (`agent-reach` vs `chrome-devtools` vs `agent-desktop`)
1. Đọc web, YouTube, Reddit, X, GitHub -> `agent-reach` (nhẹ nhất).
2. Debug trình duyệt, DOM, Network, Cookie, LCP, A11y -> `chrome-devtools`.
3. Điều khiển GUI desktop ngoài trình duyệt -> `agent-desktop`.

## Combo 7: Reverse Engineering & Modding (`rea` + `universal-modder`)
- `universal-modder` cung cấp playbook chiến thuật; `rea` thực thi Ghidra, Rizin, Frida, JEB, APKTool.

## Combo 8: CLI Automation (`cli-anything` + `agent-desktop` + `rea`)
- Có mã nguồn: dùng `cli-anything` tạo JSON/REPL CLI harness và kiểm thử backend thật.
- Chỉ có binary: dùng `rea` dò API/backend khả dụng; dùng `agent-desktop` cho bước GUI.

## Combo 9: Workspaces & Knowledge Architecture (`icm-architect` vs `spec-kit` vs `graphify`)
- Thiết kế mới hoặc tái cấu trúc workspace quy trình lặp lại, kho tri thức (knowledge bundle), context map, system map hoặc Obsidian vault: dùng [`icm-architect`](../skills/icm-architect/SKILL.md) và các script kiểm tra (`links.py`, `index.py`, `quotes.py`, `viz.py`).
- Lập trình ứng dụng theo cấu trúc framework chuẩn: giữ `spec-kit` + `karpathy-skills` + `graphify`, không phá layout chuẩn.
- Tác vụ đơn lẻ / sửa nhỏ: không over-structure.
