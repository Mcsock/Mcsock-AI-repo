---
title: anti-claudex
type: contract
description: Cách Antigravity, Claude Code và Codex giao việc cho nhau.
---

# anti-claudex: Antigravity + Claude Code + Codex

## Inputs
- Reference: [codex.md](codex.md) để giao việc cho Codex, [gemini.md](gemini.md) để giao việc cho Gemini. Chỉ mở file cần dùng.

Claude Code là agent chính. Codex và Gemini (qua Antigravity CLI `agy`) nhận việc trong cùng thư mục rồi trả kết quả về cho Claude.

| Chiều | Cách gọi | Trạng thái |
|---|---|---|
| Claude → Codex | `/codex:...`, plugin của OpenAI | Dùng được |
| Claude → Gemini | `/gemini:...`, plugin trong [gemini-plugin-cc](gemini-plugin-cc/README.md) | Dùng được |
| Codex ↔ Gemini | Chưa nối trực tiếp, đi qua Claude | Chưa làm |
| Codex, Gemini → Claude | Chỉ trả kết quả, không tự giao việc cho Claude | Chưa làm |

## Quy tắc chung

- Không để hai agent sửa cùng một file một lúc.
- Claude kiểm chứng từng lỗi Codex hoặc Gemini báo rồi mới sửa.
- Để review gate của cả hai plugin tắt.
- Chỉ gọi CLI chính thức bằng đăng nhập của chính chủ. Không dùng proxy, không chép token, không xoay tài khoản.

## Check
`/codex:setup` và `/gemini:setup` đều báo sẵn sàng.
