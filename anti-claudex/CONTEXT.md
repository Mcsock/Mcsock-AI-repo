---
title: anti-claudex
type: contract
description: Claude Code giao việc và nhờ Codex, Gemini (Antigravity) audit chéo.
---

# anti-claudex: Antigravity + Claude Code + Codex

## Inputs
- Reference: [codex.md](codex.md) để giao việc cho Codex, [gemini.md](gemini.md) để giao việc cho Gemini. Chỉ mở file cần dùng.

Claude Code là agent chính. Codex và Gemini (qua Antigravity CLI `agy`) nhận việc trong cùng thư mục rồi trả kết quả về cho Claude. Chỉ cần một chiều: Claude có hạn mức dài nhất nên giữ ngữ cảnh và điều phối, còn Codex và Gemini audit chéo hoặc nhận việc như subagent.

| Chiều | Cách gọi |
|---|---|
| Claude → Codex | `/codex:...`, plugin của OpenAI |
| Claude → Gemini | `/gemini:...`, plugin trong [gemini-plugin-cc](gemini-plugin-cc/README.md) |
| Codex, Gemini → Claude, Codex ↔ Gemini | Không nối, có chủ đích. Cần hỏi thêm về việc đã giao thì Claude dùng `rescue --resume` |

## Khi nào gọi

| Lúc nào | Gọi gì |
|---|---|
| Thay đổi nhỏ | Claude tự kiểm tra |
| Trước khi commit thay đổi đáng kể | `/codex:review` hoặc `/gemini:review` |
| Phần rủi ro: đăng nhập, dữ liệu, tiền, thiết kế lớn | `adversarial-review` của cả hai; xem trước lỗi cả hai cùng báo |
| Claude bị kẹt hoặc có việc tách riêng được | `/codex:rescue` hoặc `/gemini:rescue` |

## Quy tắc chung

- Không để hai agent sửa cùng một file một lúc.
- Claude kiểm chứng từng lỗi Codex hoặc Gemini báo rồi mới sửa.
- Để review gate của cả hai plugin tắt.
- Chỉ gọi CLI chính thức bằng đăng nhập của chính chủ. Không dùng proxy, không chép token, không xoay tài khoản.

## Check
`/codex:setup` và `/gemini:setup` đều báo sẵn sàng.
