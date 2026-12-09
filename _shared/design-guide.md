# Design & UI Combos Playbook (Tách riêng khỏi Backend)

Playbook chuyên biệt cho **UI/UX, Design System, Figma-to-Code, Animation, 3D, Video và Visual Media**. Luôn khởi tạo cấu trúc theo **ICM** (`icm-architect`) và giữ kỷ luật theo **Rules** (`personal-config` + `karpathy-skills` + `fable-5-skills`) trước khi chạy các combo dưới đây.

## Inputs
- Reference: `../design/CONTEXT.md`
- Reference: `routing-matrix.md`

---

## Nguyên tắc chọn nhánh Design (Tránh chồng chéo)

1. **Design Taste & Chống AI Slop (chọn đúng vai trò):**
   - Lên ý tưởng giao diện mới, chọn style/palette/font -> `ui-ux-pro-max`.
   - Khóa tokens vào `DESIGN.md`, audit WCAG AA, xuất Tailwind CSS -> `design-md`.
   - Critique/Audit/Polish UI chuyên sâu bằng từ vựng thiết kế -> `impeccable` **hoặc** dùng kiểm tra anti-slop gọn nhẹ bằng `hallmark` (không nạp cả hai cùng lúc cho một trang nhỏ).
2. **Component Base & Styling (chọn 1 hệ component):**
   - Mặc định React/Next.js linh hoạt -> `shadcn-ui` + `tailwindcss` (cộng thêm `magicui` chỉ cho hero/landing sections cần hiệu ứng).
   - Cần hệ design system hoàn chỉnh sẵn cho agent -> `astryx` + `tailwindcss`.
3. **Animation, Video & 3D (chọn 1 công cụ chính):**
   - UI micro-interaction & state transition -> `motion`.
   - Timeline/ScrollTrigger phức tạp -> `gsap-skills`.
   - Scene 3D WebGL/WebGPU -> `three.js`.
   - Xuất video bằng code -> `remotion-skills` (React) hoặc `manim` (toán/thuật toán Python).

---

## Combo D1: Design System & Anti-AI-Slop (Website / App UI mới)
1. **Định hướng thẩm mỹ:** Chạy `ui-ux-pro-max` (nếu dự án mới) hoặc `replica-design` (nếu học layout từ app mẫu).
2. **Khóa Tokens:** Ghi vào `DESIGN.md` và kiểm tra bằng `design-md`:
   - `npx @google/design.md lint DESIGN.md`
   - `npx @google/design.md export --format css-tailwind DESIGN.md > theme.css`
3. **Rà soát & đánh bóng:** Chạy `impeccable` (critique / polish / bolder) hoặc `hallmark` để loại bỏ bố cục rập khuôn AI slop trước khi bàn giao.

## Combo D2: Figma-to-Code & Build UI Production
1. **Đọc thiết kế thật:** Bật MCP `figma-context-mcp` để lấy node layout, spacing, color variables từ Figma URL (không đoán pixel).
2. **Dựng component:** Dùng `tailwindcss` + (`shadcn-ui` **hoặc** `astryx`) + `magicui` (cho các block điểm nhấn).
3. **Kiểm chứng trình duyệt thật:** Dùng `chrome-devtools` kiểm tra DOM, responsive viewport, A11y contrast và Core Web Vitals (LCP/CLS), kết hợp `impeccable` nếu cần tinh chỉnh thẩm mỹ.

## Combo D3: Web Motion & Interactive 3D
- **UI app thường nhật & chuyển trạng thái React:** Dùng `motion` (`motion/AGENTS.md` + `.agents/skills/improve/SKILL.md`).
- **Landing page kể chuyện theo cuộn trang & timeline:** Dùng `gsap-skills` (`gsap-core` -> `gsap-scrolltrigger` / `gsap-react`).
- **Trải nghiệm 3D / Shader / Canvas WebGPU:** Dùng `three.js` (`docs/llms.txt` + `AGENTS.md`).

## Combo D4: Video, Sơ đồ & Xử lý Media
- **Video sản phẩm / demo / caption chạy bằng React:** `remotion-skills`.
- **Video giải thích công thức toán, đồ thị, thuật toán:** `manim`.
- **Sơ đồ kiến trúc / whiteboard tương tác:** `excalidraw`.
- **Tách nền ảnh trước khi ghép vào UI/Video/3D:** `rembg` (chạy CLI hoặc Python batch trên thư mục assets).

## Combo D5: Clone & Redesign Giao diện Có sẵn
1. **Bóc tách UI cũ:** Dùng `replica-skills` (`replica-recon` -> `replica-design`).
2. **Chuẩn hóa lại Design System:** Khóa tokens qua `design-md`, nâng cấp chất lượng bằng `impeccable`.
3. **Dựng lại sạch:** Code mới bằng `shadcn-ui` + `tailwindcss` (+ `motion` nếu cần), kiểm chứng diff trực quan bằng `chrome-devtools`.
