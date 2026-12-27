# Tasks: Hoàn thiện hook Claude Code

**Input**: [Design documents](./)

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Bắt buộc. Constitution đòi viết test hoặc kịch bản doctor cho thấy lỗi trước khi sửa mã.

**Organization**: Theo user story. US2 làm trước US1 để các bước sau không bị nhắc nhầm.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: chạy song song được, khác file
- **[Story]**: user story trong spec.md

## Phase 1: Setup

- [X] T001 Chạy doctor đủ bộ trước khi sửa, ghi số mục đạt vào `PROGRESS.md` để so sánh

## Phase 2: Foundational

**Purpose**: Constitution phải đổi trước mã

- [X] T002 Sửa `.specify/memory/constitution.md` lên 2.0.0: GATE-SPEC, GATE-COMPACT, GATE-DESIGN, PROOF-TEST, STOP-HIDDEN, STOP-DOCTOR, LIVE-MATCH, LIVE-TRUST, mã mới GATE-ONCE và PASS-RUN, bảng ngoại lệ

**Checkpoint**: Doctor báo đúng hai mã mới chưa có kịch bản

## Phase 3: User Story 2 - Kết thúc lượt chỉ nhắc việc Claude còn phải làm (P1)

**Goal**: Hết nhắc nhầm vì Codex chưa đồng bộ, vì test song song và vì comment do công cụ sinh ra

**Independent Test**: Doctor chỉ còn `WAIT` thì thoát mã 0 và `Stop` không nhắc

- [X] T003 [US2] Viết test hỏng trong `scripts/test_hook_doctor.py`: `WAIT` không làm mã thoát là 1, `FAIL` thì có, Claude và agy lệch bản cài vẫn `FAIL`
- [X] T004 [US2] Thêm trạng thái `WAIT` theo data-model.md mục "Kết quả một mục doctor" và contracts/hook-and-doctor.md trong `scripts/hook_doctor.py`
- [X] T005 [US2] Viết test hỏng cho test song song (biến, nhãn, thiếu bộ, một bộ hỏng) trong `scripts/test_rule_hooks.py`
- [X] T006 [US2] Nhận test song song theo data-model.md mục "Kết quả một lần chạy test" trong `scripts/rule_hooks.py`
- [X] T007 [US2] Viết test hỏng cho file do công cụ thiết lập sinh ra, kể cả khi Claude sửa file đó về sau, trong `scripts/test_rule_hooks.py`
- [X] T008 [US2] Bỏ qua comment theo data-model.md mục "File sinh ra" trong `scripts/rule_hooks.py`
- [X] T009 [US2] Thêm các trường hợp trên vào kịch bản `proof_test` và `stop_hidden` trong `scripts/hook_doctor.py`

## Phase 4: User Story 1 - Việc đúng luật không bị chặn nhầm (P1)

**Goal**: Chạy test không bị đòi graphify, chuỗi có mã slide không bị đòi design

**Independent Test**: Phát lại 3 lệnh bị chặn nhầm trong log, cả 3 được qua, các lệnh phải chặn vẫn bị chặn

- [X] T010 [US1] Viết test hỏng cho tên file trong script, trên dòng gọi và ở phần khác của lệnh trong `scripts/test_rule_hooks.py`
- [X] T011 [US1] Chỉ tìm tên trong thân script và dòng gọi script, theo data-model.md mục "Đích ghi của một lệnh", trong `scripts/rule_hooks.py`
- [X] T012 [US1] Viết test hỏng cho mã slide trong chuỗi, chạy thật, ghi ra file, và lời nhắc xem ảnh trong `scripts/test_rule_hooks.py`
- [X] T013 [US1] Bỏ nội dung chuỗi khi nhận diện design trong `scripts/rule_hooks.py`
- [X] T014 [US1] Thêm kịch bản `pass_run` và trường hợp chuỗi vào `gate_design`, `stop_look` trong `scripts/hook_doctor.py`

## Phase 5: User Story 3 - Một lần từ chối nêu đủ mọi việc còn thiếu (P2)

**Goal**: Research cho yêu cầu mới nằm chung danh sách với các bước khác

**Independent Test**: Thiếu cả skill lẫn research cho yêu cầu mới thì chỉ bị từ chối một lần

- [X] T015 [US3] Viết test hỏng trong `scripts/test_rule_hooks.py`
- [X] T016 [US3] Gộp lời từ chối theo contracts/hook-and-doctor.md trong `scripts/rule_hooks.py`
- [X] T017 [US3] Thêm kịch bản `gate_once` trong `scripts/hook_doctor.py`

## Phase 6: User Story 6 - Claude nắm đủ yêu cầu và việc còn lại (P2)

**Goal**: Đọc cả `spec.md` và `tasks.md`, đọc lại sau khi nén phiên

**Independent Test**: Đọc từng file một, chỉ được qua khi đã đọc đủ file đang có

- [X] T018 [US6] Viết test hỏng trong `scripts/test_rule_hooks.py`: một file, cả hai, chưa có `tasks.md`, sau khi nén, chỉ `plan.md`, chỉ lệnh speckit
- [X] T019 [US6] Tách mỗi file thành một bước theo data-model.md mục "Bước còn thiếu" trong `scripts/rule_hooks.py`
- [X] T020 [US6] Sửa kịch bản `gate_spec`, `gate_compact`, `stop_tasks` trong `scripts/hook_doctor.py`

## Phase 7: User Story 4 - Hook được chứng minh trong phiên Claude thật (P2)

**Goal**: Có log thật cho bốn việc chính trong FR-010

**Independent Test**: `scripts/hook_audit.py` không báo thiếu log hay hook hỏng cho phiên mẫu

- [X] T021 [US4] Chủ repo đồng ý, rồi chạy phiên mẫu theo `specs/001-complete-claude-hook/quickstart.md` mục 3
- [X] T022 [US4] Ghi mã nào đã thấy trong log thật, mã nào chưa và vì sao, vào `specs/001-complete-claude-hook/evidence.md`

## Phase 8: User Story 5 - Sẵn sàng để đồng bộ sang Codex và agy (P3)

**Goal**: Có danh sách hành vi đã đổi và trạng thái từng agent

**Independent Test**: Danh sách khớp với kết quả doctor

- [X] T023 [US5] Viết `specs/001-complete-claude-hook/sync.md`

## Phase 9: Polish

- [X] T024 Phá từng hành vi mới trong `scripts/test_hook_doctor.py`, doctor phải bắt được
- [X] T025 [P] Cập nhật `_shared/rule-hooks.md` và `_shared/agy-hooks.md`
- [X] T026 Phát lại các lệnh thật trong log, đo thời gian theo SC-006, ghi vào `PROGRESS.md`
- [X] T027 Chạy `python -X utf8 scripts/hook_doctor.py` và `scripts/check-icm.ps1`, xem đủ diff

## Dependencies & Execution Order

- T001 → T002 → các user story.
- US2 trước US1 theo plan.md. US3 và US6 cùng sửa `refusal` trong `scripts/rule_hooks.py` nên làm nối tiếp.
- US4 cần US1, US2, US3, US6 xong. US5 cần biết mọi hành vi đã đổi.
- Trong mỗi story: test hỏng trước, rồi sửa mã.

### Parallel Opportunities

- Hầu hết việc cùng sửa `scripts/rule_hooks.py`, nên làm nối tiếp. T025 làm song song được với T024.
- Bốn bộ test chạy song song được khi kiểm.

## Implementation Strategy

- **MVP**: US2 và US1, vì chúng xóa mọi lần chặn nhầm và nhắc nhầm trong log.
- Sau mỗi story, chạy đủ test của cả ba agent để giữ FR-013.
