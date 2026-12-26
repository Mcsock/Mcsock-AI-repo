---
title: Codex collab
type: guide
description: Cài và dùng Codex từ Claude Code bằng plugin chính thức của OpenAI.
---

# Claude Code làm việc chung với Codex

## Inputs
- Reference: [Plugin openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc), [bảng giá và hệ số Fast](https://learn.chatgpt.com/docs/pricing).
- Reference: [Quy tắc chọn model](../personal-config/claude/CLAUDE.md), [cấu hình Codex mẫu](../personal-config/codex/config.template.toml).

Claude là agent chính. Codex review hoặc nhận việc trên cùng thư mục, dùng đăng nhập và `config.toml` của Codex CLI.

## Cài

Cần Node.js 18.18+ và tài khoản ChatGPT hoặc OpenAI API key.

1. Cài CLI. App desktop có sẵn `codex.exe` nhưng không đưa vào PATH, còn plugin gọi thẳng lệnh `codex`, nên vẫn phải cài riêng.

```powershell
npm install -g @openai/codex
codex login status
```

Nếu chưa đăng nhập, chạy `codex login`.

2. Cài plugin trong Claude Code:

```text
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

3. Đặt mặc định ở đầu `~/.codex/config.toml`. `priority` là Fast.

```toml
model = "gpt-6.3-astra"
model_reasoning_effort = "medium"
service_tier = "priority"
```

Agent Doctor không cài plugin và không ghi đè `config.toml` đang có.

## Chọn model

| Việc | Cờ |
|---|---|
| Nhẹ: sửa nhỏ, tra cứu, kiểm tra nhanh | `--model gpt-6.2-sol --effort high` |
| Bình thường | Không thêm cờ, dùng Astra 6.3 medium |
| Nặng hơn, như hai agent cùng code một việc | Cân nhắc `--model gpt-6.3-astra --effort high` |

Claude chọn mức khi giao việc; Codex không tự đổi model theo độ nặng. Gói ChatGPT Business dùng Fast theo giá Standard đến hết 31/12/2026, sau đó tốn gấp 2 với hai model trên.

## Dùng

| Lệnh | Tác dụng |
|---|---|
| `/codex:review [--base main] [--background]` | Review thay đổi, chỉ đọc |
| `/codex:adversarial-review <trọng tâm>` | Review phản biện thiết kế, chỉ đọc |
| `/codex:rescue [--model ...] [--effort ...] <việc>` | Giao Codex tìm lỗi hoặc sửa code. Mặc định được sửa file; ghi rõ "không sửa file" nếu chỉ cần phân tích |
| `/codex:status`, `/codex:result`, `/codex:cancel` | Theo dõi, lấy kết quả, hủy việc chạy nền |
| `/codex:transfer` | Chuyển phiên Claude sang Codex |

Một vòng làm chung: Claude viết code và chạy test, `/codex:review --background`, `/codex:result`, Claude kiểm chứng từng lỗi rồi mới sửa. Khi Claude bị kẹt thì dùng `/codex:rescue`.

## Lưu ý

- Hai agent dùng chung thư mục. Không để cả hai sửa cùng file một lúc.
- Lệnh review cần git repo.
- Review gate (`/codex:setup --enable-review-gate`) có thể lặp Claude/Codex rất lâu và tốn hạn mức. Để tắt, trừ khi đang ngồi theo dõi.
- Codex lưu chat ở `~/.codex/sessions`. Claude đọc được khi được yêu cầu; nội dung đọc sẽ được gửi tới Claude.
- Muốn mang thiết lập và chat từ Claude sang app Codex: **Settings > Import**.

## Check
`/codex:setup` báo sẵn sàng, rồi `/codex:rescue --wait Không đọc hay sửa file, chỉ trả lời CODEX_OK` trả về `CODEX_OK`.
