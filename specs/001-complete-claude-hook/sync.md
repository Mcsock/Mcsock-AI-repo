# Danh sách đồng bộ sang Codex và agy

> Đã dừng: Claude chuyển sang [bộ gọn 15 mã](../../_shared/hook-lean-design.md). Khi đồng bộ, đưa Codex và agy sang bộ đó
> thay vì làm tiếp danh sách dưới đây. Cột Claude là bộ cũ.

Trạng thái ngày 2026-12-27. "Khi cài lại" nghĩa là mã đã có trong `scripts/rule_hooks.py`, Codex nhận được khi chạy
`python -I -B -X utf8 scripts/codex_hooks.py install` và chủ repo duyệt trong `/hooks`.

| Hành vi đã đổi | Mã | Claude | Codex | agy |
|---|---|---|---|---|
| Chỉ xét tên file code trong script hoặc trên dòng gọi script | PASS-RUN | Có | Khi cài lại | Có |
| Mã slide trong chuỗi chữ không bị đòi design | GATE-DESIGN, STOP-LOOK | Có | Khi cài lại | Có |
| Test song song chỉ đạt khi đủ mọi bộ | PROOF-TEST | Có | Khi cài lại | Có |
| Nhắc cập nhật `tasks.md` cả khi code đổi qua script | STOP-TASKS | Có | Khi cài lại | Có |
| Đọc cả `spec.md` và `tasks.md` | GATE-SPEC | Có | Chưa, phải viết | Chưa, phải viết |
| Đọc lại tài liệu feature sau khi nén phiên | GATE-COMPACT | Có | Chưa, phải viết | Không áp dụng, agy không có sự kiện nén |
| Gộp research của yêu cầu mới vào một lời từ chối | GATE-ONCE | Có | Chưa, phải viết | Chưa, phải viết |
| Bỏ qua comment trong file do lệnh thiết lập sinh ra | STOP-HIDDEN | Có | Chưa, phải viết | Chưa, phải viết |
| Mục chờ chủ repo là `WAIT`, không phải `FAIL` | LIVE-MATCH, LIVE-TRUST | Không áp dụng | Có, trong doctor | Không áp dụng |

## Việc của lần đồng bộ

1. Viết bốn hành vi "Chưa" trong `scripts/codex_hooks.py` (agy kế thừa từ đó).
2. Bỏ các dòng tương ứng trong bảng ngoại lệ của constitution, và bỏ các nhánh chỉ dành cho Claude trong
   `scripts/hook_doctor.py`.
3. Cài lại hook Codex một lần. Chủ repo duyệt trong `/hooks`.
