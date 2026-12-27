# Contract: lời của hook và kết quả của doctor

Định dạng JSON gửi cho Claude Code không đổi. Phần dưới là những gì người và agent đọc được.

## Lời từ chối trước khi sửa

- Mỗi bước còn thiếu là một dòng `- `. Khi yêu cầu mới chưa có research và còn bước khác thiếu, research cũng là một
  dòng trong danh sách này.
- Với feature Spec Kit, mỗi file còn thiếu là một dòng, có đường dẫn đầy đủ của file.
- Khi chỉ thiếu research cho yêu cầu mới, lời hiện nay giữ nguyên: gửi lại nguyên lệnh thì được qua.

## Kết quả doctor

```text
WAIT LIVE-MATCH [codex]: <điều lệch>: <việc chủ repo cần làm>
FAIL <MÃ> [<agent>]: <lý do>
hook doctor: <n> passed, <n> failed, <n> waiting, <n> skipped in <s> s
```

| Có FAIL | Có WAIT | Mã thoát | `Stop` |
|---|---|---|---|
| không | không | 0 | không nhắc |
| không | có | 0 | không nhắc |
| có | bất kỳ | 1 | nhắc, kèm các dòng FAIL |

Doctor chạy quá giờ hoặc không chạy được thì `Stop` nhắc `could not run`.
