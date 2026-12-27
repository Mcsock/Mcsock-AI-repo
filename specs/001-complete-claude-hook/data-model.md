# Data Model: Hoàn thiện hook Claude Code

Không có cơ sở dữ liệu. Đây là các dữ liệu mà hook và doctor dùng để quyết định.

## Bước còn thiếu

| Trường | Ý nghĩa | Quy tắc |
|---|---|---|
| tên | skill, research, graphify, design, hoặc một file phải đọc | Mỗi file của feature là một bước riêng |
| đã làm | có lần gọi thành công trong transcript | Lần gọi lỗi không tính |
| câu nhắc | việc cần làm | Mọi bước thiếu nằm trong cùng một lời từ chối |

Một file của feature: **không tồn tại** (không đòi) → **chưa đọc** (từ chối) → **đã đọc** (cho qua). Khi `tasks.md`
được tạo, nó chuyển từ trạng thái đầu sang trạng thái hai. Khi phiên bị nén, file **đã đọc** trở lại **chưa đọc**.

## Đích ghi của một lệnh

| Loại | Nguồn | Khi thiếu bước |
|---|---|---|
| chắc chắn | công cụ sửa file, chuyển hướng, đích ghi rõ trong script | Từ chối |
| có thể | tên file code trong thân script hoặc trên dòng gọi script, khi không rõ script ghi vào đâu | Từ chối |
| chỉ nhắc tới | tên ở phần khác của lệnh | Cho qua, `Stop` kiểm lại |

## Kết quả một mục doctor

| Trạng thái | Nghĩa | Ảnh hưởng mã thoát |
|---|---|---|
| PASS | đạt | không |
| SKIP | agent không có trên máy | không |
| WAIT | chỉ chủ repo làm được, chỉ dùng cho LIVE-MATCH và LIVE-TRUST của Codex | không |
| FAIL | hành vi sai, hoặc kiểm tra tự hỏng | thoát mã 1 |

## Kết quả một lần chạy test

| Kết quả | Khi nào |
|---|---|
| đạt | có dấu hiệu đạt, không có dấu hiệu hỏng. Khi có nhãn, đủ số bộ |
| hỏng | có dấu hiệu hỏng. Xóa kết quả đạt trước đó |
| không rõ | kết quả bị giấu, thiếu bộ, hoặc không đếm được số bộ. Không đổi kết quả trước đó |

## File sinh ra

File mới, giờ ghi nằm trong khoảng của một lệnh thiết lập project đã thành công, và lệnh đó không tự ghi file code
nào. Chỉ được miễn phần comment. Khi Claude sửa file này về sau, giờ ghi đổi và quyền miễn mất.
