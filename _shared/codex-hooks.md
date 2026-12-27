---
title: Codex hooks
type: guide
description: Cài, duyệt, hành vi và giới hạn của hook Codex trên Windows.
---

# Hook Codex

## Inputs
- Reference: [Bộ xử lý Codex](../scripts/codex_hooks.py), [phần lõi chung với Claude](../scripts/claude_hooks.py), [test Codex](../scripts/test_codex_hooks.py).
- Reference: [Tài liệu hook của OpenAI](https://learn.chatgpt.com/docs/hooks).

Cùng [bộ luật gọn](rule-hooks.md) với Claude Code. Trang này chỉ ghi phần khác.

## Cài, duyệt và gỡ

```powershell
python -I -B -X utf8 scripts/codex_hooks.py install
```

1. Mở Codex, gõ `/hooks` và duyệt cả sáu mục trỏ tới `mcsock-hooks/<version>/codex_hooks.py`. Trong app Codex Desktop, duyệt ở `codex://settings` > Hooks > User config. **Chưa duyệt thì Codex bỏ qua hook mà không báo lỗi.**
2. Mở phiên mới.
3. Cài và duyệt lại sau khi đổi mã hook, Python hoặc vị trí repo. [Hook doctor](rule-hooks.md#hook-doctor) kiểm cả bản đã cài lẫn trạng thái duyệt.

Bộ cài gộp sáu mục vào `$CODEX_HOME/hooks.json` (mặc định `~/.codex/hooks.json`), sao lưu file cũ và giữ hook khác. Bản chạy là ba file Python chép vào thư mục theo hash, kèm `repo.txt` lưu vị trí repo. Không sửa bản chép. Không sửa hash trust. Gỡ bằng `python -I -B -X utf8 scripts/codex_hooks.py uninstall`.

## Khác với Claude Code

| Sự kiện | Phần khác |
|---|---|
| SessionStart, SubagentStart, UserPromptSubmit | Không khác |
| PreToolUse | Chỉ gắn vào `apply_patch`. Xét từng file trong patch. Từ chối cả file upstream, vì Codex không có luật quyền tương đương |
| PostToolUse | Chỉ ghi nhận bằng chứng: lần tra cứu và kết quả test, vào `mcsock-hooks/state`. Không giữ nội dung file hay chat, bí mật dạng đã biết được che |
| Stop | Lời nhắc dùng `decision: block`, vì Codex không nhận `additionalContext` ở sự kiện này |

Web search dựng sẵn không đi qua hook công cụ, nên hook đọc transcript của phiên để tìm bản ghi `web.search` có kết quả và dòng `Nguồn cũ:`. File 19 MB mất 0,3 giây.

## Giới hạn

- OpenAI không cam kết giữ định dạng transcript. Gặp định dạng lạ hoặc không đọc được thì hook cho sửa và ghi `blind` vào log.
- Codex gửi output mà không kèm mã thoát, nên test hỏng được nhận biết qua nội dung output. Công cụ test báo lỗi theo cách lạ có thể lọt.
- Test đang chạy nền không được nhận ra, nên có thể bị nhắc một lần.
- Giới hạn chung ở [rule-hooks.md](rule-hooks.md#limits).

## Check

```powershell
python -X utf8 scripts/hook_doctor.py
```

Ngày 27/12/2026, Codex 0.180.0, chủ repo đã duyệt cả sáu hook. Năm lượt `codex exec` thật trong hai phiên:

- Yêu cầu mới: Codex đọc mã nguồn thư viện chuẩn trước, sửa được ngay, test đạt được ghi nhận.
- Cố tình sửa khi chưa tra: bị từ chối, dùng web search dựng sẵn rồi sửa lại thì được qua.
- Làm tiếp trong phiên cũ: qua nhờ dòng `Nguồn cũ:`.
- Bị cấm chạy test: được nhắc đúng một lần, nêu lý do rồi kết thúc.
- `hook_audit.py` không báo nghi vấn nào ở bốn lượt đầu.

Chưa thấy trong phiên thật: subagent, nén phiên và app Codex Desktop.
