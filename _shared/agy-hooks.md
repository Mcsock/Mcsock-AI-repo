---
title: Antigravity hooks
type: guide
description: Cài đặt, hành vi và giới hạn của hook cho Antigravity CLI (agy) trên Windows.
---

# Hook Antigravity CLI

## Inputs
- Reference: [Bộ xử lý agy](../scripts/agy_hooks.py), [phần dùng chung với Codex](../scripts/codex_hooks.py), [test](../scripts/test_agy_hooks.py).
- Reference: [Tài liệu hook của Google](https://antigravity.google/docs/hooks).

Rule giống [hook Codex](codex-hooks.md). Trang này chỉ ghi phần khác.

## Cài và gỡ

```powershell
python -I scripts/agy_hooks.py install
python -I scripts/agy_hooks.py uninstall
```

Bộ cài gộp nhóm `mcsock-rules` vào `~/.gemini/config/hooks.json`, sao lưu file cũ và giữ các nhóm khác. agy không bắt duyệt hook. Lệnh trỏ thẳng vào repo này, nên sửa mã hook có hiệu lực ngay. Cài lại sau khi di chuyển repo, đổi Python hoặc đổi danh sách công cụ cần theo dõi.

## Chạy qua `/gemini:...`

Prompt của plugin bắt đầu bằng `<run_permissions>`, hook dựa vào đó để nhận ra lượt được Claude giao. Lượt này không có mạng và không đọc được file ngoài project (trừ skill toàn cục), nên hook bỏ những bước không làm được.

| Bước | agy chạy thường | Claude giao, được sửa file | Claude giao, chỉ đọc |
|---|---|---|---|
| Đọc hai skill, không thêm comment, không sửa upstream | Có | Có | Có |
| `spec.md`, `DESIGN.md` của project | Có | Có | Có |
| Research, Graphify, hướng dẫn design, xem ảnh | Có | Không, Claude lo | Không |
| Test và diff lúc kết thúc | Có | Có | Không |
| Kiểm tra ICM của repo này lúc kết thúc | Có | Không, Claude lo | Không |

## Khác với Codex

- Sự kiện từ subagent có `lastUserInput` rỗng, nên việc nhận ra lượt được giao dựa vào phiên gốc. Dấu này được làm mới mỗi lần gọi `invoke_subagent`. Subagent kết thúc thì không bị kiểm tra; phiên gốc kiểm tra thay. Research của subagent được tính cho yêu cầu đang làm.
- Phiên gốc gửi `Stop` ngay khi subagent còn đang chạy, nên không được xóa dấu lượt được giao ở `Stop`.
- `error` vẫn rỗng khi lệnh shell thất bại. Hook đọc mã thoát trong `Command exited with code N.`. Lệnh chạy nền chỉ được tính khi đã xong.
- Hook chỉ nhắc tiếp khi lượt kết thúc bình thường (`NO_TOOL_CALL`), không nhắc sau lỗi, hủy hoặc hết giới hạn.
- Hook lỗi hoặc quá giờ thì agy cho qua.
- Đọc skill dưới 50 dòng (`EndLine`) không được tính.

## Giới hạn

- agy không có sự kiện compact, nên hook không bắt đọc lại skill sau khi phiên bị nén.
- Claude đã chuyển sang [bộ gọn](rule-hooks.md). agy vẫn dùng bộ cũ trong `rule_hooks.py` tới khi chủ repo cho đồng bộ.
- Research được ghi nhận qua `search_web`, `read_url_content`, công cụ MCP tra cứu, trình duyệt MCP mở trang ngoài, lệnh shell và việc đọc mã nguồn thư viện đã cài. Khi chạy thường mà phiên chưa có research nào thì sửa code bị chặn cho tới khi có. Ở yêu cầu mới trong cùng phiên thì chỉ bị chặn một lần.
- Chưa thử thật: `read_url_content` (agy CLI 1.6.4 báo không có công cụ này), công cụ Canva, Figma, Google Slides trong agy và app Antigravity.

## Check

Chạy [hook doctor](rule-hooks.md#hook-doctor) sau mỗi lần đổi mã hook. Kết quả ngày 27/12/2026, agy 1.6.4: các phiên thật (sửa code qua plugin, dừng khi chưa test, giao cho subagent, chạy thường trong sandbox, subagent research rồi phiên gốc sửa code, và hai phiên dùng bản cài toàn cục) đều xong và không bị kẹt. Log chung với hai hook kia, xem [Log and audit](rule-hooks.md#log-and-audit).

```powershell
python -X utf8 scripts/hook_doctor.py
```
