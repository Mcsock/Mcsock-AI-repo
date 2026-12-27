# Implementation Plan: Hoàn thiện hook Claude Code

**Branch**: `001-complete-claude-hook` (chưa tạo, đang làm trên `main`) | **Date**: 2026-12-27 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Bỏ các lần chặn nhầm và nhắc nhầm đã thấy trong log thật của Claude, đòi đọc cả `spec.md` lẫn `tasks.md`, rồi chứng
minh bằng một phiên Claude thật. Không thêm thành phần mới: thu hẹp chỗ tìm tên file, bỏ nội dung chuỗi khi nhận
diện design, thêm trạng thái `WAIT` cho doctor. Nguyên nhân và lựa chọn nằm trong [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12, chỉ thư viện chuẩn

**Primary Dependencies**: Không có gói ngoài. Cần Git, Claude Code 2.1.139 trở lên (máy này 2.1.358)

**Storage**: File đánh dấu và log trong `~/.local/state/mcsock-agent`, định dạng giữ nguyên

**Testing**: `unittest`, `scripts/hook_doctor.py`, và phá hook có chủ ý trong `scripts/test_hook_doctor.py`

**Target Platform**: Windows 11

**Project Type**: Script hook dòng lệnh

**Performance Goals**: Kiểm tra trước lệnh dưới 3 giây. Kết thúc lượt dưới 2 giây khi hook không đổi, dưới 30 giây khi
hook vừa đổi

**Constraints**: Không comment trong code. Không sửa thư mục upstream. Không cài lại hay duyệt hook Codex. Hàm dùng
chung phải giữ test của Codex và agy đạt

**Scale/Scope**: 15 yêu cầu, 2 file mã và 2 file test

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Nguyên tắc | Trước research | Sau thiết kế |
|---|---|---|
| I. Chặn đúng việc phải chặn | Đạt nếu mọi ca đang chặn vẫn chặn (FR-003) | Đạt. Chặn thêm `tasks.md`, gộp lời từ chối. Tên chỉ được nhắc tới được cho qua, `Stop` kiểm lại |
| II. Không chặn nhầm | Đây là mục tiêu của feature | Đạt với các lệnh thật trong log |
| III. Chỉ tin bằng chứng đã thành công | Đạt | Đạt. Test song song thiếu một bộ thì không được tính |
| IV. Kết thúc có kiểm chứng | Đạt | Đạt. `WAIT` không nhắc, `FAIL` và quá giờ vẫn nhắc |
| V. Một bộ luật cho ba agent | Lệch tạm thời ở GATE-SPEC | Đạt khi ghi vào bảng ngoại lệ, xem Complexity Tracking |
| VI. Hỏng thì không phá việc | Đạt | Đạt. Không phân tích được cú pháp thì dùng cách hiện nay |
| VII. Bản đang chạy là bản đã kiểm | Codex chờ đồng bộ | Đạt. Vẫn hiện `WAIT`, không bị giấu |

**Constitution phải đổi trước khi viết mã**, theo quy trình của chính nó: bản 2.0.0, vì GATE-SPEC đổi nghĩa.

- GATE-SPEC: đọc mọi file có sẵn trong hai file `spec.md` và `tasks.md`.
- GATE-COMPACT: sau khi nén, đọc lại cả các file đó, không chỉ hai skill.
- Mã mới **GATE-ONCE** (một lời từ chối nêu đủ bước) và **PASS-RUN** (chạy test, đọc, ghi thư mục tạm).
- GATE-DESIGN, PROOF-TEST, STOP-HIDDEN, STOP-DOCTOR: thêm phần chuỗi chữ, test song song, file sinh ra và `WAIT`.
- LIVE-MATCH, LIVE-TRUST: định nghĩa mục chờ chủ repo.
- Bảng ngoại lệ: tới lần đồng bộ, Codex và agy chưa đòi `tasks.md`, Codex chưa đòi đọc lại tài liệu feature sau khi
  nén. agy vẫn miễn GATE-COMPACT.

## Project Structure

### Documentation (this feature)

```text
specs/001-complete-claude-hook/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/hook-and-doctor.md
├── checklists/requirements.md
├── tasks.md             # do /speckit-tasks tạo
└── sync.md              # tạo khi làm US5
```

### Source Code (repository root)

```text
.specify/memory/constitution.md   # sửa trước tiên
scripts/
├── rule_hooks.py                 # R1, R2, R4, R5, R6, R7
├── hook_doctor.py                # R3 và kịch bản cho mã mới
├── test_rule_hooks.py            # test cho từng yêu cầu
└── test_hook_doctor.py           # phá từng hành vi mới
_shared/
├── rule-hooks.md                 # hành vi và giới hạn mới
└── agy-hooks.md                  # phần agy đổi theo ngay
```

**Structure Decision**: Giữ cấu trúc hiện có. `codex_hooks.py` và `agy_hooks.py` không sửa trong feature này.

### Thứ tự làm

1. Constitution 2.0.0 và kịch bản doctor cho mã mới, chạy để thấy chúng hỏng.
2. US2 (R3, R4, R5): làm trước để các bước sau không bị nhắc nhầm.
3. US1 (R1, R2).
4. US3 (R6) và US6 (R7).
5. Tài liệu, phá hook có chủ ý, chạy doctor đủ bộ.
6. US4: phiên Claude thật, cần chủ repo đồng ý mở phiên.
7. US5: bảng đồng bộ.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Claude đòi `tasks.md`, Codex và agy chưa | Chủ repo chọn làm Claude trước, đồng bộ sau | Sửa cả ba ngay sẽ buộc cài lại và duyệt hook Codex nhiều lần |
| agy nhận R1, R2, R4 ngay | agy chạy thẳng mã dùng chung từ repo | Tách bản riêng cho agy sẽ nhân đôi mã, trái nguyên tắc V |
