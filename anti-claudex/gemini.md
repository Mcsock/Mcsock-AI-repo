---
title: Gemini collab
type: guide
description: Cài và dùng Gemini từ Claude Code qua Antigravity CLI chính thức.
---

# Claude Code làm việc chung với Gemini

## Inputs
- Reference: [README của plugin](gemini-plugin-cc/README.md) cho quyền hạn và khác biệt với plugin Codex.
- Reference: [Antigravity CLI](https://antigravity.google/docs/cli/install), [chế độ headless](https://antigravity.google/docs/cli/headless).

Plugin `gemini` chuyển từ [openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc) 1.0.6. Nó chỉ chạy `agy` nguyên bản của Google.

## Cài

Cần Node.js 18.18+ và tài khoản Google dùng được Antigravity.

1. Cài `agy` theo trang của Google, mở terminal mới, chạy `agy` và tự đăng nhập.
2. Cài plugin trong Claude Code, thay `<MCSOCK_REPO>` bằng đường dẫn repo này:

```text
/plugin marketplace add <MCSOCK_REPO>/anti-claudex/gemini-plugin-cc
/plugin install gemini@local-gemini
/reload-plugins
/gemini:setup
```

Claude Code đọc plugin thẳng từ thư mục này. Di chuyển repo thì phải thêm lại marketplace. Agent Doctor không cài `agy` và plugin.

## Dùng

| Lệnh | Tác dụng |
|---|---|
| `/gemini:review [--base main] [--background]` | Review thay đổi, chỉ đọc |
| `/gemini:adversarial-review <trọng tâm>` | Review phản biện thiết kế, chỉ đọc |
| `/gemini:rescue [--model ...] [--effort ...] <việc>` | Giao Gemini tìm lỗi hoặc sửa code. Mặc định được sửa file |
| `/gemini:status`, `/gemini:result`, `/gemini:cancel` | Theo dõi, lấy kết quả, hủy việc chạy nền |

`agy models` liệt kê tên model.

## Lưu ý

- Khi sửa code, Gemini chỉ sửa trong project (và thư mục Temp), chạy lệnh trong sandbox không có mạng. Việc cần cài gói hay tải file thì Claude làm.
- `agy` dừng cả lượt chạy khi thiếu quyền. Plugin báo lỗi và giữ những gì đã sửa.
- [Hook của agy](../_shared/agy-hooks.md) cũng chạy trong lượt gọi từ plugin.
- Google cho phép công cụ khác chạy `agy` nguyên bản, nhưng cấm dùng token của nó trong phần mềm khác hoặc biến nó thành proxy.

## Check
`/gemini:setup` báo sẵn sàng. Chạy test: `npm test` trong `gemini-plugin-cc/`.
