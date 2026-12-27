# Bằng chứng từ log thật của hook Claude

Nguồn: sáu phiên Claude ngày 2026-12-27 trong `~/.local/state/mcsock-agent/log/`, 254 lần hook chạy tính tới 13:04.
Không lần nào thiếu dòng kết thúc hay ghi lỗi. Mã mới chạy từ khoảng 12:47; dòng có dấu (cũ) là bằng chứng của mã trước đó.

- **mẫu**: phiên `3f7ba42e`, chạy riêng để kiểm tra (T021), hoàn toàn bằng mã mới.
- **làm việc**: các phiên `b256e868`, `fc1cea84`, `28d67c9f`.

Tổng: 32 mã áp dụng cho Claude, gồm 14 đã thấy đủ, 6 thấy một phần, 3 mới chỉ thấy lúc báo nhầm, 1 bị sót, 8 chưa thấy.
Doctor có kịch bản giả lập cho mọi mã và đều đạt.

## Bốn việc bắt buộc (FR-010)

| Việc | Log của phiên mẫu |
|---|---|
| Từ chối vì thiếu bước | 13:02:45, nêu `karpathy-guidelines`, `ponytail`, research |
| Cho qua khi đủ bước | Cùng lệnh sửa, gửi lại sau khi làm đủ |
| Từ chối vì comment | 13:03:01, gửi lại nguyên lệnh thì được qua |
| Nhắc test khi kết thúc | 13:03:10, thiếu test và diff; 13:03:35 được kết thúc sau khi làm |

## Đã thấy đủ

| Mã | Bằng chứng |
|---|---|
| GATE-SKILL, GATE-RESEARCH | Mẫu 13:02:45 |
| GATE-REQUEST | Làm việc 09:40:16 (cũ), 13:02:08; gửi lại thì được qua |
| GATE-COMMENT | Mẫu 13:03:01 |
| START-STEPS | Mọi lần mở phiên, ví dụ mẫu 13:02:34 |
| PASS-READY | Mẫu, lần gửi lại sau 13:02:45 |
| PASS-DOC | Làm việc 12:35:50, 12:35:58, 12:38:45: ghi Markdown khi chưa đọc lại skill sau nén (cũ) |
| PASS-READ | Làm việc 12:54:32, khi chưa đọc lại skill sau nén |
| PASS-TEMP | Làm việc 12:54:42, 12:56:23, khi chưa đọc lại skill sau nén |
| STOP-CHECK | Mẫu 13:03:10 |
| STOP-HIDDEN | Làm việc 12:56:41: code sửa qua script trong thư mục tạm, bị nhắc thiếu hai skill |
| STOP-DOCTOR | Làm việc 11:55:18 và 12:15:23 doctor hỏng nên bị nhắc (cũ); 12:56:41 và 13:00:05 doctor chỉ còn `WAIT` nên không nhắc |
| STOP-DONE | Mẫu 13:03:35 |
| SAFE-SPEED | Kiểm tra trước lệnh lâu nhất 1,2 giây |

## Thấy một phần

| Mã | Đã thấy | Chưa thấy |
|---|---|---|
| GATE-COMPACT | 12:10:04, 12:40:10: đòi lại hai skill (cũ) | Đòi đọc lại `spec.md` và `tasks.md`: mới có từ 12:47, sau đó code chỉ đổi qua script tạm |
| GATE-ONCE | Mẫu 13:02:45: ba bước trong một lời từ chối | Gộp research của yêu cầu mới với bước khác: chưa gặp lại tình huống này |
| PASS-RUN | 12:55:45: chạy doctor khi chưa đọc lại skill | Lệnh vừa chạy test vừa có script ghi vào nơi không rõ; các lệnh từng bị chặn nhầm chỉ mới được phát lại |
| STOP-LOOP | 11:56:36, 12:16:40: không nhắc lại cùng trạng thái (cũ) | Giới hạn ba lần: chưa có chuỗi nhắc nào dài như vậy |
| SAFE-OUTPUT | Mọi lần chạy đều có quyết định, không lỗi | Log không ghi mã thoát |
| SAFE-LOG | Đủ dòng bắt đầu và kết thúc | Che mật khẩu thật: chưa có lệnh nào chứa. Ngược lại, chữ `pass: run` trong lời nhắc bị che nhầm thành `***` |

## Mới chỉ thấy lúc báo nhầm

| Mã | Báo nhầm | Hiện tại |
|---|---|---|
| GATE-GRAPH | 11:12:46, 11:30:43: lệnh chạy test và script không sửa code (cũ) | Đã sửa; chưa có phiên thật nào thiếu query mà sửa code ở project lớn |
| GATE-DESIGN | 12:08:55: mã slide nằm trong chuỗi chữ (cũ) | Đã sửa; chưa có việc design thật |
| STOP-LOOK | 12:34:09 (cũ), 12:56:41: mã slide trong chuỗi chữ | Đã sửa sau 12:56; chưa có việc design thật |

## Bị sót

**STOP-TASKS**: 13:02:38 lượt được kết thúc mà không nhắc, dù code hook đổi lúc 12:58, sau lần cập nhật `tasks.md` lúc 12:56,
và còn việc chưa đánh dấu. `stale_tasks` chỉ dựa vào lần sửa mà bước kiểm tra trước lệnh nhận ra. Code đổi qua một script
tạm thì không có dấu đó. Kịch bản doctor chỉ sửa trực tiếp nên không phát hiện.

Đã sửa sau đó: lúc kết thúc lượt, hook ghi dấu theo file mà Git cho thấy đã đổi. Doctor có thêm kịch bản này cho cả ba
agent. Chưa thấy lại trong log thật. Project không có Git vẫn chỉ dựa vào lần sửa thấy trước.

## Chưa thấy

| Mã | Vì sao |
|---|---|
| GATE-SPEC | Bản đòi cả hai file mới có từ 12:47; từ đó code của feature chỉ đổi qua script tạm |
| GATE-ICM | Không phiên nào tạo `CONTEXT.md` mới |
| GATE-UPSTREAM | Không phiên nào sửa thư mục upstream |
| PASS-MENTION | Không có commit hay lệnh tương tự khi đang thiếu bước |
| PROOF-FAILED | Không có lần đọc skill hoặc tìm kiếm nào bị lỗi rồi sửa code ngay |
| PROOF-TEST | Không phiên nào kết thúc bằng test hỏng hoặc bằng nhóm test song song làm bằng chứng |
| SAFE-INPUT | Claude Code chưa gửi dữ liệu hỏng lần nào |
| SAFE-INSTALL | Không cài hay gỡ trong ngày; `LIVE-MATCH` của Claude vẫn đạt |

## Thời gian (SC-006)

| Mốc | Đo được | Đạt |
|---|---|---|
| Trước lệnh, dưới 3 giây | Lâu nhất 1,2 giây | Có |
| Kết thúc lượt khi hook không đổi, dưới 2 giây | Khoảng 0,2 đến 0,9 giây; 2,7 đến 4,3 giây nếu Markdown hoặc JSON của repo này đổi | Không, ở trường hợp sau |
| Kết thúc lượt khi hook vừa đổi, dưới 30 giây | 26,3 đến 30,1 giây | Không, một lần vượt 0,1 giây |
