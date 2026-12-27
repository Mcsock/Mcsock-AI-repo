---
title: Codex hooks
type: guide
description: Cài đặt, kiểm thử và bàn giao hook Codex trên Windows.
---

# Hook Codex và phần cần kiểm tra tiếp

## Inputs
- Reference: [Bộ xử lý Codex](../scripts/codex_hooks.py), [hàm dùng chung với Claude](../scripts/rule_hooks.py), [lệnh xem log](../scripts/hook_audit.py), [test Codex](../scripts/test_codex_hooks.py).
- Reference: [Sự kiện, định dạng và quyền chạy hook của OpenAI](https://learn.chatgpt.com/docs/hooks).

**Hook Codex cũng bắt research trước khi code.** Chủ repo đã bỏ quyết định loại trừ trước đó. Cách ghi nhận khác Claude, xem [Research](#research).

## Cài, duyệt và gỡ

Chạy từ thư mục gốc bằng Python 3.12 trở lên trên Windows.

```powershell
python -I -B -X utf8 scripts/codex_hooks.py install
```

1. Mở Codex CLI, gõ `/hooks`. Kiểm tra đường dẫn tới `mcsock-hooks/<version>/codex_hooks.py` và duyệt cả bốn mục. Duyệt `PostToolUse` trước `PreToolUse` để thao tác đọc được ghi nhận trước khi bật kiểm tra. Kiểm tra riêng các hook plugin nếu Codex báo `modified`. Trong app Codex Desktop, duyệt ở `codex://settings` > Hooks > User config.
2. Mở phiên mới. Nếu liên tục bị từ chối dù đã đọc skill, kiểm tra trust của `PostToolUse` và thử đọc bằng `Get-Content` với đường dẫn đầy đủ. Có thể tắt riêng `PreToolUse` trong `/hooks` khi chẩn đoán.
3. Chạy lại lệnh cài sau khi đổi mã hook, Python hoặc vị trí repo. Sau đó duyệt lại định nghĩa thay đổi. Agent Doctor không cài hay kiểm tra hook, [hook doctor](rule-hooks.md#hook-doctor) kiểm tra cả bản đã cài lẫn trạng thái duyệt.

Bộ cài gộp bốn mục vào `$CODEX_HOME/hooks.json` (mặc định `~/.codex/hooks.json`), sao lưu file đã có trước khi thay đổi và giữ các hook khác. Bản chạy là hai file Python được sao chép vào thư mục theo hash, kèm `repo.txt` lưu vị trí checkout. Không sửa bản sao trực tiếp. Các dấu trạng thái nằm dưới `mcsock-hooks/state`, được đặt tên theo hash và dọn sau 30 ngày lúc bắt đầu phiên. Hook chỉ đọc transcript để tìm dấu vết web search và không lưu nội dung chat.

Gỡ bằng `python -I -B -X utf8 scripts/codex_hooks.py uninstall` rồi mở phiên mới. Lệnh gỡ bỏ các mục đăng ký của bộ cài. Bản sao script, trạng thái và backup còn trên đĩa.

## Hành vi

| Sự kiện | Phạm vi |
|---|---|
| SessionStart | Nhắc hai skill, research, checkpoint khi resume/fork/compact, Graphify, Spec Kit và design nếu phù hợp. Xóa dấu đã đọc skill sau compact. |
| PreToolUse | Kiểm tra patch và lệnh shell nhận diện được. Yêu cầu research, chặn ghi vào upstream, kiểm tra ICM khi tạo CONTEXT.md, hai skill lập trình có trên máy, Graphify, spec và hướng dẫn design. Từ chối lần đầu khi phát hiện comment/docstring mới. |
| PostToolUse | Ghi nhận research, các lệnh đọc, query, sửa, kết quả test, file có trong diff và `view_image`. Test hỏng xóa kết quả đạt trước đó. |
| Stop | Trong project có Git, so các file code với mốc chụp trước lệnh đầu tiên có thể sửa file. Nhắc nếu sau lần sửa cuối chưa có test đạt, chưa xem đủ diff từng file, có comment mới hoặc bỏ qua skill, research. Chỉ nhắc lại khi có thay đổi mới, tối đa ba lần. Không có Git thì chỉ nhắc test. Ngoài ra nhắc một lần nếu thiếu ảnh hoặc cập nhật tasks.md, và trong repo này kiểm tra upstream, chạy ICM. |

## Research

WebSearch dựng sẵn của Codex không đi qua hook công cụ, nên hook ghi nhận research từ hai nguồn.

- **`PostToolUse`:** công cụ MCP tra tài liệu, tìm web, tìm trên GitHub (`web_run`, `query_docs`, `github_search`), trình duyệt mở trang ngoài, lệnh `gh search`, `gh api`, `curl`, `Invoke-WebRequest`, `ctx7`, `agent-reach`, `yt-dlp`, và lệnh đọc mã nguồn thư viện đã cài, kể cả in bằng `inspect.getsource`. Kết quả báo lỗi không được tính.
- **Transcript của phiên:** chỉ quét khi lượt hiện tại chưa có research. Tìm bản ghi `item_completed` có `type` là `Extension`, `kind` là `web.search` và có kết quả. Không lưu nội dung chat. File 94 MB mất khoảng 0,6 giây.

| Tình huống | Kết quả |
|---|---|
| Lần sửa code đầu, transcript đọc được và không có search | Chặn tới khi có research |
| Lần sửa code đầu, không đọc được transcript hoặc gặp định dạng lạ | Chặn một lần, gửi lại thì qua |
| Lượt sau chưa research | Nhắc một lần, gửi lại thì qua. Subagent được miễn |

OpenAI không cam kết giữ định dạng transcript. Nếu Codex đổi định dạng, hook chuyển sang chặn một lần. Hook chỉ biết đã search, không biết nguồn có tốt hay liên quan không.

## Design

Trước khi đổi giao diện phải đọc một hướng dẫn design, và `DESIGN.md` hoặc `MASTER.md` nếu dự án có. Sau khi đổi, `Stop` nhắc một lần nếu chưa xem ảnh kết quả.

| Nơi sửa | Tính là design khi |
|---|---|
| Code giao diện (CSS, HTML, JSX, theme) | Dòng thay đổi ảnh hưởng giao diện. Cần đọc `ui-ux-pro-max` |
| Canva `edit_design` | Có thao tác khác ngoài sửa chữ, tiêu đề và ghi chú. Chỉ lưu (`finalize`) thì không tính |
| Canva `create_design`, `generate_image`, `resize_design`; tạo ảnh dựng sẵn; Figma | Luôn tính |
| Google Slides, Docs, Sheets (`google_drive_batch_update_*`) | Có yêu cầu đổi định dạng hoặc bố cục, không chỉ nhập chữ hay số liệu |
| Script tạo slide, Word, Excel, PDF, biểu đồ, kể cả `@oai/artifact-tool` trong file hoặc trong `node_repl`, `cua_repl` | Gọi thư viện và có lệnh định dạng hoặc thêm hình |

- **Hướng dẫn được tính:** craft floor của impeccable, các skill design của repo, và `style_guidelines.md` trong plugin presentations, documents, spreadsheets của OpenAI.
- **Đã xem ảnh:** `view_image`, hoặc kết quả có chứa ảnh từ Chrome DevTools, agent-desktop, `node_repl`, `cua_repl`, thumbnail của Google Slides và công cụ tạo ảnh. Canva thường chỉ trả link thumbnail và mô tả bố cục, nên phải mở ảnh ra xem.

## Log

Hook Codex ghi chung log với hook Claude. Cách đọc log và chạy `hook_audit.py` nằm ở [Log and audit](rule-hooks.md#log-and-audit). Với Codex, audit báo `NOHOOK` khi một lệnh có `PostToolUse` nhưng thiếu `PreToolUse`. Lệnh thiếu cả hai thì audit chưa thấy được.

## Bàn giao cho Claude

**Đã sửa ngày 27/12/2026**, sau khi Claude và Codex cùng audit

- Output một dòng dài hoặc nhiều dòng trống không còn làm `PostToolUse` treo quá 30 giây.
- `graphify query` báo lỗi, `pytest --collect-only`, `git diff --quiet` và tên thư viện nằm trong mẫu tìm của `rg` không còn được tính.
- Script chỉ đọc file upstream không còn bị chặn. Bộ cài kiểm tra lại `hooks.json` ngay trước khi thay và biên dịch sẵn `rule_hooks.py`.
- `DESIGN.md` và `spec.md` của project khác, `git diff --stat`, đọc vài dòng đầu của skill không còn được tính.
- `read_file`, `view_image` và `Skill` chỉ còn đi qua `PostToolUse`, bớt một lần chạy hook cho mỗi lần đọc.
- Văn bản nằm sau một dòng thụt đầu trùng tên mốc heredoc không còn bị tính là lệnh đã chạy.
- `Stop` có 60 giây thay vì 30, các bước Git và ICM bên trong dùng chung 50 giây.
- Lệnh sửa file hoặc patch chỉ được nhắc tới trong tài liệu, commit message hay chuỗi tìm kiếm không còn bị coi là sửa file thật. Trước đây nó có thể chặn hẳn khi nhắc tới file upstream.
- `Set-Location sub; Set-Content a.py` tính đúng `sub/a.py`. `Remove-Item -Force a.py` và đường dẫn qua biến đã được nhận ra. `$r = graphify query ...` được tính là đã query.
- Bản cài `37a5786e661c3255` có các sửa đổi trên và các sửa đổi chung ở [hook Claude](rule-hooks.md). Đã duyệt và chạy đúng trong một phiên `codex exec` thật: hai lệnh từng bị báo nhầm đi qua, lệnh sửa code khi chưa đọc skill bị chặn.
- Còn hở: diff bị Codex cắt bớt không được tính, hãy xem từng file. Lệnh chạy test rồi mới sửa code vẫn được tính là đã test. Các giới hạn khác ở [Limits of the older set](rule-hooks.md#limits-of-the-older-set).

**Đã sửa ngày 26/12/2026**

- Ghi Markdown qua biến (`$file`, `open(p, 'w')`, `writeFileSync(p)`) không còn bị coi là sửa code. `script_targets()` đọc giá trị gán cho biến. Biến không xác định được giá trị vẫn xử lý thận trọng như cũ. Hook Claude dùng chung bản sửa này.
- Test thất bại không còn được ghi nhận là đã chạy. Codex 0.180 chạy `PostToolUse` cả khi lệnh shell thất bại và chỉ gửi output, không kèm mã thoát ([mã nguồn](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/core/src/tools/context.rs)). Hook nhận biết lỗi qua nội dung output (`TEST_FAILED`, `NOT_READ`). Công cụ test báo lỗi theo cách khác vẫn có thể lọt.

Ưu tiên kiểm thử trong phiên Codex thật đã duyệt. Không tự sửa hash trust.

1. **Trạng thái thực tế.** Đối chiếu sự kiện thật của lệnh kéo dài qua `write_stdin` và MCP với `success()`. Phần shell và `apply_patch` đã đối chiếu với mã nguồn và chạy đúng trong phiên `codex exec` thật.
2. **Nhận diện thao tác.** Regex ghi nhận tên skill trong lệnh đọc thành công. Nó có thể tính cả lệnh đọc một phần hoặc bỏ qua alias, đường dẫn qua biến, skill tự nạp và thao tác bằng giao diện. Hook kiểm tra theo phiên. Chưa tách riêng các tác vụ hay subagent cùng session ID. Nếu bật một nửa các hook, kiểm tra trước khi sửa có thể lặp.
3. **Patch và shell.** Kiểm tra patch nhiều hunk, code Python không đủ ngữ cảnh, shell lồng nhau, chuyển thư mục và đường dẫn động. Phần so comment chỉ dùng dòng thêm/xóa. Các lệnh ghi gián tiếp hoặc thay đổi hàng loạt có thể lọt hoặc bị báo nhầm. Quy tắc code bỏ qua thư mục tạm theo Claude. Khi gặp comment bắt buộc hoặc báo nhầm, gửi lại đúng patch một lần. Không dùng hook này làm ranh giới bảo mật.
4. **Graphify và Spec Kit.** Dùng cách tìm project và đếm file của Claude. Thời gian quét đầu phiên phụ thuộc repo. Chỉ yêu cầu query trước sửa code khi nhận ra project lớn, skill và CLI có sẵn. Chưa chặn tìm kiếm diện rộng. Kiểm tra thêm trường hợp có CLI nhưng thiếu graph hoặc query lỗi. Spec Kit chỉ áp dụng khi tìm thấy feature, không tự khởi tạo.
5. **Design.** Phiên `codex exec` thật ngày 26/12/2026 đã chạy đúng với CSS (chặn, cho qua, nhắc xem ảnh, nhận ảnh chụp Chrome DevTools) và bước chặn Canva. Tên hook nhận được là `mcp__codex_apps__canva__edit_design`. Chưa thử sửa Canva thành công, Google Slides và tạo ảnh. Chưa bắt Canva `merge_designs`, điều khiển Office trực tiếp và thao tác design bằng chuột. Một ảnh không liên quan vẫn làm mất lời nhắc. Cần kiểm tra output bằng mắt.
6. **Phạm vi triển khai.** Chưa kiểm chứng trên máy thứ hai, thư mục Python có dấu cách hoặc sau khi di chuyển repo. Nếu sửa code dùng chung, chạy cả hai bộ test rồi cài lại bản Codex. Giữ nguyên hook Claude và plugin Ponytail.

## Check

Kết quả ngày 27/12/2026 trên Windows, Codex CLI 0.180.0

- Sau khi duyệt lại, một phiên `codex exec` thật trên project Git nhỏ ghi đủ 21 lần hook chạy, khớp với bản ghi của Codex. Lần sửa đầu bị từ chối vì chưa research, qua sau khi dùng web search. Đây là lần đầu thấy bước này trong phiên thật.
- `Stop` thấy đủ ba file đã đổi, gồm một file do script sửa, và công nhận test cùng diff đã xem.
- 44 test Codex, 103 test Claude và 21 test agy đều qua.

Kết quả ngày 26/12/2026 trên Windows, Codex CLI 0.180.0-alpha.5.1

- `hooks/list` báo cả bốn hook người dùng và ba hook plugin Ponytail là `trusted`. Không có cảnh báo cấu hình.
- Desktop đã chặn lệnh, ghi nhận việc đọc skill và cho phép thử lại trong cùng phiên. Phiên `codex exec --ephemeral` dùng phản hồi giả lập qua localhost đã nhận lời nhắc khởi động và chặn patch Python khi chưa đọc skill.
- CLI lồng chạy từ bên trong Codex Desktop chưa chạy trọn luồng. Lệnh shell báo `app runtime provisioning service is unavailable`, patch Markdown báo `approval request failed`. Thử lại ở cửa sổ CLI bình thường. Đừng hạ sandbox để chạy test.
- Lệnh đã cài qua bài thử với dữ liệu sự kiện giả lập, kể cả `Stop`, `fork`, `compact` và đầu ra test lỗi. Chưa xác nhận trực tiếp fork/compact thật và dịch vụ design thật.
- Sau bản sửa, một phiên `codex exec` thật (0.180.0, sandbox `workspace-write`) đã chạy trọn luồng: ghi nhận việc đọc skill, cho sửa code, không chặn ghi Markdown qua biến, và giữ lại ở `Stop` khi test thất bại. Test đạt thì kết thúc được. Phiên này đọc skill trước khi sửa nên không gặp bước từ chối.
- Phần research, bốn phiên `codex exec` thật sau khi duyệt lại: web search dựng sẵn được nhận ra từ transcript (2 phiên) và đọc mã nguồn thư viện chuẩn được tính (1 phiên), đều sửa code ngay. Yêu cầu tiếp theo trong phiên cũ bị từ chối một lần, gửi lại thì qua.
- Lần sửa đầu khi chưa research mới kiểm tra bằng sự kiện giả lập gửi vào bản đã cài, kèm transcript Codex thật không có search: bị chặn cả ba lần, qua sau khi dùng Context7. Ngày đó chưa gặp trong phiên thật, vì Codex luôn research trước theo global rules.

```powershell
python -X utf8 scripts/hook_doctor.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check-icm.ps1
```

Thử trong một project Git nhỏ, bên ngoài thư mục temp. Gửi patch Python trước khi đọc skill, kiểm tra bị từ chối. Đọc hai SKILL.md bằng `Get-Content` rồi thử lại. Search một lần bằng web search dựng sẵn hoặc Context7, nếu không vẫn bị chặn. Sau khi sửa, thử kết thúc khi thiếu test và diff. Chạy test, xem diff, kiểm tra không bị nhắc lại. Thử compact rồi kiểm tra yêu cầu đọc lại hai skill. Đối chiếu kết quả với [checkpoint](../PROGRESS.md).
