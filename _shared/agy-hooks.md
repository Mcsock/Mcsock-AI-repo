---
title: Antigravity hooks
type: guide
description: Cài đặt, hành vi và giới hạn của hook cho Antigravity CLI (agy) trên Windows.
---

# Hook Antigravity CLI

## Inputs
- Reference: [Bộ xử lý agy](../scripts/agy_hooks.py), [phần dùng chung với Codex](../scripts/codex_hooks.py), [test](../scripts/test_agy_hooks.py).
- Reference: [Tài liệu hook của Google](https://antigravity.google/docs/hooks).

Cùng [bộ luật gọn](rule-hooks.md) với Claude Code. Trang này chỉ ghi phần khác.

## Cài và gỡ

```powershell
python -I scripts/agy_hooks.py install
python -I scripts/agy_hooks.py uninstall
```

Bộ cài gộp nhóm `mcsock-rules` vào `~/.gemini/config/hooks.json`, sao lưu file cũ và giữ các nhóm khác. agy không bắt duyệt hook. Lệnh trỏ thẳng vào repo này, nên sửa mã hook có hiệu lực ngay. Cài lại sau khi di chuyển repo, đổi Python hoặc đổi danh sách công cụ cần theo dõi.

## Chạy qua `/gemini:...`

Prompt của plugin bắt đầu bằng `<run_permissions>`, hook dựa vào đó để nhận ra lượt được Claude giao. Lượt này không có mạng.

| Luật | agy chạy thường | Claude giao, được sửa file | Claude giao, chỉ đọc |
|---|---|---|---|
| Đưa sẵn hai skill, không sửa upstream | Có | Có | Có |
| Research trước khi code, `Nguồn:` và `Edge case:` | Có | Không, Claude lo | Không |
| Test và comment lúc kết thúc | Có | Có | Không |
| Kiểm tra ICM của repo này | Có | Không, Claude lo | Không |

## Khác với Claude Code

- Không có sự kiện "yêu cầu mới". Hook dùng `PreInvocation` với `invocationNum` 0 và so `lastUserInput`, vì sự kiện này cũng chạy khi agy thức dậy sau subagent.
- `SessionStart` chạy cho cả subagent, nên subagent cũng nhận hai skill. Không phân biệt được subagent chỉ đọc.
- Subagent kết thúc thì không bị kiểm tra; phiên gốc kiểm tra thay. Research của subagent được tính.
- Phiên gốc gửi `Stop` cả khi subagent hoặc lệnh nền còn chạy (`fullyIdle` là false). Lần đó hook bỏ qua, lần sau mới kiểm.
- Hook chỉ nhắc khi lượt kết thúc bình thường (`NO_TOOL_CALL`), không nhắc sau lỗi, hủy hoặc hết giới hạn.
- Câu trả lời cuối được đọc từ transcript. Nếu chưa kịp ghi thì không đòi `Nguồn:` và `Edge case:`.
- File upstream bị từ chối ngay trong hook, vì agy không có luật quyền tương đương.
- `error` vẫn rỗng khi lệnh shell thất bại, nên hook đọc mã thoát trong `Command exited with code N.`.

## Giới hạn

- agy không có sự kiện nén phiên, nên hai skill không được đưa lại sau khi nén.
- Chưa thử thật: `read_url_content` (agy CLI 1.6.4 báo không có công cụ này) và app Antigravity.
- Giới hạn chung ở [rule-hooks.md](rule-hooks.md#limits).

## Check

Ngày 27/12/2026, agy 1.6.4, ba lượt thật với bộ gọn, thêm hai lượt chỉ để ghi lại sự kiện:

- Yêu cầu mới: agy tự search rồi sửa code, được qua ngay.
- Yêu cầu làm tiếp: lần sửa đầu bị từ chối vì chưa tra, agy ghi `Nguồn cũ:` nêu nguồn đã tra, lần sau được qua.
- Cuối lượt chưa chạy test: bị nhắc đúng một lần rồi kết thúc, không kẹt. Câu trả lời có đủ `Nguồn:` và `Edge case:`.
- Thứ tự sự kiện khi có subagent đúng như mô tả ở trên.

Chưa thấy trong phiên thật: test đạt được ghi nhận, vì chế độ `-p` không cho chạy lệnh shell. Lượt giao từ Claude mới chạy bằng sự kiện giả lập.

```powershell
python -X utf8 scripts/hook_doctor.py
```
