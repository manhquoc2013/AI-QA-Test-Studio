# KẾ HOẠCH TRIỂN KHAI — AI QA Test Studio

> **Trạng thái:** bản kế hoạch khởi tạo (proposed). Chưa có dòng mã nào trong workspace.
> **Nguồn uy quyền:** `docs/AI QA TEST STUDIO (PYTHON + RUST) — TÀI LIỆU KIẾN TRÚC & ĐẶC TẢ CHI TIẾT (MASTER SPECIFICATION)` — viết tắt **MS v2.0** (`2.0.0-DETAILED`).
> **Bộ đọc hiểu:** `KNOWLEDGE_BASE.md` §Phần A (KB-001..KB-016) — mỗi mục tham chiếu số dòng của MS v2.0.
> **Chỉ mục:** `INDEX.md`. **Hướng dẫn vận hành SDLC workspace:** `docs/SDLC_WORKSPACE.md`.
> **Ngày lập:** 2026-11-28 · **Cơ sở git:** `0102ce4da`

---

## 1. Mục tiêu và phạm vi

**Mục tiêu sản phẩm.** Một studio QA/test-automation khép kín: nhận chat hoặc tài liệu → sinh **Test Story → Test Scenario → Test Case** theo ISO/IEEE 29119 → ánh xạ lên UI thật (`UNBOUND → BOUND`) → sinh script POM → thực thi và **Dual-Loop Self-Healing** → xuất gói bằng chứng và báo cáo kiểm toán.

**Phạm vi của kế hoạch này.** Phân rã dự án thành module, chia từng module thành feature, và liệt kê task thực thi được cho từng feature — đủ để mỗi module được đưa vào pipeline SDLC riêng. Kế hoạch **không** thay thế MS v2.0: mọi chi tiết kỹ thuật vẫn đọc từ MS v2.0.

**Ngoài phạm vi.** Viết mã nguồn (workspace hiện chỉ có đặc tả); mua/thuê dịch vụ; dữ liệu khách hàng thật.

### 1.1. Nguyên tắc phân rã

1. **Một module = một biên dịch/giao vận được độc lập** (một service, một cụm crate, một app), để mỗi module có một pipeline SDLC riêng và có thể nghiệm thu riêng.
2. **Phân rã bám theo 6 bất biến kiến trúc** (KB-001) — ranh giới module chính là ranh giới bất biến: tách UI/orchestrator/execution, SOP-driven, không raw HTML vào LLM, kiểm soát token, self-healing có ngưỡng, zero-leak outbound.
3. **Phân rã bám theo lộ trình 4 giai đoạn của MS v2.0 §11** (KB-016) — thứ tự module trùng thứ tự giá trị giao được, không trùng thứ tự "dễ làm trước".
4. **Task phải kiểm chứng được** — mỗi task có kết quả quan sát được (file, bảng, hành vi, con số), không có task "tìm hiểu X".

---

## 2. GIẢ ĐỊNH (cần người dùng xác nhận — xem §7)

Các giả định dưới đây **không** nằm trong MS v2.0 hoặc MS v2.0 không quy định rõ; chúng được ghi ra để người dùng bác bỏ, không phải để mặc định đúng. Bảng A-01..A-09 giữ nguyên nội dung gốc; §2.1 cho biết cái nào đã được chốt.

| ID | Giả định | Vì sao cần | Hệ quả nếu sai |
|---|---|---|---|
| **A-01** | Công nghệ giữ nguyên như MS v2.0: **Rust (Tauri v2 + tokio)** cho shell/supervisor/native MCP, **Python 3.12+ (autogen-agentchat, FastAPI, Pydantic v2)** cho orchestrator, **SQLite (WAL + FTS5)** cho tri thức, **React + TypeScript** cho UI. | MS v2.0 §2 là đặc tả duy nhất hiện có. | Đổi stack ⇒ phân rã module thay đổi tại M-006 (MCP Rust) và M-008 (Tauri UI). |
| **A-02** | AutoGen dùng bản `autogen-agentchat` dù upstream đã **ARCHIVED** (KB-104). Chấp nhận rủi ro này trong MVP. | MS v2.0 chọn AutoGen; kho tham khảo ghi nhận repo archived. | Nếu loại AutoGen ⇒ M-005 phải viết lại quanh LangGraph/khung khác; phân rã feature giữ nguyên, task đổi. |
| **A-03** | Mô hình LLM: gọi qua provider tương thích OpenAI; **chưa chốt** model nào cho tác vụ nào (MS v2.0 §4.5 Gaps). Kế hoạch chỉ ràng buộc "mọi lời gọi đi qua một adapter duy nhất". | Cần một điểm cấu hình để không rải API key khắp code. | Ảnh hưởng M-003 (SecretMasker) và M-005 (adapter). |
| **A-04** | Một người dùng cục bộ, **không có xác thực nhiều người** trong MVP (app desktop). | MS v2.0 không mô tả auth/RBAC. | Nếu cần multi-user ⇒ thêm module auth + đổi schema `projects`. |
| **A-05** | Bằng chứng (`evidence_dir`) ghi trong workspace của **dự án đích** dưới `qa-evidence/<run_id>/<case_id>/`. | MS v2.0 §6.3 nêu 4 file bằng chứng nhưng không nêu đường dẫn (Gaps §4.1 #6). | Đổi chỗ lưu ⇒ chỉ sửa M-007. |
| **A-06** | Đơn ngữ tài liệu và mã trong repo: **tiếng Việt cho tài liệu/báo cáo, tiếng Anh cho định danh mã** (tên biến, bảng, endpoint, enum). MS v2.0 đã dùng enum tiếng Anh. | Tránh trộn hai ngôn ngữ trong cùng một tầng. | Ảnh hưởng toàn bộ quy ước đặt tên. |
| **A-07** | Nền tảng chạy MVP: **macOS + Windows** (Tauri v2). Linux để sau. | Không có trong MS; cần để chốt CI. | Đổi CI (M-001 F-003). |
| **A-08** | Kho `knowledges/` chỉ là **tham khảo đối chiếu**, không được import vào sản phẩm. | INDEX §4.2 #10 xác nhận chưa có liên hệ mã nào. | Nếu muốn tái dùng mã ⇒ cần đánh giá giấy phép từng repo trước. |
| **A-09** | Đặc tả mới nhất là **v2.0.0-DETAILED**; tài liệu v1.0 chỉ để đối chiếu lịch sử và không được dùng làm nguồn. | INDEX §1 ghi rõ v2.0 thay thế v1.0. | Nếu v1.0 còn giá trị ⇒ phải hợp nhất thủ công trước khi code. |

### 2.1. Quyết định đã chốt (người dùng xác nhận 2026-11-28)

Các mục dưới đây **không còn là giả định** — đã chốt và là ràng buộc thi công.

| ID | Quyết định | Thay cho | Ảnh hưởng task |
|---|---|---|---|
| **D-01** | Giữ nguyên stack MS v2.0: Rust/Tauri v2 + tokio, Python 3.12+, SQLite WAL+FTS5, React/TS. | A-01 (xác nhận) | Không đổi phân rã |
| **D-02** | **Bỏ AutoGen.** Giữ 4 vai + TaskStep DAG, cài bằng vòng điều phối nội bộ mỏng sau interface `AgentRuntime`. | A-02 (đảo) | M-001 F-002, M-005 F-014 |
| **D-03** | GĐ1 chỉ **kích hoạt** 2 intent mode đầu; đăng ký đủ 4 route + hợp đồng payload ngay từ đầu. | Q-01 | M-004 F-010 |
| **D-04** | Khoá idempotency cho từng batch và từng step để resume/retry không sinh case trùng, không ghi dở dang. | mới | M-002 F-004, M-004 F-013, M-007 F-021 |
| **D-05** | `AgentRuntime` có 2 hook bắt buộc: **pre-call** (SecretMasker + kiểm tra budget/token) và **post-call** (validate Pydantic, fail ⇒ retry kèm lỗi, hết retry ⇒ `FAILED`). | mới | M-005 F-014, M-003 F-009 |
| **D-06** | MVP chỉ sinh POM `playwright-python`; `playwright-ts`/`dotnet` để sau MVP nhưng giữ điểm mở rộng. | Q-06 | M-006 F-020 |
| **D-07** | Bằng chứng lưu ở **thư mục dữ liệu ứng dụng** `~/.ai-qa-test-studio/evidence/<project_id>/<run_id>/<case_id>/`, không ghi vào cây mã dự án đích; chỉ xuất/link bản tóm tắt khi người dùng yêu cầu. | A-05 (thay) | M-007 F-022 |
| **D-08** | Xác nhận A-04 (một người dùng local), A-07 (macOS + Windows), A-09 (đổi tên đặc tả về `docs/MASTER_SPECIFICATION.md`). Việc đổi tên thực thi ở M-001 F-001 kèm quét lại mọi tham chiếu. | A-04, A-07, A-09 | M-001 F-001/F-003 |
| **D-09** | LLM: **adapter OpenAI-compatible** duy nhất, model chọn theo cấu hình; `max_tokens` động theo tác vụ; Auto-Continuation 15–25 case/batch. Chạy được cả local (Ollama) lẫn cloud (OpenAI/DeepSeek/Claude) không sửa code lõi. | Q-03 | M-005 F-014, M-004 F-013 |
| **D-10** | `knowledges/` **chỉ tham khảo tư duy/thiết kế**, không copy mã nguồn vào sản phẩm. | Q-09 | Ràng buộc khi review, không chạm task |
| **D-11** | **Không deadline cứng**; triển khai tuần tự GĐ1 → GĐ2 → GĐ3 → GĐ4, nghiệm thu sạch từng giai đoạn trước khi mở giai đoạn sau. | Q-10 | Giữ nguyên thứ tự §5 |
| **D-12** | Bảng `projects` thêm cột `evidence_root_dir TEXT NULL`; Project Settings cho nhập đường dẫn. Trống ⇒ `<app_data_dir>/evidence/<project_id>/<run_id>/<case_id>/`. Nhập tương đối (theo `workspace_path`) hoặc tuyệt đối ⇒ lưu thẳng vào đó, và **tự sinh `.gitignore`** trong thư mục evidence nếu nó nằm trong repo Git của dự án đích. | Q-07 (mở rộng D-07) | M-002 F-004, M-007 F-022, M-008 F-026 |

---

## 3. BẢN ĐỒ MODULE

| ID | Module | Vai trò | GĐ | Phụ thuộc | Feature | Ưu tiên |
|---|---|---|---|---|---|---|
| **M-001** | Nền tảng monorepo & bất biến | Khung repo, toolchain, CI, ADR ghi 6 bất biến | 1 | — | 3 | P0 |
| **M-002** | Lưu trữ & mô hình SOP | SQLite WAL+FTS5, 9 bảng, repository, Pydantic ISO 29119 | 1 | M-001 | 4 | P0 |
| **M-003** | Bảo mật outbound | `SecretMasker` — chặn rò bí mật trước mọi lời gọi LLM/log | 1 | M-001 | 2 | P0 |
| **M-004** | Tiếp nhận & chunking | 4 intent mode, parser tài liệu, chunk FTS5, auto-continuation | 1 | M-002, M-003 | 4 | P0 |
| **M-005** | Dịch vụ Orchestrator | `OrchestratorAgent`, `TestArchitectAgent`, FastAPI + WebSocket | 1 | M-002, M-003, M-004 | 3 | P0 |
| **M-006** | Lớp MCP runtime (Rust) | `qa-runner-mcp`, `qa-workspace-mcp`, cầu `@playwright/mcp`, `BrowserCoderAgent` | 2 | M-005 | 4 | P1 |
| **M-007** | Self-healing & Evidence | Dual-Loop 0.65/0.85, `healing_patches`, gói bằng chứng 4 file | 3 | M-006 | 3 | P1 |
| **M-008** | Desktop app (Tauri + React) | Supervisor tiến trình, UI 3 cột, stream agent | 4 | M-005, M-007 | 4 | P2 |

**Tổng:** 8 module · 27 feature · 4 giai đoạn.

```mermaid
flowchart LR
  M001[M-001 Nền tảng] --> M002[M-002 Lưu trữ]
  M001 --> M003[M-003 Bảo mật]
  M002 --> M004[M-004 Tiếp nhận]
  M003 --> M004
  M004 --> M005[M-005 Orchestrator]
  M005 --> M006[M-006 MCP Rust]
  M006 --> M007[M-007 Self-healing]
  M005 -.-> M008[M-008 Desktop UI]
  M007 --> M008
```

Đường găng: **M-001 → M-002 → M-004 → M-005 → M-006 → M-007 → M-008**. M-003 có thể chạy song song với M-002 ngay sau M-001; UI (M-008) có thể dựng khung với dữ liệu giả từ sớm nhưng chỉ nghiệm thu sau M-007.

---

## 4. CHI TIẾT MODULE VÀ TASK

Quy ước: mỗi feature có `ID · tên · mục tiêu · task (checkbox) · tiêu chí hoàn tất (DoD)`. Task viết ở dạng hành động kiểm chứng được. Định danh F-NNN là duy nhất toàn dự án.

### M-001 — Nền tảng monorepo & bất biến kiến trúc

**Mục tiêu:** dựng khung monorepo đúng MS v2.0 §9 (KB-014), khoá 6 bất biến thành thứ máy kiểm được, và có CI chạy được cả Rust lẫn Python.

**F-001 · Monorepo skeleton & toolchain**
- Tạo `apps/desktop-ui/`, `crates/qa-runner-mcp|qa-workspace-mcp|qa-core-py`, `services/agent-orchestrator/app/…`, `docs/` theo KB-014.
- Chốt cách đặt tên: đổi `docs/MASTER_SPECIFICATION.md` thành tên thống nhất (Gaps §4.1 #7) và trỏ lại từ mọi tài liệu.
- Cấu hình Rust workspace (`cargo`), Python project (`pyproject.toml`, uv/poetry), Node workspace cho `apps/desktop-ui`.
- Viết `AGENTS.md` gốc: lệnh build/test/lint thật của repo.
- **DoD:** clone sạch → `cargo check`, `uv sync`, `npm ci` chạy xanh; `AGENTS.md` nêu đúng 3 lệnh đó.

**F-002 · Sổ tay bất biến (ADR + kiểm tra tĩnh)**
- Viết `docs/adr/` 6 ADR tương ứng 6 bất biến KB-001 (mỗi ADR: bất biến, cách cưỡng chế, nơi kiểm tra).
- Thêm ADR-007 ghi quyết định **D-02: không dùng AutoGen** — lý do (upstream archived, bất biến #2 cấm agent chat tự do) và hợp đồng `AgentRuntime` thay thế.
- Thêm kiểm tra tự động tối thiểu: lint cấm import chéo tầng (UI không import orchestrator; orchestrator không import crate Rust trực tiếp).
- **DoD:** phá luật import bằng một commit thử → CI đỏ; ADR được link từ `docs/SDLC_WORKSPACE.md`.

**F-003 · Dev environment & CI**
- `docker-compose` (hoặc script) cho môi trường dev; `.env.example` (không chứa khoá thật).
- CI: build ma trận macOS + Windows (A-07), chạy lint/typecheck/unit test 3 tầng.
- **DoD:** pipeline CI xanh trên nhánh chính; thời gian phản hồi < 10 phút.

---

### M-002 — Lưu trữ & mô hình SOP

**Mục tiêu:** một nguồn sự thật duy nhất cho trạng thái QA — SQLite WAL + FTS5 (KB-008) — và bộ mô hình Pydantic ISO/IEEE 29119 (KB-007) mà mọi agent trao đổi qua đó.

**F-004 · Schema & migration**
- Tạo 9 bảng đúng DDL KB-008 + 4 index; PRAGMA bắt buộc (`WAL`, `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=5000`).
- Hệ migration có version (không sửa DDL tại chỗ), có lệnh `up/down` và kiểm tra drift.
- Giải quyết 2 điểm Gaps: `payload_json` có tách cột cho `steps`/`test_data` hay không; `fts5_rowid` tường minh cho `document_chunks_fts`.
- Thêm khoá idempotency **D-04**: `batch_key` (UNIQUE theo project+doc+scenario+ordinal) và `step_key` (UNIQUE theo run) để chạy lại sau khi ngắt không sinh bản ghi trùng.
- Thêm cột `evidence_root_dir TEXT NULL` vào `projects` (**D-12**) kèm migration; `NULL` = dùng thư mục dữ liệu ứng dụng.
- **DoD:** DB mới tạo từ migration có đúng 9 bảng + 4 index; test khẳng định PRAGMA; migration chạy lại là no-op.

**F-005 · Repository layer**
- Lớp repository chuẩn hoá mọi truy cập (không SQL rải rác); transaction theo use-case; retry khi `SQLITE_BUSY`.
- **Single Writer Queue**: mọi thao tác ghi đi qua một worker/lock tuần tự ở tầng repository; `FTS5 rebuild/optimize` tách khỏi luồng ghi batch để test 8 writer không gặp `SQLITE_BUSY_SNAPSHOT`.
- Test song song: N writer đồng thời không mất bản ghi (chứng minh `busy_timeout` + WAL đủ).
- **DoD:** test đồng thời 8 writer × 200 bản ghi, không lỗi, không mất dòng.

**F-006 · Chỉ mục FTS5 & tìm kiếm**
- Bảng ảo `document_chunks_fts` với `tokenize='unicode61 remove_diacritics 2'`; đồng bộ insert/update/delete chunk.
- API tìm kiếm: `MATCH` + xếp hạng, trả `section_path` + độ liên quan.
- **DoD:** truy vấn không dấu ("kiem thu dang nhap") trả đúng chunk có dấu; p95 < 100 ms trên 10.000 chunk.

**F-007 · Mô hình SOP & ISO 29119**
- Pydantic v2 models: `Story → Scenario → TestCase` với đủ trường tối thiểu KB-007; enum `test_type`, `priority`, `binding_status`, `review_flag`.
- Validator chặn case thiếu trường bắt buộc; serializer ghi/đọc `payload_json` không mất dữ liệu.
- **DoD:** golden-file JSON mẫu (KB-007 `:262-320`) parse → serialize → so khớp từng byte; case thiếu `steps` bị từ chối kèm lỗi rõ ràng.

---

### M-003 — Bảo mật outbound (Zero-Leak)

**Mục tiêu:** không một chuỗi nào rời tiến trình tới LLM hoặc file log mà chưa qua `SecretMasker` (KB-012).

**F-008 · `SecretMasker`**
- Nhận diện: `sk-…`, `ghp_…`, `AIza…`, `Bearer <token>`, JWT `eyJ…`, cặp `password=|pwd=|secret=|token=|api_key=`, connection string (`Server=…;Password=…;`, `postgres://`, `mongodb+srv://`), khối `-----BEGIN … PRIVATE KEY-----`.
- Thay bằng đúng placeholder `[REDACTED_API_KEY]`, `[REDACTED_JWT]`, `[REDACTED_PASSWORD]`, `[REDACTED_CONN_STR]`, `[REDACTED_PRIVATE_KEY]` (không dùng `[MASKED_*]` của v1.0).
- Test corpus dương/âm; đo false-positive trên log thật của repo.
- **DoD:** 100% mẫu trong bộ test bị che đúng nhãn; không có false-positive trên 1.000 dòng log mẫu.

**F-009 · Cổng outbound duy nhất**
- Bọc mọi điểm gọi LLM và mọi logger qua một cổng; test khẳng định không tồn tại đường gọi bypass (lint/AST check).
- **DoD:** thêm một lời gọi LLM "trần" → CI đỏ; log của một lượt chạy đầy đủ không chứa chuỗi bí mật nào.

---

### M-004 — Tiếp nhận & chunking

**Mục tiêu:** biến chat/tài liệu thô thành ngữ cảnh có cấu trúc, có chỉ mục, và sinh theo lô không vỡ JSON (KB-004, KB-005).

**F-010 · Intent Router (4 mode)**
- Đăng ký đủ 4 mode `CHAT_QUICK_CASE` / `DOC_INGEST_AND_GENERATE` / `SYNC_AND_AUTOMATE` / `EXECUTE_AND_HEAL` **kèm hợp đồng payload chốt ngay từ router**; GĐ1 chỉ kích hoạt 2 mode đầu, hai mode sau trả `NOT_ENABLED_IN_PHASE` cho tới GĐ2/GĐ3 (**D-03**).
- Chat mơ hồ ⇒ mọi suy diễn gắn `review_flag = ASSUMPTION_NEEDS_REVIEW`.
- **DoD:** bộ 30 câu mẫu phân loại đúng ≥ 28; mọi câu mơ hồ có cờ review.

**F-011 · Parser tài liệu**
- Hỗ trợ `.md/.docx/.pdf/.xlsx/.csv/OpenAPI/SQL schema/ảnh UI/code/URL` (KB-004 `source_type`).
- Chuẩn hoá về Markdown/JSON trung gian; lưu `source_documents` kèm `checksum_sha256` (chống nạp trùng).
- **DoD:** mỗi định dạng có fixture và test; nạp lại cùng file không tạo bản ghi trùng.

**F-012 · Chunker + chỉ mục**
- Chia theo heading; fallback sliding window có overlap nhỏ; lưu `doc_id`, `section_path`, `content`, `token_estimate`.
- **DoD:** tài liệu 200 trang → chunk ≤ ngưỡng token cấu hình; 100% chunk tìm được qua FTS5.

**F-013 · Vòng lặp Auto-Continuation**
- Batch 15–25 case/lần (hoặc theo Scenario); ghi DB sau mỗi batch; dừng khi hết Scenario hoặc đạt `max_batches`; phát event tiến độ.
- Retry parse JSON tối đa 2 lần rồi báo lỗi có ngữ cảnh.
- Mỗi batch mang `batch_key` tất định (**D-04**); ngắt giữa chừng rồi chạy lại không sinh case trùng và không bỏ dở batch đang ghi.
- Prompt của batch kế tiếp mang thêm `batch_index` + danh sách `generated_case_codes` đã sinh, để model không lặp case cũ và không lệch mã `TC-xxx` khi nối tiếp.
- **DoD:** tài liệu sinh > 100 case không đứt batch, không mất case; ngắt giữa chừng và chạy lại không sinh trùng.

---

### M-005 — Dịch vụ Orchestrator

**Mục tiêu:** bộ não điều phối — `OrchestratorAgent` + `TestArchitectAgent` + cầu FastAPI/WebSocket (KB-003, KB-006, KB-015).

**F-014 · `OrchestratorAgent` & TaskStep DAG**
- DAG `ingest → generate_cases → bind_ui → generate_script → run_test → heal`; mỗi bước có thứ tự, phụ thuộc, trạng thái.
- Điều phối qua SOP artifact (JSON/YAML có schema) — **cấm** chat tự do giữa agent (bất biến 2). Cài trên `AgentRuntime` nội bộ, **không** dùng AutoGen (**D-02**).
- `AgentRuntime` có 2 hook bắt buộc (**D-05**): **pre-call** — `SecretMasker` + kiểm tra budget/token trước khi gửi payload; **post-call** — validate Pydantic, fail ⇒ retry kèm lỗi validation, hết retry ⇒ `FAILED` kèm lý do hiển thị được trên UI.
- Gọi model qua adapter **OpenAI-compatible** duy nhất (**D-09**): model + `max_tokens` lấy từ cấu hình theo tác vụ; đổi provider không sửa code lõi.
- **DoD:** một yêu cầu mẫu chạy hết DAG với dữ liệu giả cho bước 4–6; đồ thị bước ghi lại được và phát lại được.

**F-015 · `TestArchitectAgent`**
- Sinh `Story → Scenario → TestCase` phủ Happy/Negative/Boundary/Edge; tra FTS5 để lấy ngữ cảnh đúng đoạn.
- Tuân thủ ISO 29119 qua M-002 F-007; phần suy diễn gắn cờ review.
- **DoD:** từ một SRS mẫu sinh cây hợp lệ 100% qua validator, có đủ 4 nhóm case, mọi case `UNBOUND`.

**F-016 · FastAPI + WebSocket bridge**
- REST tối thiểu (project, import, chạy suite) và các event KB-015: `session.started`, `agent.status`, `sop.updated`, `test.progress`, `healing.diff_ready`, `session.completed/error`.
- Chốt payload schema từng event (Gaps §4.1 #4) và ghi vào `docs/contracts/`. Sinh **một nguồn hợp đồng dùng chung** (JSON Schema/OpenAPI) cho cả Rust↔Python, và chạy test tích hợp contract trong CI trước khi đóng gói — chặn lệch phiên bản IPC giữa Tauri/MCP và `AgentRuntime`.
- **DoD:** client thử subscribe nhận đủ chuỗi event của một lượt chạy; contract có test schema.

---

### M-006 — Lớp MCP runtime (Rust)

**Mục tiêu:** đưa mọi tác vụ nặng/không an toàn ra khỏi tiến trình chính qua MCP (bất biến 1) và ánh xạ case lên UI thật (KB-010, KB-015).

**F-017 · `qa-runner-mcp`**
- Tool `run_tests` (`timeout_sec`, trả `exit_code`, kết quả từng case, đường dẫn bằng chứng) và `collect_evidence`.
- Chạy CLI test trong process group riêng; hết thời gian ⇒ kill cả nhóm, không để mồ côi.
- **DoD:** test chủ động treo tiến trình con → bị kill sạch sau timeout; không còn tiến trình mồ côi (kiểm bằng `ps`).

**F-018 · `qa-workspace-mcp`**
- `list_files`/`read_file` chặn path traversal ra ngoài workspace; `preview_diff`/`apply_patch` kiểm checksum trước khi ghi.
- **DoD:** đường dẫn `../../etc/passwd` bị từ chối; `apply_patch` lên file đã bị sửa tay ⇒ từ chối kèm checksum lệch.

**F-019 · Cầu `@playwright/mcp` + Accessibility Tree rút gọn**
- Giữ `role/name/testId/trạng thái` + mã `[eN]`; loại `script/style/svg rỗng/aria-hidden/0×0`; giới hạn cứng `max_nodes ≤ 150` phần tử tương tác/snapshot; chỉ mở Iframe/Shadow DOM khi bước test nhắm đúng vùng đó (tránh tràn token ở trang phức tạp).
- **DoD:** snapshot một trang mẫu ≤ 150 phần tử, có phân trang khi vượt; không lọt HTML thô ra ngoài.

**F-020 · `BrowserCoderAgent` (bind + sinh POM)**
- Đối chiếu từng step với phần tử thật → `BOUND` + `bound_elements`; không thấy ⇒ giữ `UNBOUND` + lý do `missing_screen_or_element`.
- MVP chỉ sinh POM `playwright-python`; giữ điểm mở rộng cho `playwright-ts`/`dotnet` sau MVP (**D-06**). Locator ưu tiên `get_by_role`/`get_by_test_id`/`get_by_label`/`get_by_placeholder`.
- **DoD:** một màn hình mẫu bind đúng ≥ 90% step; script sinh ra chạy được cho cả 3 framework hoặc báo lý do rõ.

---

### M-007 — Self-healing & Evidence store

**Mục tiêu:** tự phục hồi có ngưỡng, không ghi đè mù, và mọi kết luận đều có bằng chứng (KB-011).

**F-021 · Dual-Loop Self-Healing**
- `confidence < 0.65` → giữ `FAILED`, xuất bằng chứng. `0.65 ≤ c < 0.85` → Loop 1 chạy lại trong phiên, PASS ⇒ `HEALED`, **không ghi file**. `c ≥ 0.85` → Loop 2 sinh Unified Diff ⇒ `healing_patches` (`PENDING_APPROVAL`).
- Chốt công thức `heal_confidence` (Gaps §4.1 #2) và ghi thành ADR — đây là quyết định thiết kế, không được để ngầm.
- **DoD:** ba kịch bản locator hỏng tương ứng ba nhánh đều cho kết quả đúng; Loop 1 không thay đổi byte nào của file test (so checksum).

**F-022 · Evidence store**
- Gói 4 file theo `run_id`/`case_id`: `screenshot.png`, `a11y_snapshot.json`, `runner_log.txt` (đã lọc + che), `patch.diff` (nếu có). Đường dẫn: **thư mục dữ liệu ứng dụng** `~/.ai-qa-test-studio/evidence/<project_id>/<run_id>/<case_id>/` — không ghi vào cây mã của dự án đích; - Chỉ xuất/link bản tóm tắt khi người dùng yêu cầu (**D-07**); `evidence_root_dir` của project ghi đè mặc định — nhận đường dẫn tương đối theo `workspace_path` hoặc tuyệt đối (**D-12**). Nếu thư mục evidence nằm trong repo Git của dự án đích ⇒ tự sinh `.gitignore` để không làm bẩn `git status`.
- **DoD:** mỗi lần chạy tạo đúng thư mục bằng chứng; log trong gói đã qua `SecretMasker`.

**F-023 · Luồng duyệt bản vá**
- `approval_status`: `PENDING_APPROVAL → APPLIED | REJECTED`; `test_type` nhạy cảm (security/regression) **bắt buộc** duyệt tay.
- **DoD:** approve ⇒ file thay đổi + ghi audit; reject ⇒ không đổi byte nào; case nhạy cảm bỏ qua duyệt ⇒ bị chặn.

---

### M-008 — Desktop app (Tauri v2 + React/TS)

**Mục tiêu:** UI 3 cột mượt với 500+ case, supervisor giữ tiến trình con sống/chết sạch (KB-002, KB-013).

**F-024 · Supervisor tiến trình (`supervisor.rs`)**
- Khởi động sidecar, heartbeat, restart có backoff, tắt sạch cả nhóm tiến trình khi app đóng/cancel.
- **DoD:** kill app đột ngột ⇒ không còn tiến trình con; sidecar chết ⇒ tự restart và UI báo trạng thái.

**F-025 · Cột trái — Test Explorer**
- Cây `Project → Story → Scenario → TestCase` có virtualization; badge `binding_status`, `last_run_status`, `ASSUMPTION_NEEDS_REVIEW`; lọc theo trạng thái/priority + ô tìm kiếm; toolbar 4 lệnh.
- **DoD:** 500+ case cuộn mượt (không giật, không nested scroll); lọc/tìm trả kết quả < 100 ms.

**F-026 · Cột giữa — ISO 29119 / Automation & Diff / Evidence**
- Form sửa case theo đúng trường ISO; Monaco + Side-by-Side Diff cho patch ≥ 0.85 với `Approve & Apply` / `Reject`; tab Evidence xem 4 file.
- **DoD:** sửa và lưu case phản ánh ngay vào DB; approve diff ⇒ file đổi và tab Evidence cập nhật.

**F-027 · Cột phải — Agent stream & Quick Chat**
- Chat + đính kèm file; bảng tiến độ 4 agent; số batch đã lưu; nhận đủ event KB-015 qua WebSocket.
- **DoD:** một lượt chạy hiển thị trạng thái từng agent theo thời gian thực, sai lệch trạng thái cuối = 0.

---

## 5. LỘ TRÌNH & TIÊU CHÍ NGHIỆM THU THEO GIAI ĐOẠN

| GĐ | Module | Tiêu chí hoàn tất (từ MS v2.0 §11, KB-016) |
|---|---|---|
| **GĐ1** | M-001, M-002, M-003, M-004, M-005 | Chat hoặc file spec đều sinh được cây Story→Scenario→Case **hợp lệ** ở trạng thái `UNBOUND`, không đứt batch, log không rò bí mật. |
| **GĐ2** | M-006 | Ánh xạ case lên màn hình thật (`BOUND`) và chạy được ≥ 1 case qua `qa-runner-mcp`, có bằng chứng. |
| **GĐ3** | M-007 | Đổi locator ⇒ tự phục hồi (≥ 0.65) và sinh diff để duyệt (≥ 0.85); ba nhánh ngưỡng đúng. |
| **GĐ4** | M-008 | Thao tác xuyên suốt chat → sinh → bind → script → run → diff không treo UI; Stop/đóng app không sót tiến trình con. |

**Checklist vận hành (MS v2.0 §12):** 500+ case không lag · Stop/đóng app không sót tiến trình con · chat mơ hồ có cờ + tài liệu dài > 40 case lưu đủ · `SecretMasker` che đúng · self-healing đúng 0.65/0.85 với diff rõ.

---

## 6. RỦI RO CHÍNH

| Rủi ro | Nơi chạm | Biện pháp đã đưa vào task |
|---|---|---|
| Treo/mồ côi tiến trình con | M-006 F-017, M-008 F-024 | Process group + timeout bắt buộc + test kill chủ động |
| Vỡ JSON khi sinh hàng loạt | M-004 F-013, M-005 F-015 | Batch 15–25, Pydantic validate, retry parse ≤ 2 |
| Khoá DB khi chạy song song | M-002 F-005 | WAL + `busy_timeout=5000` + test 8 writer |
| Self-healing sửa sai selector | M-007 F-021 | Hai ngưỡng tách biệt; Loop 1 không ghi file; duyệt tay cho case nhạy cảm |
| AutoGen đã archived — **đã chốt bỏ (D-02)** | M-005 | Rủi ro chuyển thành rủi ro thi công: `AgentRuntime` tự viết phải có test replay từng step |
| Rò bí mật ra log/model | M-003 F-009 | Một cổng outbound duy nhất + AST/lint chặn bypass |
| Tràn token / nhiễu ngữ cảnh DOM ở trang phức tạp (Iframe, Shadow DOM, bảng lớn) | M-006 F-019 | `max_nodes ≤ 150` cứng mỗi snapshot, lọc node ẩn/vô nghĩa, chỉ mở Iframe/Shadow DOM khi bước test nhắm đúng vùng đó |
| Lệch phiên bản hợp đồng IPC giữa Rust (Tauri/MCP) và Python (`AgentRuntime`) | M-005 F-016, M-006, M-008 | Một nguồn JSON Schema/OpenAPI dùng chung + test tích hợp contract trong CI trước khi đóng gói |

---

## 7. CÂU HỎI MỞ — cần người dùng xác nhận trước khi code

Mỗi câu có **giả định đang dùng** để kế hoạch không bị treo; trả lời sẽ sửa đúng mục tương ứng.

> **Cập nhật 2026-11-28 (chốt lần cuối)** — **toàn bộ Q-01..Q-10 đã đóng**: Q-01 → D-03 · Q-02 → D-02 · Q-03 → D-09 · Q-04 → A-04 · Q-05 → A-07 · Q-06 → D-06 · Q-07 → D-07 + D-12 · Q-08 → D-08 · Q-09 → D-10 · Q-10 → D-11. Danh sách dưới đây giữ nguyên để tra cứu lịch sử; không còn câu nào phải trả lời trước khi code.

1. **Q-01 (phạm vi):** MVP có đúng 4 intent mode như MS v2.0, hay giai đoạn đầu chỉ cần `CHAT_QUICK_CASE` + `DOC_INGEST_AND_GENERATE`? — *Giả định: làm đủ 4, thứ tự GĐ1→GĐ4.* → ảnh hưởng M-004, M-006.
2. **Q-02 (công nghệ):** giữ Rust + Tauri v2 + Python + AutoGen như A-01/A-02, hay thay AutoGen? — *Giả định: giữ.* → ảnh hưởng M-005, M-008.
3. **Q-03 (mô hình LLM):** dùng provider/model nào, ngân sách token bao nhiêu? — *Giả định: adapter OpenAI-compatible, model chốt sau (A-03).* → ảnh hưởng M-003, M-005.
4. **Q-04 (đa người dùng):** app có cần nhiều người dùng/phân quyền không? — *Giả định: một người, local (A-04).* → nếu cần, thêm module auth.
5. **Q-05 (nền tảng):** macOS + Windows là đủ cho MVP? — *Giả định: có (A-07).* → ảnh hưởng CI.
6. **Q-06 (framework test đích):** `playwright-python` là mặc định, có cần `playwright-ts`/`playwright-dotnet` ngay trong MVP? — *Giả định MS: mặc định python, sinh được cả 3.* → ảnh hưởng M-006 F-020.
7. **Q-07 (nơi lưu bằng chứng):** lưu trong workspace dự án đích (`qa-evidence/`) hay thư mục cấu hình riêng? — *Giả định A-05.* → ảnh hưởng M-007 F-022.
8. **Q-08 (định danh tài liệu):** đổi tên file master spec về `docs/MASTER_SPECIFICATION.md` như MS §9 hay giữ tên hiện tại? — *Giả định: đổi (F-001).*
9. **Q-09 (giấy phép):** `knowledges/` chỉ để tham khảo (A-08) — có dự định tái dùng mã nào không? → ảnh hưởng pháp lý, không ảnh hưởng phân rã.
10. **Q-10 (ưu tiên):** có mốc thời gian/giao hàng bắt buộc nào không (demo, khách hàng, ngân sách)? — *Giả định: chưa có; thứ tự GĐ1→GĐ4 là thứ tự ưu tiên.*

---

## 8. CÁCH KẾ HOẠCH NÀY ĐƯỢC CẬP NHẬT

- Cấu trúc module/feature nằm ở `docs/modules/M-00N-*/` — mỗi module một `_state.md` (xem `docs/SDLC_WORKSPACE.md`).
- Trả lời câu hỏi ở §7 ⇒ cập nhật §2 (giả định) và §7 (đánh dấu đã chốt), rồi sửa đúng module bị ảnh hưởng.
- Thay đổi phân rã (thêm/tách/gộp module) ⇒ cập nhật bảng §3, sơ đồ, và file `_state.md` tương ứng; ghi lý do ngay tại chỗ thay đổi.
