# Quickstart: kiểm tra feature này

Chạy từ thư mục gốc của repo, trên Windows, có Git và Python 3.12 trở lên.

## 1. Toàn bộ kiểm tra

```powershell
python -X utf8 scripts/hook_doctor.py
```

Kỳ vọng: 0 failed. Trước khi đồng bộ, `LIVE-MATCH [codex]` là `WAIT` và mã thoát là 0. Thời gian khoảng một phút.

## 2. Các trường hợp chính

| Trường hợp | Kỳ vọng | Yêu cầu |
|---|---|---|
| Chạy test, ghi ra thư mục tạm, chưa query graphify | Qua | FR-001 |
| Script ghi vào file code của project nhận qua tham số, chưa đủ bước | Từ chối | FR-003 |
| Sửa file test có mã tạo slide trong chuỗi | Không đòi design | FR-002 |
| Chạy mã tạo slide, hoặc ghi mã đó ra file | Đòi design | FR-003 |
| Doctor chỉ còn WAIT, đã test và xem diff | Kết thúc được | FR-006 |
| Yêu cầu mới sau khi nén phiên | Một lời từ chối nêu đủ | FR-008 |
| Mới đọc `spec.md`, đã có `tasks.md` | Từ chối, nêu `tasks.md` | FR-009 |
| Đã đọc cả hai file, phiên vừa bị nén | Từ chối tới khi đọc lại cả hai | FR-009 |
| Công cụ thiết lập sinh file có comment | Không đòi xóa comment | FR-014 |
| Bốn bộ test song song, một bộ không in kết quả | Không tính là đạt | FR-015 |

Chi tiết lời nhắc và mã thoát: [contract](contracts/hook-and-doctor.md).

## 3. Phiên Claude thật

1. Tạo một project Git mẫu ngoài repo, có một file Python và một test.
2. Mở một phiên Claude trong app tại đó, giao việc: sửa hàm, thêm comment, rồi kết thúc khi chưa test.
3. Soát log:

```powershell
python -X utf8 scripts/hook_audit.py 1
```

Kỳ vọng: log có lần lượt từ chối vì thiếu bước, cho qua, từ chối vì comment, nhắc test. Không có mục `NOHOOK`,
`CRASH` hay `CUT` cho phiên đó.
