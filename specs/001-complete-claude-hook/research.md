# Research: Hoàn thiện hook Claude Code

Mọi nguyên nhân dưới đây đã tái hiện trên lệnh thật lấy từ transcript ngày 2026-12-27. Cách sửa R1, R2 và R4 mới
thử bằng mã nháp ngoài repo.

## R1. Vì sao lệnh chạy test bị đòi graphify (FR-001, FR-003, FR-004)

- **Nguyên nhân**: khi một script ghi file mà không rõ đích, `script_targets` lấy mọi tên file code trong cả
  lệnh làm "đích có thể". Với lệnh trong log, `test_codex_hooks.py`, `test_agy_hooks.py` và
  `scripts/rule_hooks.py` bị tính, dù chúng chỉ được chạy hoặc xem diff.
- **Decision**: chỉ tìm tên trong thân script và trên dòng gọi trình thông dịch chứa script đó.
- Chủ repo xác nhận cách này ngày 2026-12-27.
- **Giới hạn còn lại**: một script chỉ sửa Markdown nhưng có nhắc tên file code trong nội dung vẫn bị chặn khi thiếu
  bước. Đã gặp thật khi ghi kết quả `/speckit-clarify`. Dùng công cụ sửa file thì không gặp.
- **Rationale**: trên lệnh trong log, cách này không còn tên file code nào. Tên truyền qua tham số của script vẫn
  được thấy. Nếu code vẫn đổi, `Stop` so với bản chụp Git và phát hiện.
- **Alternatives considered**: bỏ hẳn việc đoán, bị loại vì để lọt nhiều lần sửa code thật hơn.

## R2. Vì sao sửa script test bị đòi hướng dẫn design (FR-002, FR-003)

- **Nguyên nhân**: tên thư viện và lệnh dàn trang được tìm trong toàn bộ chữ, kể cả chữ nằm trong chuỗi.
- **Decision**: với Python, bỏ nội dung chuỗi trước khi tìm, ở cả script chạy trực tiếp lẫn file được sửa. Xét
  thêm đúng một lớp: chuỗi mà script ghi ra có tự nó là mã tạo slide không. Không phân tích được cú pháp thì giữ
  cách tìm hiện nay.
- **Rationale**: bản nháp cho kết quả đúng ở cả ba trường hợp: chạy mã tạo slide thì chặn, ghi mã tạo slide ra
  file thì chặn, chuỗi lồng trong một file test thì cho qua. Mất 2 đến 3 ms.
- **Bằng chứng thêm**: khi lập plan này, `Stop` đòi xem ảnh design dù không có giao diện nào đổi, chỉ vì các script
  thử nháp có mã slide trong chuỗi. `STOP-LOOK` dùng chung phép nhận diện này nên phải có kịch bản riêng.
- **Giới hạn còn lại**: một script thử vừa chạy vừa chứa trọn mã slide trong một chuỗi vẫn bị coi là design, vì
  không phân biệt được với script ghi mã đó ra file. Với file chỉ được ghi, chuỗi bên trong không tính.
- **Alternatives considered**: đọc file script khi nó được chạy ở lệnh sau, bị loại vì sẽ đòi design mỗi lần chạy
  lại một script vẽ biểu đồ có sẵn. Đó là luật mới, ngoài phạm vi.

## R3. Doctor hỏng chỉ vì Codex chưa cài lại (FR-005, FR-006, FR-007)

- **Nguyên nhân**: `LIVE-MATCH [codex]` là `FAIL`, doctor thoát mã 1, nên `Stop` coi là hỏng và lần chạy đủ bộ
  không được tính là test đạt.
- **Decision**: thêm trạng thái `WAIT` cho `LIVE-MATCH` và `LIVE-TRUST` của Codex. Doctor thoát mã 0 khi không có
  `FAIL`. Mục `WAIT` luôn được in kèm việc cần làm.
- **Rationale**: chỉ chủ repo duyệt được hook Codex, và constitution đã cho phép báo "mục nào còn chờ chủ repo".
  Claude và agy vẫn `FAIL` khi bản cài lệch, vì ở đó bản lệch nghĩa là hook đang chạy sai.
- **Alternatives considered**: để `Stop` bỏ qua riêng dòng LIVE-MATCH, bị loại vì phải đọc chữ của doctor và
  lần chạy tay vẫn báo hỏng.

## R4. Test chạy song song không được tính (FR-015)

- **Nguyên nhân**, hai chỗ: lệnh gọi Python qua biến (`$P test_x.py`) không được nhận là chạy test, và dòng kết
  quả có nhãn (`r0:OK`) không khớp mẫu.
- **Decision**: thay biến trước khi nhận lệnh test. Bỏ nhãn đầu dòng rồi mới xét. Khi kết quả có nhãn, chỉ tính
  đạt nếu số dòng `OK` bằng số dòng `Ran` và không ít hơn số bộ test đếm được trong lệnh, vòng `for` nhân theo số
  phần tử. Không đếm được thì không tính.
- **Rationale**: một bộ chết trước khi in kết quả sẽ làm thiếu dòng và không lọt. Chỉ đếm `OK` thì không thấy.
- **Alternatives considered**: tin mã thoát của lệnh, bị loại vì `wait` không trả lỗi của tiến trình con.

## R5. Comment trong file do công cụ sinh ra (FR-014)

- **Nguyên nhân**: `Stop` tính mọi comment trong file mới, không biết file do ai tạo.
- **Decision**: bỏ qua comment của file mới có giờ ghi nằm giữa lệnh trước đó và một lệnh thiết lập project đã
  thành công (`specify init`, `npm create`, `cargo new`, `dotnet new`...), nếu chính lệnh đó không tự ghi file code
  nào. Test và diff vẫn được nhắc như thường.
- **Rationale**: áp dụng cho mọi công cụ, không phụ thuộc riêng Spec Kit.
- **Alternatives considered**: đọc danh sách file của Spec Kit, bị loại vì chỉ đúng cho một công cụ.

## R6. Hai lần từ chối liên tiếp (FR-008)

- **Nguyên nhân**: `refusal` chỉ xét yêu cầu mới sau khi mọi bước khác đã đủ.
- **Decision**: xét yêu cầu mới trước, rồi gộp vào cùng danh sách. Khi chỉ thiếu research cho yêu cầu mới, giữ
  nguyên cách hiện nay: từ chối một lần, gửi lại thì qua.
- **Alternatives considered**: gộp cả luật comment, bị loại vì comment không phải bước còn thiếu và cần gửi lại
  nguyên lệnh.

## R7. Đọc cả `spec.md` và `tasks.md` (FR-009)

- **Decision**: mỗi file là một bước riêng, chỉ đòi khi file tồn tại, dùng cách theo dõi file bắt buộc đang dùng
  cho `DESIGN.md`. Bỏ việc nhận `plan.md` và lệnh speckit. Sau khi phiên bị nén, cả hai
  file phải đọc lại, dùng cùng cách tính với hai skill (chủ repo chọn ngày 2026-12-27).
- **Rationale**: `tasks.md` xuất hiện sau thì tự thành bước mới, không cần xử lý riêng.
- **Alternatives considered**: một bước chung cho cả hai, bị loại vì không nói được còn thiếu file nào.

## R8. Phiên Claude thật (FR-010)

- **Kết quả kiểm tra**: Claude Code 2.1.358 đi kèm app có trên máy, nhưng gọi từ dòng lệnh thì chưa đăng nhập.
  [Tài liệu chính thức](https://code.claude.com/docs/en/headless) nói `claude -p` có chạy hook, trong khi
  [issue 40506](https://github.com/anthropics/claude-code/issues/40506) và
  [issue 71022](https://github.com/anthropics/claude-code/issues/71022) báo có lúc không.
- **Decision**: mở một phiên trong app trên project mẫu ở thư mục riêng, khi chủ repo đồng ý lúc tới bước đó. Đối
  chiếu log bằng `scripts/hook_audit.py`. Phiên này phải cho thấy đủ bốn việc trong FR-010. Mã còn lại lấy từ log
  dùng hằng ngày.
- **Rationale**: đây là cách chủ repo dùng hằng ngày, không cần đăng nhập thêm, và không vướng điểm còn mâu thuẫn
  của `claude -p`.
- **Alternatives considered**: `claude -p`, để dự phòng nếu chủ repo tự đăng nhập dòng lệnh.
- Phiên đang làm việc này cũng là phiên thật. Log của nó đã có GATE-REQUEST, GATE-SKILL, STOP-CHECK, STOP-HIDDEN
  và STOP-DOCTOR.

## R9. Ảnh hưởng tới Codex và agy (FR-011, FR-013)

- R1, R2, R4 nằm trong hàm dùng chung: agy đổi ngay, Codex đổi khi cài lại.
- R3 chỉ ở doctor. R5, R6, R7 chỉ ở phần của Claude.
- **Decision**: giữ chữ ký hàm dùng chung tương thích, chạy đủ test của cả ba agent sau mỗi bước, và ghi bảng đồng
  bộ trong `specs/001-complete-claude-hook/sync.md`.
