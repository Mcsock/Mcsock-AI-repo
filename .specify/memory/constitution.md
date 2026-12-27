# Mcsock Hooks Constitution

Một bộ luật gọn 17 mã cho cả ba agent. Mỗi mã in đậm là một điều kiểm được.

- **Claude Code**: `scripts/claude_hooks.py`, cũng là phần lõi. **Codex**: `scripts/codex_hooks.py`. **Antigravity CLI**: `scripts/agy_hooks.py`.
- `scripts/rule_hooks.py` giữ phần kiểm tra dùng chung. Không có mã nào ngoài danh sách này.
- Bộ test của từng agent MUST chạy cùng một bộ kịch bản cho mọi mã. Khác biệt chỉ nằm ở bảng cuối mục luật.

## Core Principles

Bốn nguyên tắc: chỉ ép luật không có ngoại lệ và máy kiểm được; không đoán lệnh shell sẽ ghi gì mà xem Git cuối
lượt; đưa sẵn thứ cần đọc thay vì chặn; mỗi lượt nhắc nhiều nhất một lần.

### I. Đưa sẵn thứ cần đọc

- **START-SKILL**: khi mở phiên, `/clear` và sau khi nén, nội dung `karpathy-guidelines` và `ponytail` MUST có trong phiên.
  Subagent có thể viết code cũng MUST nhận. Quá giới hạn độ dài thì MUST nêu tên skill cần nạp.
- **START-NOTES**: hook MUST nhắc một dòng cho mỗi thứ có thật: `PROGRESS.md`, feature Spec Kit còn việc mở, graph của
  graphify, tài liệu design. Không có thì MUST NOT nhắc.

### II. Research trước khi code

- **GATE-RESEARCH**: sửa file code bằng công cụ sửa file khi yêu cầu này chưa tra gì ngoài code của project MUST bị từ chối,
  kể cả khi gửi lại y nguyên. Dòng `Nguồn cũ:` nêu đúng một nguồn đã tra trong phiên MUST được tính là đủ. Lần tra bị
  lỗi MUST NOT được tính.
- **GUARD-UPSTREAM**: công cụ sửa file MUST NOT đụng được vào thư mục upstream. File upstream đổi bằng cách khác MUST bị nêu
  tên cuối lượt.

### III. Cuối lượt

- **STOP-TEST**: code đổi mà sau lần đổi cuối không thấy test đạt MUST bị nhắc. Test đang chạy nền thì chờ, không nhắc.
- **STOP-COMMENT**: comment hoặc docstring mới trong code đổi ở lượt đó MUST bị nhắc. Comment có sẵn thì không.
- **STOP-SOURCE**: code đổi, kể cả qua script, mà không có research, hoặc câu trả lời cuối thiếu `Nguồn:` hay `Edge case:`,
  MUST bị nhắc.
- **STOP-ICM**: trong repo này, `.md` hoặc `.json` đổi thì MUST chạy `check-icm.ps1` và báo khi hỏng.
- **STOP-ONCE**: mọi thứ còn thiếu MUST nằm trong một lời nhắc, và mỗi yêu cầu MUST chỉ bị nhắc một lần.
- **STOP-SILENT**: lượt không đổi gì MUST được im lặng. Thứ chủ repo đổi giữa hai yêu cầu MUST NOT bị tính cho agent.

### IV. Hỏng thì không phá việc

- **SAFE-OUTPUT**: mỗi lần chạy MUST kết thúc với mã 0 và in ra đúng định dạng JSON của agent đó, hoặc
  không in gì. Khi hook tự hỏng, lỗi MUST hiện ở cảnh báo hoặc stderr.
- **SAFE-INPUT**: dữ liệu vào hỏng MUST NOT biến thành lệnh từ chối, và MUST được ghi vào log là lỗi.
- **SAFE-SPEED**: kiểm tra trước một lần sửa, khi máy không chạy việc khác, MUST xong dưới 3 giây.
- **SAFE-LOG**: mỗi lần chạy MUST có dòng bắt đầu và dòng kết thúc trong log. Token và mật khẩu ở dạng
  đã biết trong lệnh MUST được che. Trích đoạn comment MUST NOT vào log.
- **SAFE-INSTALL**: cài và gỡ MUST giữ nguyên hook và cài đặt khác của người dùng.

### V. Bản đang chạy phải là bản đã kiểm

- **LIVE-MATCH**: lệnh, bộ lọc công cụ, thời hạn và bản sao script đang đăng ký cho từng agent MUST
  giống hệt bản mà mã nguồn hiện tại cài ra, MUST đang bật, và với Claude MUST NOT chạy chung với bộ cũ.
- **LIVE-TRUST**: cả sáu hook Codex MUST ở trạng thái `trusted` và đang bật. Codex bỏ qua hook chưa
  duyệt mà không báo lỗi.

Chỉ chủ repo duyệt được hook Codex, nên khi hai mã này chưa đạt ở Codex, doctor MUST báo là `WAIT`: vẫn hiện,
kèm việc cần làm, nhưng không tính là hỏng. Với Claude và agy, và khi chính lần kiểm tra bị hỏng, MUST vẫn là
`FAIL`.

### VI. Khác biệt được phép

| Agent | Khác | Lý do |
|---|---|---|
| Claude | GUARD-UPSTREAM chặn bằng quyền trong `.claude/settings.json`; Codex và agy chặn trong hook | Codex và agy không có luật quyền tương đương |
| Codex, agy | Không đọc được transcript thì GATE-RESEARCH cho qua và ghi `blind` vào log | Không chặn khi thiếu dữ liệu |
| Codex | STOP-TEST không biết test đang chạy nền | Sự kiện `Stop` của Codex không có danh sách này |
| agy | START-SKILL không chạy lại sau khi nén phiên | agy không có sự kiện nén |
| agy, lượt Claude giao (`<run_permissions>`) | Bỏ GATE-RESEARCH, STOP-SOURCE, STOP-ICM. Lượt chỉ đọc thì bỏ mọi mã STOP | Lượt này không có mạng, Claude lo các bước đó |

Thêm một mã mới chỉ khi cùng một lỗi thật xảy ra hai lần. Mã nào nhắc nhầm quá nửa số lần thì bỏ.

## Giới hạn an toàn

- Doctor MUST chỉ ghi vào thư mục tạm của chính nó. Nó MUST NOT sửa cấu hình, trạng thái hay log thật
  của agent nào. LIVE-TRUST mở chính `codex app-server` để hỏi, nên Codex có thể tự ghi log và state của nó
  như mỗi lần mở. Python có thể ghi `__pycache__` cạnh mã nguồn.
- Không agent nào được tự sửa `trusted_hash` hay tự duyệt hook trong Codex. Việc duyệt là của chủ repo.
- Hook MUST NOT ghi nội dung file hay nội dung chat vào log.
- Hook là hàng rào nhắc việc, không phải ranh giới bảo mật. Giới hạn đã biết ghi trong tài liệu hook,
  không ghi ở đây.

## Quy trình khi đổi mã hook

1. Đọc constitution này. Nếu hành vi mới chưa có mã, sửa constitution trước.
2. Viết test cho thấy lỗi, rồi mới sửa mã. Đổi phần lõi hoặc phần dùng chung thì test cả ba agent.
3. Chạy `python -X utf8 scripts/hook_doctor.py`. Kết quả MUST không còn mục `FAIL` về hành vi.
4. Nếu `LIVE-MATCH` là `FAIL` hoặc `WAIT`, báo chủ repo để cài lại. Với Codex, chủ repo duyệt lại trong `/hooks`.
5. Chạy doctor lần nữa. Chỉ được báo là xong khi mọi mục đều đạt, hoặc nói rõ mục nào còn chờ chủ repo.

## Governance

Constitution này đứng trên tài liệu hook và mã hook. Khi mâu thuẫn, sửa tài liệu hoặc mã.

- **Sửa đổi**: chỉ theo yêu cầu của chủ repo. Thêm hoặc bỏ một mã MUST đi cùng test tương ứng trong `scripts/test_claude_hooks.py`.
- **Phiên bản**: MAJOR khi bỏ hoặc đổi nghĩa một mã, MINOR khi thêm mã hoặc mục, PATCH khi chỉ sửa chữ.
- **Tuân thủ**: mỗi lần đổi mã hook MUST kèm kết quả doctor. Nới lỏng một luật để doctor đạt là vi phạm.

**Version**: 4.0.0 | **Ratified**: 2026-12-27 | **Last Amended**: 2026-12-27
