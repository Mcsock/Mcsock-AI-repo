# Selective Agent Install, Rules & Upstream Sync

Thực hiện cài đặt và cấu hình theo đúng thứ tự: **1. ICM Architect** -> **2. Global Rules (`personal-config`)** -> **3. Chọn riêng nhánh Design hoặc Backend**. Tuyệt đối không copy hàng loạt toàn bộ skill vào một project.

## Bước 1: Thiết lập khung ICM cho Workspace mới
Khi project có nhiều bước lặp lại, kho tri thức hoặc cần map cấu trúc cho Agent:

```powershell
New-Item -ItemType Directory -Force -Path ".agents/skills" | Out-Null
Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\icm-architect" ".agents/skills/"
```

Tham khảo [skills/icm-architect/SKILL.md](../skills/icm-architect/SKILL.md) và kiểm tra link nội bộ bằng [_tools/links.py](../_tools/links.py).

## Bước 2: Áp dụng Global Rules & Template cấu hình (`personal-config/`)
Đồng bộ bộ luật chuẩn (`No Comments/Docstrings`, `400k` context hygiene, `ICM Routing`, `Selective Loading`, `Pre-Code User Intake + Prior-Art Search`) lên Antigravity, Codex và Claude Code:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-personal-config.ps1 -Mode Apply
powershell -ExecutionPolicy Bypass -File .\scripts\sync-personal-config.ps1 -Mode Apply -IncludeTemplates -DryRun
```

Xem chi tiết tại [personal-config/CONTEXT.md](../personal-config/CONTEXT.md).

## Bước 3: Nạp có chọn lọc theo Nhánh (Design vs Backend)

Luôn bắt đầu với core kỷ luật (`karpathy-guidelines` + các `fable-5` skill cần thiết), sau đó chỉ nạp thêm 1 trong 2 nhánh:

### 3A. Nhánh Design (UI, Design System, Figma, Motion, 3D, Video)
Xem hướng dẫn combo chi tiết tại [design-guide.md](design-guide.md) và danh mục tại [design/CONTEXT.md](../design/CONTEXT.md).

```powershell
New-Item -ItemType Directory -Force -Path ".agents/skills" | Out-Null
Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\karpathy-skills\skills\karpathy-guidelines" ".agents/skills/"
Copy-Item -Recurse -Force "<MCSOCK_REPO>\design\impeccable\.agents\skills\impeccable" ".agents/skills/"
Copy-Item -Recurse -Force "<MCSOCK_REPO>\design\shadcn-ui\skills\shadcn" ".agents/skills/"
```

Nếu làm Figma-to-Code, bật thêm `figma-context-mcp` + `chrome-devtools` theo snippet trong [mcp-servers/CONTEXT.md](../mcp-servers/CONTEXT.md).

### 3B. Nhánh Backend & Systems (API, Database, Architecture, QA, CLI, RE)
Xem hướng dẫn combo chi tiết tại [backend-guide.md](backend-guide.md).

```powershell
New-Item -ItemType Directory -Force -Path ".agents/skills" | Out-Null
Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\karpathy-skills\skills\karpathy-guidelines" ".agents/skills/"
Copy-Item -Recurse -Force "<MCSOCK_REPO>\skills\mattpocock-skills\tdd" ".agents/skills/"
```

Dùng `context7` (API docs), `graphify` (code AST), `auto-ontology` (DB/SQL) khi project cần; **không** nạp các thư viện `design/*` vào repo backend thuần.

- **Claude Code:** thay `.agents/skills/` bằng `.claude/skills/`.
- **Cursor:** copy nội dung `SKILL.md` vào `.cursor/rules/<skill-name>.mdc`.

## Bước 4: Đồng bộ Upstream (34 Repos) & Kiểm tra Link ICM

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-upstream.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\check-icm.ps1
```

Để chỉ cập nhật nhanh một vài repo cụ thể:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync-upstream.ps1 -Only impeccable,shadcn-ui
```

Xem [sync-upstream.ps1](../scripts/sync-upstream.ps1) và [check-icm.ps1](../scripts/check-icm.ps1). Giữ nguyên tên các thư mục con trong `skills/`, `design/`, `mcp-servers/`, `tools/`.
