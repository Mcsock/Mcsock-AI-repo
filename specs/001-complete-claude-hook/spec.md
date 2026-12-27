# Feature Specification: Hoàn thiện hook Claude Code

**Feature Branch**: `001-complete-claude-hook` (chưa tạo, đang làm trên `main`)

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Thôi hoàn thiện Claude hook đi rồi đồng bộ qua không muộn"

## Bối cảnh

[Constitution](../../.specify/memory/constitution.md) 1.1.0 đã đạt trên phiên giả lập của Claude. Log các
phiên Claude thật ngày 2026-12-27 cho thấy hook vẫn còn gây phiền khi dùng thật:

| Quan sát trong log | Số lần | Đánh giá |
|---|---|---|
| Từ chối vì thiếu graphify, với một lệnh chỉ chạy test và ghi vào thư mục tạm | 2 trên 6 lần từ chối | Chặn nhầm |
| Từ chối vì thiếu hướng dẫn design, với một lần sửa script test có nhắc tới thư viện tạo slide trong chuỗi chữ | 1 trên 6 | Chặn nhầm |
| Nhắc "chưa có test đạt" dù test đã đạt, vì doctor hỏng ở mục Codex chưa cài lại | 2 trên 4 lần nhắc cuối lượt | Nhắc nhầm phần test. Một trong hai lần còn nhắc đúng về diff chưa xem |
| Đòi xóa 219 comment trong script do công cụ chính thức sinh ra khi bật Spec Kit | 1 lần nhắc, sau khi viết bảng này | Nhắc nhầm |
| Nhắc "chưa có test đạt" khi các bộ test chạy song song, kết quả ghi ra file rồi mới in dòng tóm tắt | Cùng lần nhắc đó | Nhắc nhầm |
| Kết thúc lượt mất 26 đến 27 giây khi vừa đổi hook | 2 | Chậm nhưng trong giới hạn |

## Clarifications

### Session 2026-12-27

- Q: Khi không chắc lệnh có sửa code của project hay không, hook nên làm gì? → A: Chặn khi tên file code nằm trong script ghi file hoặc trên dòng gọi script đó. Tên ở phần khác của lệnh thì cho qua, cuối lượt kiểm lại.
- Q: Sau khi phiên bị nén, Claude có phải đọc lại `spec.md` và `tasks.md` trước khi sửa code không? → A: Có, đọc lại cả hai sau mỗi lần nén.
- Q: Cần bằng chứng tới mức nào từ phiên Claude thật thì mới coi hook Claude là xong? → A: Một phiên mẫu cho các luật chính, luật còn lại lấy từ log dùng hằng ngày.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Việc đúng luật không bị chặn nhầm (Priority: P1)

Chủ repo giao việc cho Claude. Claude chạy test, đọc file, ghi file tạm hoặc sửa code có nhắc tới design
trong một chuỗi chữ. Hook không đòi các bước không liên quan.

**Why this priority**: Constitution coi chặn nhầm nặng ngang bỏ lọt. Một nửa số lần từ chối trong log thật
là nhầm. Mỗi lần như vậy Claude phải gửi lại cả lệnh dài.

**Independent Test**: Phát lại đúng các lệnh từng bị chặn nhầm trong log, xem hook có cho qua không, rồi phát
lại các lệnh từng bị chặn đúng, xem hook có vẫn chặn không.

**Acceptance Scenarios**:

1. **Given** project lớn chưa query graphify, **When** Claude chạy test và chỉ ghi kết quả vào thư mục tạm,
   **Then** lệnh được qua ngay.
2. **Given** chưa đọc hướng dẫn design, **When** Claude sửa một script có tên thư viện tạo slide nằm trong
   chuỗi chữ, **Then** hook không đòi hướng dẫn design.
3. **Given** chưa đọc hướng dẫn design, **When** Claude thật sự chạy script tạo slide, **Then** lệnh vẫn bị
   từ chối.
4. **Given** project lớn chưa query graphify, **When** Claude dùng lệnh shell để sửa một file code của project,
   **Then** lệnh vẫn bị từ chối.
5. **Given** project lớn chưa query graphify, **When** Claude chạy một script có ghi file, không rõ ghi vào đâu,
   và tên một file code của project nằm trong script hoặc trên dòng gọi script, **Then** lệnh bị từ chối.

---

### User Story 2 - Kết thúc lượt chỉ nhắc việc Claude còn phải làm (Priority: P1)

Chủ repo đang hoàn thiện hook Claude và cố ý để Codex đồng bộ sau. Khi Claude đã test đạt và xem đủ diff,
lượt được kết thúc. Việc chờ chủ repo, như cài lại và duyệt hook Codex, được báo riêng.

**Why this priority**: Từ giờ tới lúc đồng bộ, lần đổi hook nào cũng làm doctor hỏng ở mục Codex. Nếu không
sửa, Claude bị nhắc nhầm ở mọi lượt có đổi hook.

**Independent Test**: Đổi mã hook khi bản cài Codex còn cũ, chạy đủ test, xem diff rồi kết thúc lượt.

**Acceptance Scenarios**:

1. **Given** chỉ còn mục chờ chủ repo chưa đạt, **When** Claude đã test đạt và xem đủ diff, **Then** lượt được
   kết thúc, không có lời nhắc nào.
2. **Given** một mục về hành vi của hook bị hỏng, **When** Claude kết thúc lượt, **Then** Claude bị nhắc kèm
   tên mục hỏng.
3. **Given** một công cụ thiết lập project vừa sinh ra file mới có sẵn comment, **When** Claude kết thúc lượt,
   **Then** Claude không bị đòi xóa các comment đó.
4. **Given** các bộ test chạy song song và lệnh in ra kết quả đạt của từng bộ, **When** Claude kết thúc lượt,
   **Then** lần chạy đó được tính là test đạt. Nếu một bộ hỏng thì không được tính.
5. **Given** chủ repo tự chạy doctor, **When** bản cài Codex còn cũ, **Then** doctor vẫn nêu rõ mục đó và nói
   ai cần làm gì.

---

### User Story 3 - Một lần từ chối nêu đủ mọi việc còn thiếu (Priority: P2)

Khi bị từ chối, Claude làm hết các bước rồi gửi lại đúng một lần.

**Why this priority**: Hiện nay yêu cầu research cho việc mới được báo riêng, sau các bước khác. Một lần sửa
có thể bị từ chối hai lần liên tiếp vì hai lý do khác nhau.

**Independent Test**: Tạo một phiên thiếu cả skill lẫn research cho yêu cầu mới, sửa code, đếm số lần bị từ
chối.

**Acceptance Scenarios**:

1. **Given** yêu cầu mới chưa research và phiên vừa bị nén, **When** Claude sửa code, **Then** một lời từ chối
   duy nhất nêu cả hai skill và research.
2. **Given** Claude đã làm đủ các bước vừa nêu, **When** gửi lại lệnh, **Then** lệnh được qua.

---

### User Story 4 - Hook được chứng minh trong phiên Claude thật (Priority: P2)

Chủ repo có bằng chứng từ phiên Claude Code thật, không chỉ từ phiên giả lập.

**Why this priority**: Doctor giả lập sự kiện, nên không thấy được khi Claude Code đổi dữ liệu gửi cho hook.
Đây là điều chưa kiểm chứng lớn nhất của các lần trước.

**Independent Test**: Chạy một phiên Claude thật trên một project mẫu dùng xong bỏ, rồi đối chiếu log của hook
với những gì phiên đó đã làm.

**Acceptance Scenarios**:

1. **Given** project mẫu, **When** một phiên Claude thật sửa code khi thiếu bước, làm đủ bước, sửa lại, thêm
   comment rồi kết thúc khi chưa test, **Then** log cho thấy lần lượt: từ chối, cho qua, từ chối vì comment,
   nhắc test.
2. **Given** phiên đó đã xong, **When** xem kết quả soát log, **Then** không có lần gọi nào thiếu dòng log và
   không có hook nào tự hỏng.

---

### User Story 5 - Sẵn sàng để đồng bộ sang Codex và agy (Priority: P3)

Khi phần Claude xong, chủ repo có danh sách ngắn những hành vi đã đổi và Codex, agy đã có hay chưa.

**Why this priority**: Chủ repo muốn đồng bộ sau một lần, thay vì cài và duyệt lại hook Codex nhiều lần.

**Independent Test**: Đối chiếu danh sách với kết quả doctor của từng agent.

**Acceptance Scenarios**:

1. **Given** phần Claude đã xong, **When** chủ repo mở danh sách, **Then** mỗi hành vi đã đổi có trạng thái
   riêng cho Codex và agy.

### User Story 6 - Claude nắm đủ yêu cầu và việc còn lại của feature (Priority: P2)

Trước khi sửa code của một feature Spec Kit, Claude đọc cả yêu cầu lẫn danh sách việc.

**Why this priority**: Chủ repo chọn mức chặt nhất ngày 2026-12-27. Codex và agy đổi theo khi đồng bộ.

**Independent Test**: Tạo project mẫu có feature, thử sửa code sau khi đọc từng file một.

**Acceptance Scenarios**:

1. **Given** feature có cả hai file, **When** Claude mới đọc một file rồi sửa code, **Then** bị từ chối và lời từ
   chối nêu đúng file còn thiếu.
2. **Given** Claude đã đọc cả hai file, **When** sửa code, **Then** được qua.
3. **Given** feature chưa có `tasks.md`, **When** Claude đã đọc `spec.md` rồi sửa code, **Then** được qua.
4. **Given** Claude đã đọc cả hai file, **When** phiên bị nén rồi Claude sửa code, **Then** bị từ chối tới khi đọc
   lại cả hai.

### Edge Cases

- Một lệnh vừa chạy test vừa sửa code của project: vẫn phải bị chặn khi thiếu bước.
- Một script có ghi file nhưng không rõ ghi vào đâu: chặn nếu tên file code của project nằm trong script hoặc trên
  dòng gọi script. Tên chỉ nằm ở phần khác của lệnh thì cho qua. Nếu code thật sự đổi, bước kết thúc lượt phải
  phát hiện.
- Feature mới có `spec.md`, chưa có `tasks.md`: chỉ đòi `spec.md`. Khi `tasks.md` xuất hiện sau đó, lần sửa code
  kế tiếp đòi đọc thêm file này.
- Script tạo slide được ghi ra file ở lệnh này và chạy ở lệnh sau: vẫn phải đòi hướng dẫn design ở một trong
  hai lệnh.
- Cả mục chờ chủ repo lẫn mục hành vi cùng hỏng: phải nhắc mục hành vi.
- Doctor chạy quá thời gian hoặc tự hỏng: phải nhắc, không được coi là đạt.
- Phiên bị nén ngay giữa lúc đang làm một yêu cầu: hai skill và các file có sẵn trong `spec.md`,
  `tasks.md` phải đọc lại, còn yêu cầu đó không thành yêu cầu mới.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hook MUST cho qua lệnh chạy test, đọc hoặc ghi vào thư mục tạm, dù lệnh có nhắc tên file code
  của project. Ngoại lệ duy nhất: script có ghi file mà không rõ đích, và tên file code nằm trong script hoặc trên
  dòng gọi script, MUST bị chặn khi thiếu bước.
- **FR-002**: Hook MUST chỉ đòi hướng dẫn design khi giao diện hoặc tài liệu trình bày thật sự được tạo hay
  sửa, không phải khi tên thư viện chỉ nằm trong chuỗi chữ.
- **FR-003**: Mọi lần sửa code và mọi việc design đang bị chặn đúng MUST vẫn bị chặn sau khi áp dụng FR-001 và
  FR-002.
- **FR-004**: Code của project đổi bằng một lệnh đã được cho qua theo FR-001 MUST bị phát hiện khi kết thúc
  lượt.
- **FR-005**: Kết quả doctor MUST tách mục hỏng về hành vi khỏi mục đang chờ chủ repo.
- **FR-006**: Khi chỉ còn mục chờ chủ repo, hook MUST NOT nhắc khi kết thúc lượt, và lần chạy doctor đầy đủ
  MUST được tính là test đạt.
- **FR-014**: Hook MUST NOT đòi xóa comment trong file do công cụ thiết lập project sinh ra. Comment do Claude
  viết MUST vẫn bị nhắc.
- **FR-015**: Test chạy song song MUST được tính là đạt khi lệnh in ra kết quả đạt của mọi bộ, và MUST NOT
  được tính khi có bộ hỏng hoặc thiếu kết quả.
- **FR-007**: Mục chờ chủ repo MUST vẫn hiện trong kết quả doctor, kèm việc cần làm.
- **FR-008**: Khi thiếu nhiều bước, kể cả research cho yêu cầu mới, hook MUST nêu tất cả trong một lần từ chối.
- **FR-009**: Khi project có feature Spec Kit, Claude MUST đọc cả `spec.md` và `tasks.md` của feature đang làm
  trước khi sửa code. File nào chưa có thì không bị đòi. Chỉ đọc `plan.md` hoặc chỉ gọi một lệnh speckit thì
  chưa đủ. Sau mỗi lần phiên bị nén, Claude MUST đọc lại các file này trước lần sửa code kế tiếp.
- **FR-010**: Một phiên Claude thật trên project mẫu MUST cho thấy đủ bốn việc: từ chối vì thiếu bước, cho qua khi
  đủ bước, từ chối vì comment, nhắc test khi kết thúc. Thiếu một việc thì feature chưa xong. Các mã GATE, PASS,
  PROOF, STOP, START và SAFE còn lại MUST được đối chiếu với log dùng hằng ngày; mã nào chưa thấy thì ghi rõ vì
  sao.
- **FR-011**: MUST có danh sách đồng bộ nêu từng hành vi đã đổi và trạng thái ở Codex, agy.
- **FR-012**: Mỗi hành vi mới hoặc đổi nghĩa MUST được ghi vào constitution và có kịch bản trong doctor trước
  khi coi là xong.
- **FR-013**: Việc này MUST NOT cài lại hay duyệt hook Codex, và MUST NOT làm hỏng mục nào đang đạt của Codex
  và agy.

### Key Entities

- **Lần từ chối**: một lệnh bị chặn, các bước còn thiếu, và đánh giá đúng hay nhầm.
- **Lời nhắc cuối lượt**: những kiểm tra còn thiếu của Claude khi muốn kết thúc.
- **Mục chờ chủ repo**: mục chưa đạt mà chỉ chủ repo xử lý được, như cài lại hoặc duyệt hook.
- **Danh sách đồng bộ**: hành vi đã đổi và trạng thái của từng agent.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Phát lại 3 lần chặn nhầm trong log: cả 3 được qua. Mọi kịch bản phải chặn vẫn bị chặn.
- **SC-002**: Khi chỉ còn mục chờ chủ repo, số lời nhắc cuối lượt là 0.
- **SC-003**: Một lần sửa thiếu nhiều bước bị từ chối đúng 1 lần, rồi được qua sau khi làm đủ.
- **SC-004**: Mọi mục doctor về hành vi đạt cho cả ba agent. Riêng Claude đạt cả mục về bản đang cài.
- **SC-005**: Phiên Claude thật có 0 lần gọi thiếu log và 0 lần hook tự hỏng.
- **SC-006**: Kiểm tra trước lệnh xong dưới 3 giây. Kết thúc lượt xong dưới 2 giây khi hook không đổi, dưới 30
  giây khi hook vừa đổi.
- **SC-007**: Danh sách đồng bộ có đủ mọi hành vi đã đổi trong feature này.

## Assumptions

- "Hoàn thiện" nghĩa là hết chặn nhầm và nhắc nhầm đã thấy trong log, và có bằng chứng từ phiên thật. Không
  thêm luật mới cho Claude, trừ FR-009 do chủ repo chọn.
- "Đồng bộ qua" là một việc riêng, làm sau feature này. Phần mã dùng chung có thể đổi hành vi của agy ngay, vì
  agy chạy thẳng từ repo. Codex giữ bản đang cài cho tới lần đồng bộ.
- Phiên Claude thật chạy trên một project mẫu tạm, tốn một ít hạn mức của tài khoản Claude đang dùng.
- Nằm ngoài phạm vi: thao tác chuột trong ứng dụng design, chất lượng nguồn research, và chặn trước các lần
  sửa code do một file script khác thực hiện. Bước kết thúc lượt vẫn bắt được trường hợp cuối.
- Sửa constitution theo FR-012 được coi là nằm trong yêu cầu này của chủ repo.
