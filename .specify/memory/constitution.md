# Mcsock Hooks Constitution

Hai bộ luật, mỗi mã in đậm là một điều kiểm được:

- **Claude Code** (`scripts/claude_hooks.py`): bộ gọn 15 mã ở mục "Claude Code" bên dưới.
  `scripts/test_claude_hooks.py` MUST có test cho từng mã.
- **Codex** (`scripts/codex_hooks.py`) và **Antigravity CLI** (`scripts/agy_hooks.py`): các mã trong Core Principles,
  tới khi chủ repo cho đồng bộ sang bộ gọn. `scripts/hook_doctor.py` MUST có ít nhất một kịch bản cho từng mã.

`scripts/rule_hooks.py` là phần dùng chung của cả ba. Không có mã nào ngoài hai danh sách này.

## Core Principles (Codex và agy)

### I. Chặn đúng việc phải chặn

Trước một lần sửa, hook MUST từ chối khi còn thiếu bước bắt buộc, và nói rõ còn thiếu bước nào.

- **GATE-SKILL**: sửa code khi chưa đọc `karpathy-guidelines` và `ponytail` MUST bị từ chối, dù sửa
  bằng công cụ sửa file nào hay bằng lệnh shell.
- **GATE-RESEARCH**: sửa code khi phiên chưa có research nào MUST bị từ chối.
- **GATE-REQUEST**: ở yêu cầu mới trong phiên cũ, lần sửa code đầu tiên khi chưa research MUST bị từ
  chối đúng một lần. Gửi lại nguyên lệnh MUST được qua.
- **GATE-COMPACT**: sau khi phiên bị nén, sửa code MUST bị từ chối tới khi đọc lại hai skill và các file mà
  GATE-SPEC đòi.
- **GATE-GRAPH**: ở project lớn, sửa code khi chưa chạy `graphify query` MUST bị từ chối.
- **GATE-SPEC**: ở project có feature Spec Kit, sửa code khi chưa đọc đủ `spec.md` và `tasks.md` của feature
  đó MUST bị từ chối. File chưa có thì không bị đòi. Đọc `plan.md` hoặc gọi một lệnh speckit MUST NOT thay
  được.
- **GATE-DESIGN**: đổi giao diện, kể cả bằng script tạo slide hay tài liệu, khi chưa đọc hướng dẫn
  design MUST bị từ chối. Project có `DESIGN.md` thì MUST đọc cả file đó. Mã tạo tài liệu chỉ nằm trong một
  chuỗi chữ của file được sửa MUST NOT bị coi là đổi giao diện.
- **GATE-ICM**: tạo `CONTEXT.md` mới khi chưa đọc `icm-architect` MUST bị từ chối.
- **GATE-UPSTREAM**: sửa file trong thư mục upstream của repo này MUST luôn bị từ chối, kể cả khi gửi
  lại, và kể cả file đó là tài liệu.
- **GATE-COMMENT**: thêm comment vào code MUST bị từ chối đúng một lần. Gửi lại nguyên lệnh MUST được
  qua.
- **GATE-ONCE**: khi thiếu nhiều bước, kể cả research cho yêu cầu mới, một lời từ chối MUST nêu đủ mọi bước.

- **START-STEPS**: khi mở phiên, hook MUST nêu các bước phải làm trước lần sửa code đầu tiên.

Skill hoặc lệnh chưa cài trên máy thì không bị đòi. Khi không đọc được transcript, hook không chứng minh
được là thiếu bước, nên được cho qua.

Lý do: file luật chỉ là hướng dẫn, agent có thể quên. Hook là chỗ duy nhất chặn được trước khi sửa.

### II. Không chặn nhầm

Hook MUST NOT cản việc không thuộc phạm vi của nó. Chặn nhầm là lỗi nặng ngang với bỏ lọt, vì nó làm
agent kẹt hoặc tìm cách né.

- **PASS-READY**: sửa code khi đã đủ các bước MUST được qua ngay.
- **PASS-DOC**: ghi Markdown MUST được qua mà không cần bước nào, trừ GATE-ICM và GATE-UPSTREAM.
- **PASS-READ**: lệnh chỉ đọc MUST được qua.
- **PASS-RUN**: lệnh chạy test hoặc ghi vào thư mục tạm MUST được qua, dù có nhắc tên file code của project.
  Script có ghi file mà không rõ đích, với tên file code nằm trong script hoặc trên dòng gọi script, thì MUST
  vẫn bị chặn khi thiếu bước.
- **PASS-MENTION**: lệnh chỉ nhắc tới file code hoặc file upstream trong một đoạn chữ, ví dụ commit
  message, MUST được qua.
- **PASS-TEMP**: ghi code trong thư mục tạm MUST được qua, trừ GATE-DESIGN.

### III. Chỉ tin bằng chứng đã thành công

- **PROOF-FAILED**: lần đọc skill hoặc lần tìm kiếm bị lỗi MUST NOT được tính là đã làm.
- **PROOF-TEST**: test hỏng MUST xóa kết quả đạt trước đó. Nhiều bộ test chạy song song MUST chỉ được tính là
  đạt khi mọi bộ in ra kết quả đạt.

Lý do: một lệnh đã chạy chưa phải là một lệnh đã chạy đúng.

### IV. Kết thúc có kiểm chứng và không bao giờ kẹt

- **STOP-CHECK**: code đã đổi mà thiếu một trong hai, test đạt hoặc diff đã xem của từng file, MUST bị
  nhắc đúng phần còn thiếu khi kết thúc lượt.
- **STOP-HIDDEN**: code đổi bằng cách mà hook không thấy trước MUST bị nhắc về bước đã bỏ qua và comment
  mới. Comment có sẵn trong file do lệnh thiết lập project sinh ra MUST NOT bị nhắc.
- **STOP-TASKS**: đổi code của một feature mà `tasks.md` còn việc chưa đánh dấu MUST bị nhắc.
- **STOP-DOCTOR**: trong repo này, đổi file hook, doctor hoặc constitution thì `Stop` MUST tự chạy doctor
  với `--quick`, kể cả khi đang ở lượt nhắc, và MUST báo khi doctor hỏng. Mục đang chờ chủ repo
  MUST NOT làm doctor hỏng.
- **STOP-DONE**: khi không luật STOP nào khác còn thiếu thì MUST được kết thúc.
- **STOP-LOOK**: giao diện đã đổi mà chưa xem ảnh kết quả MUST bị nhắc.
- **STOP-LOOP**: cùng một trạng thái MUST chỉ bị nhắc một lần. Một chuỗi nhắc MUST NOT quá ba lần.

### V. Codex và agy, một bộ luật

Mọi mã ở trên áp dụng như nhau cho Codex và agy. Khác biệt chỉ được phép khi agent không cung cấp đủ
dữ liệu hoặc chủ repo chấp nhận, và MUST nằm trong bảng này.

| Ngoại lệ | Lý do |
|---|---|
| agy được miễn GATE-COMPACT | agy không có sự kiện nén phiên |
| AGY-DELEGATE thay cho GATE-RESEARCH, GATE-GRAPH, GATE-DESIGN, STOP-LOOK, STOP-DOCTOR ở lượt Claude giao | Lượt này không có mạng, Claude lo các bước đó |
| GATE-SPEC, GATE-COMPACT: Codex và agy chỉ đòi `spec.md`, và Codex không đòi đọc lại nó sau khi nén | Chờ lần đồng bộ |
| GATE-ONCE: Codex và agy báo research cho yêu cầu mới ở lần từ chối riêng | Chờ lần đồng bộ |
| STOP-HIDDEN: Codex và agy vẫn nhắc comment trong file do lệnh thiết lập sinh ra | Chờ lần đồng bộ |

- **AGY-DELEGATE**: ở lượt Claude giao cho agy, sửa code khi chưa đọc hai skill MUST vẫn bị từ chối,
  và MUST được qua khi chỉ thiếu research, graphify hoặc design. Khi kết thúc, lượt đó MUST vẫn bị nhắc về
  test và diff. Lượt chỉ đọc MUST NOT bị nhắc.

### VI. Hỏng thì không phá việc

- **SAFE-OUTPUT**: mỗi lần chạy MUST kết thúc với mã 0 và in ra đúng định dạng JSON của agent đó, hoặc
  không in gì. Khi hook tự hỏng, lỗi MUST hiện ở cảnh báo hoặc stderr.
- **SAFE-INPUT**: dữ liệu vào hỏng MUST NOT biến thành lệnh từ chối, và MUST được ghi vào log là lỗi.
- **SAFE-SPEED**: một lần kiểm tra trước lệnh, khi máy không chạy việc khác, MUST xong dưới 3 giây.
- **SAFE-LOG**: mỗi lần chạy MUST có dòng bắt đầu và dòng kết thúc trong log. Token và mật khẩu ở dạng
  đã biết trong lệnh MUST được che. Trích đoạn comment MUST NOT vào log.
- **SAFE-INSTALL**: cài và gỡ MUST giữ nguyên hook và cài đặt khác của người dùng.

### VII. Bản đang chạy phải là bản đã kiểm

- **LIVE-MATCH**: lệnh, bộ lọc công cụ, thời hạn và bản sao script đang đăng ký cho từng agent MUST
  giống hệt bản mà mã nguồn hiện tại cài ra.
- **LIVE-TRUST**: cả bốn hook Codex MUST ở trạng thái `trusted` và đang bật. Codex bỏ qua hook chưa
  duyệt mà không báo lỗi.

Chỉ chủ repo duyệt được hook Codex, nên khi hai mã này chưa đạt ở Codex, doctor MUST báo là `WAIT`: vẫn hiện,
kèm việc cần làm, nhưng không tính là hỏng. Với Claude và agy, và khi chính lần kiểm tra bị hỏng, MUST vẫn là
`FAIL`.

## Claude Code

Bốn nguyên tắc: chỉ ép luật không có ngoại lệ và máy kiểm được; không đoán lệnh shell sẽ ghi gì mà xem Git cuối
lượt; đưa sẵn thứ cần đọc thay vì chặn; mỗi lượt nhắc nhiều nhất một lần.

- **START-SKILL**: khi mở phiên, `/clear` và sau khi nén, nội dung `karpathy-guidelines` và `ponytail` MUST có trong phiên.
  Subagent có thể viết code cũng MUST nhận. Quá giới hạn độ dài thì MUST nêu tên skill cần nạp.
- **START-NOTES**: hook MUST nhắc một dòng cho mỗi thứ có thật: `PROGRESS.md`, feature Spec Kit còn việc mở, graph của
  graphify, tài liệu design. Không có thì MUST NOT nhắc.
- **GATE-RESEARCH**: sửa file code bằng công cụ sửa file khi yêu cầu này chưa tra gì ngoài code của project MUST bị từ chối,
  kể cả khi gửi lại y nguyên. Dòng `Nguồn cũ:` nêu đúng một nguồn đã tra trong phiên MUST được tính là đủ. Lần tra bị
  lỗi MUST NOT được tính.
- **GUARD-UPSTREAM**: `.claude/settings.json` MUST cấm công cụ sửa file đụng vào thư mục upstream. File upstream đổi bằng
  cách khác MUST bị nêu tên cuối lượt.
- **STOP-TEST**: code đổi mà sau lần đổi cuối không thấy test đạt MUST bị nhắc. Test đang chạy nền thì chờ, không nhắc.
- **STOP-COMMENT**: comment hoặc docstring mới trong code đổi ở lượt đó MUST bị nhắc. Comment có sẵn thì không.
- **STOP-SOURCE**: code đổi, kể cả qua script, mà không có research, hoặc câu trả lời cuối thiếu `Nguồn:` hay `Edge case:`,
  MUST bị nhắc.
- **STOP-ICM**: trong repo này, `.md` hoặc `.json` đổi thì MUST chạy `check-icm.ps1` và báo khi hỏng.
- **STOP-ONCE**: mọi thứ còn thiếu MUST nằm trong một lời nhắc, và mỗi yêu cầu MUST chỉ bị nhắc một lần.
- **STOP-SILENT**: lượt không đổi gì MUST được im lặng. Thứ chủ repo đổi giữa hai yêu cầu MUST NOT bị tính cho Claude.
- **SAFE-OUTPUT**, **SAFE-INPUT**, **SAFE-LOG**, **SAFE-INSTALL**: như mục VI. **SAFE-SPEED**: kiểm tra trước lần sửa xong dưới
  3 giây.

Bản đang cài MUST giống bản mà mã nguồn cài ra, MUST đang bật và MUST NOT chạy chung với bộ cũ:
`python scripts/claude_hooks.py check`, và doctor cũng kiểm.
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
2. Viết test hoặc kịch bản doctor cho thấy lỗi, rồi mới sửa mã.
3. Chạy `python -X utf8 scripts/hook_doctor.py`. Kết quả MUST không còn mục `FAIL` về hành vi.
4. Nếu `LIVE-MATCH` là `FAIL` hoặc `WAIT`, báo chủ repo để cài lại. Với Codex, chủ repo duyệt lại trong `/hooks`.
5. Chạy doctor lần nữa. Chỉ được báo là xong khi mọi mục đều đạt, hoặc nói rõ mục nào còn chờ chủ repo.

## Governance

Constitution này đứng trên tài liệu hook và mã hook. Khi mâu thuẫn, sửa tài liệu hoặc mã.

- **Sửa đổi**: chỉ theo yêu cầu của chủ repo. Thêm hoặc bỏ một mã MUST đi cùng thay đổi tương ứng trong
  `scripts/hook_doctor.py`, hoặc `scripts/test_claude_hooks.py` với Claude.
- **Phiên bản**: MAJOR khi bỏ hoặc đổi nghĩa một mã, MINOR khi thêm mã hoặc mục, PATCH khi chỉ sửa chữ.
- **Tuân thủ**: mỗi lần đổi mã hook MUST kèm kết quả doctor. Nới lỏng một luật để doctor đạt là vi phạm.

**Version**: 3.0.1 | **Ratified**: 2026-12-27 | **Last Amended**: 2026-12-27
