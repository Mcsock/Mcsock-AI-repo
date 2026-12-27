---
title: Thiết kế hook gọn
type: reference
description: Vì sao bộ hook rút từ 32 luật còn 6 việc, với research trước khi code là bắt buộc.
---

# Thiết kế hook gọn

Trạng thái: **đã duyệt và viết xong** (2026-12-27). Codex và agy đã theo cùng bộ này trong ngày, theo yêu cầu của chủ repo. Hành vi hiện tại ở [rule-hooks.md](rule-hooks.md); trang này giữ lý do.

## Vì sao đổi

- Luật research cho yêu cầu mới chặn 6 lần, cả 6 lần chỉ gửi lại lệnh, vì chính lời nhắc cho phép vậy. Sai ở cách chặn,
  không phải ở luật: lần chặn phải research thật mới qua (phiên mẫu, 1 lần) thì có tác dụng.
- Luật graphify chặn 2 lần và design 1 lần, đều nhầm.
  Đây là log một ngày, phần lớn là lúc sửa chính bộ hook.
- Các lần báo nhầm của graphify và design đều do hook đoán một lệnh shell sẽ ghi file nào. Đoán vẫn sót khi code đổi qua script.
- `scripts/rule_hooks.py` đã dài 1.410 dòng, nên mỗi lần sửa lại sinh lỗi mới.

## Nguyên tắc

1. Hook chỉ giữ luật không có ngoại lệ và máy kiểm được. Luật cần phán đoán nằm trong `CLAUDE.md` và skill.
2. Không đoán lệnh shell trước khi chạy. Cuối lượt mới xem Git cho thấy file nào thật sự đổi.
3. Đưa sẵn thứ cần đọc, thay vì chặn rồi bắt đi đọc.
4. Mỗi lượt nhắc nhiều nhất một lần.

## Sáu việc

### 1. Mở phiên: đưa sẵn hai skill

- `SessionStart` (khi mở mới, `/clear`, sau khi nén) đưa nội dung `karpathy-guidelines` và `ponytail` vào phiên.
  Subagent nhận qua `SubagentStart`. Mở lại phiên cũ thì không đưa nữa vì nội dung đã có.
- Hai skill dài khoảng 5.500 ký tự, giới hạn là 10.000. Tốn khoảng 1.400 token mỗi lần, kể cả phiên không sửa code.
- Quá giới hạn hoặc thiếu skill thì chỉ nêu tên skill cần nạp.

### 2. Research trước khi code: bắt buộc

Mục đích: dùng lại thứ có sẵn và biết edge case trước khi viết, thay vì tự viết rồi sửa lỗi.

- **Thứ tự tìm**, đưa vào lúc mở phiên, dừng khi đủ: code của project, thư viện đã cài và repo có sẵn trên máy, Context7 hoặc
  tài liệu chính thức, repo và issue trên GitHub, rồi Stack Overflow và cộng đồng. Chép code thì xem giấy phép trước.
- **Trước khi sửa:** `PreToolUse` chỉ gắn vào `Edit`, `Write`, `NotebookEdit`, và chỉ xét file code. Chưa research cho yêu cầu
  này thì từ chối. Gửi lại y nguyên vẫn bị từ chối.
- **Yêu cầu chỉ làm tiếp việc cũ:** ghi một dòng `Nguồn cũ: <link hoặc file>`. Hook đối chiếu với những gì đã tra trong phiên,
  không khớp thì vẫn từ chối. Nhờ vậy câu như "làm luôn" không phải tra lại từ đầu.
- **Cuối lượt:** code đổi bằng cách nào, kể cả qua script, mà lượt đó không có research hoặc `Nguồn cũ` thì nhắc. Câu trả lời
  cuối phải có `Nguồn:` (đã dùng lại gì, từ đâu) và `Edge case:` (đã biết gì, test nào kiểm).
- **Token:** theo ngân sách sẵn có trong `CLAUDE.md` (sửa nhỏ 2.000 đến 4.000). Ưu tiên Context7 và `gh search`, chỉ đọc
  đoạn cần. Đọc trang dài bằng subagent giữ phiên chính gọn nhưng tổng token vẫn tốn.
- **Giới hạn:** hook biết đã tra và có ghi nguồn, không biết tra có kỹ không. Một lần tìm qua loa vẫn qua được, nên dòng
  `Nguồn:` và `Edge case:` là để chủ repo nhìn thấy.

### 3. Thư mục upstream: dùng quyền, không dùng hook

- `.claude/settings.json` của repo cấm sửa: `Edit(/skills/*/**)`, `Edit(/design/*/**)`, `Edit(/mcp-servers/*/**)`,
  `Edit(/tools/*/**)`. `CONTEXT.md` ngay dưới bốn thư mục này vẫn sửa được.
- Quyền này không chặn được script tự ghi file, nên cuối lượt Git kiểm lại và nêu tên file bị đổi.
- `scripts/sync-upstream.ps1` vẫn chạy được. Lượt đó sẽ có một lời nhắc, trả lời là do đồng bộ.

### 4. Cuối lượt: test

- Code đổi trong lượt mà sau lần đổi cuối không thấy test nào đạt thì nhắc chạy test.
- Giữ cách nhận kết quả test hiện có, gồm test song song. Bỏ yêu cầu xem đủ diff.
- Mã hook cũng theo luật này: hook không tự chạy doctor cuối lượt nữa, nên không còn chờ 26 đến 30 giây.

### 5. Cuối lượt: comment

- So phần code đổi trong lượt, có comment hoặc docstring mới thì nhắc xóa, trừ khi chủ repo yêu cầu.
- File do lệnh như `specify init` sinh ra có thể bị nhắc một lần. Chấp nhận, để bỏ được phần nhận diện lệnh đó.

### 6. Nhắc nhẹ, không chặn

- Mở phiên: một dòng cho mỗi thứ có thật trong project, gồm `PROGRESS.md`, `spec.md` và `tasks.md` còn việc mở,
  `graphify`, tài liệu design.
- Riêng repo này: cuối lượt vẫn chạy `check-icm.ps1` khi `.md` hoặc `.json` đổi (khoảng 3 giây), bỏ qua `graphify-out/`.

## Cách chạy

| Sự kiện | Việc |
|---|---|
| `SessionStart`, `SubagentStart` | Việc 1, thứ tự tìm của việc 2 và phần nhắc của việc 6 |
| `UserPromptSubmit` | Chụp trạng thái Git nếu chưa có ảnh chụp đang mở. `git status` ở repo này đo được 0,3 giây |
| `PreToolUse` của `Edit`, `Write`, `NotebookEdit` | Việc 2, chỉ với file code |
| `Stop` | So với ảnh chụp, gộp việc 2, 3, 4, 5 và ICM vào một lời nhắc, rồi đóng ảnh chụp |

- Không còn hook trước lệnh shell, nên không lệnh nào bị chậm hay bị đoán nhầm.
- Khi `stop_hook_active` là true thì cho kết thúc, đúng như tài liệu khuyên. Lời nhắc dùng `additionalContext`, không
  hiện thành lỗi.
- Tin nhắn gửi giữa lượt không chụp lại, nên phần đổi trước đó không bị quên.
- Hook hỏng thì cho qua, báo một dòng và ghi log.

## Được và mất

| Được | Mất |
|---|---|
| Không còn lệnh shell nào bị chặn nhầm | Trừ research, lỗi chỉ bị phát hiện cuối lượt, sau khi file đã đổi |
| Research không lách được bằng cách gửi lại lệnh | Sửa nhỏ cũng phải tra hoặc ghi nguồn cũ |
| Hai skill luôn có trong phiên | 1.400 token cho cả phiên không code |
| Đổi code bằng cách nào cũng bị thấy | Project không có Git chỉ còn lời nhắc lúc mở phiên |
| Còn 15 luật nhỏ để kiểm, thay vì 32 | Không còn ép graphify, design, đọc spec, xem diff |

Hook vẫn không chứng minh được là skill đã được làm theo, chỉ chứng minh nội dung đã có trong phiên.

## Luật để kiểm

`START-SKILL`, `START-NOTES`, `GATE-RESEARCH`, `STOP-SOURCE`, `GUARD-UPSTREAM`, `STOP-TEST`, `STOP-COMMENT`, `STOP-ICM`,
`STOP-ONCE`, `STOP-SILENT` (không đổi gì thì im lặng), `SAFE-OUTPUT`, `SAFE-INPUT`, `SAFE-SPEED`, `SAFE-LOG`, `SAFE-INSTALL`.

Doctor gộp vào bộ test. Lệnh `check` riêng chỉ so bản đang cài với mã nguồn.

## Thứ tự làm

1. Nên commit bộ hiện tại làm điểm quay lại, khi chủ repo đồng ý. Chưa commit thì vẫn cài lại được bộ cũ, vì
   `scripts/rule_hooks.py` không bị sửa.
2. Viết test trước, rồi viết `scripts/claude_hooks.py` mới. Thực tế khoảng 330 dòng, vì gọi lại hàm trong
   `scripts/rule_hooks.py` thay vì chép.
3. Rút gọn constitution và tài liệu. Sửa câu "always load" hai skill trong `CLAUDE.md` toàn cục và bản mẫu.
4. Cài cho Claude, chạy bốn phiên mẫu: sửa code, làm tiếp việc cũ, chỉ hỏi đáp, sửa qua script. Muốn quay lại thì cài lại bộ cũ.
5. Dùng thử một tuần. Luật nào nhắc nhầm quá nửa số lần thì bỏ. Chỉ thêm luật khi cùng một lỗi thật xảy ra hai lần.
6. Codex và agy: chủ repo cho làm luôn, không chờ hết tuần. Phần khác nhau ở [codex-hooks.md](codex-hooks.md) và [agy-hooks.md](agy-hooks.md).

## Còn phải thử khi làm

- Nội dung skill đưa vào lúc mở phiên có được làm theo như khi nạp bằng công cụ `Skill` hay không.
- Dòng `Nguồn cũ` viết ngay trước lệnh sửa đã có trong transcript lúc `PreToolUse` chạy chưa. Nếu chưa thì chuyển việc đối
  chiếu dòng này sang cuối lượt.
- Quyền `Edit(/tools/*/**)` có khớp đúng trên Windows và có chặn `sed`, `>` trong Bash hay không.
- Thời gian chụp Git ở mỗi tin nhắn.

## Nguồn

[Hooks](https://code.claude.com/docs/en/hooks), [hướng dẫn hook](https://code.claude.com/docs/en/hooks-guide),
[quyền](https://code.claude.com/docs/en/permissions), [skill](https://code.claude.com/docs/en/skills),
[thực hành tốt](https://code.claude.com/docs/en/best-practices), log thật trong
[evidence.md](../specs/001-complete-claude-hook/evidence.md).
