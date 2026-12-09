# Backend, Architecture, Data & Systems Combos Playbook (Tách riêng khỏi Design)

Playbook chuyên biệt cho **Backend, API, Database, Architecture, QA/Security, Desktop/Browser Automation, CLI Harness và Reverse Engineering**. Trước khi thực thi, luôn đi qua **ICM** (`icm-architect`) và **Rules** (`personal-config` + `karpathy-skills` + `fable-5-skills`).

## Inputs
- Reference: `../skills/CONTEXT.md`
- Reference: `../mcp-servers/CONTEXT.md`
- Reference: `../tools/CONTEXT.md`

---

## Combo B1: Planning, Specs & Domain Clarification
- **Yêu cầu còn mơ hồ / nhiều ẩn số kiến trúc:** Chạy `grill-me` (trong `mattpocock-skills`) trước để chốt quyết định kỹ thuật, edge cases và luồng dữ liệu.
- **Xây backend/hệ thống mới nhiều giai đoạn:** Chạy `spec-kit` (`constitution -> specify -> clarify -> plan -> tasks -> implement`).
- **Feature nhỏ hoặc sửa 1–3 file:** Bỏ qua `spec-kit`, dùng `to-spec` + `tdd` kết hợp `karpathy-guidelines` để tránh over-engineering.

## Combo B2: Knowledge Sources & Context Mapping
Chọn đúng nguồn tri thức thay vì đọc toàn bộ codebase hay đoán API:
- **Hiểu kiến trúc codebase nội bộ & call graph:** `graphify` (`graphify update .`, `graphify query`).
- **Database Schema, Data Dictionary & Text-to-SQL chính xác:** `auto-ontology`.
- **Tài liệu chính thức thư viện/SDK bên thứ 3:** `context7` (luôn tra doc thật qua MCP trước khi viết API call).
- **Thiết kế hoặc tái cấu trúc workspace quy trình nhiều bước:** `icm-architect` (`LINKS` + `INDEX` + `QUOTES` checks).

## Combo B3: Code Discipline, QA, Tech Debt & Security
1. **Kỷ luật viết code (`karpathy-skills` + `fable-5-skills`):** Không comment thừa, chỉ sửa đúng phạm vi (`no-gold-plating`), báo tiến độ dựa trên output thật (`grounded-progress`), hỏi user domain knowledge + search prior art trước khi code.
2. **Review PR / Debug lỗi runtime:** `code-review` + `diagnosing-bugs` + `tdd`.
3. **Kiểm toán toàn repo & nợ kỹ thuật:** `ponytail` (`ponytail-audit`, `ponytail-debt`, `ponytail-review`).
4. **Quét an toàn skill hoặc MCP mới tải từ ngoài:** `skillspector` (`skill-inspector`).

## Combo B4: External Research, Web & Desktop Automation
Chọn công cụ nhẹ nhất đáp ứng được nhiệm vụ:
1. **Đọc web, GitHub, Reddit, Stack Overflow, YouTube, Bilibili:** `agent-reach`.
2. **Debug HTTP/Network, Cookies, Auth 401/403, API browser runtime:** `chrome-devtools`.
3. **Tự động hóa GUI Windows/Desktop ngoài trình duyệt:** `agent-desktop`.

## Combo B5: CLI Harness & Real Backend Verification
- **Khi có mã nguồn ứng dụng / service:** Dùng `cli-anything` tạo CLI harness có JSON output + REPL + bộ kiểm thử chạy backend thật.
- **Khi chỉ có binary / app đóng nguồn:** Dùng `rea` phân tích endpoint/giao diện nội bộ; dùng `agent-desktop` cho phần điều khiển GUI bắt buộc.

## Combo B6: Reverse Engineering, Binary Analysis & Modding
- **Chiến thuật & playbook đa ngôn ngữ/game:** `universal-modder`.
- **Thực thi phân tích sâu (APK, EXE, DLL, ELF, Firmware, Frida, Ghidra, Rizin, JEB, JS Runtime):** `rea` MCP Server.
