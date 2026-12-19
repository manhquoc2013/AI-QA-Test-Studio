# KNOWLEDGE_BASE — AI QA Test Studio

> Bộ tài liệu đọc hiểu chi tiết, phân rã theo module để băm nhỏ (chunking) nạp vào Vector DB / SQLite FTS5.
> Quy ước mã module: `KB-0xx` = dự án AI QA Test Studio (từ MASTER SPECIFICATION v2.0); `KB-1xx` = dự án tham khảo trong `knowledges/`.
> Mọi module chỉ tổng hợp từ nguồn đã đọc; phần chưa rõ nằm ở `Gaps / Cần làm rõ` (INDEX.md §4), không suy diễn bổ sung.

---

## PHẦN A — DỰ ÁN AI QA TEST STUDIO (từ MASTER SPECIFICATION v2.0.0-DETAILED)

Nguồn gốc cho toàn bộ Phần A: `docs/MASTER_SPECIFICATION.md`
(Phiên bản `2.0.0-DETAILED` — dưới đây viết tắt là **MS v2.0**).
Tài liệu v1.0 (`docs/…Tài Liệu Thiết Kế & Triển Khai Chi Tiết….markdown`) là bản sơ khai, đã bị v2.0 thay thế về nội dung.

---

### [KB-001] Tổng quan & 6 bất biến kiến trúc
- **Nguồn tham chiếu:** MS v2.0 §1, `:3-42`
- **Tags:** `#architecture #invariants #overview #qa-automation #iso29119`
- **Mục đích cốt lõi:** Hệ thống QA & Test Automation Studio khép kín: đầu vào (chat/tài liệu) → sinh **Test Story → Test Scenario → Test Case (ISO/IEEE 29119)** → đồng bộ UI (`UNBOUND → BOUND`) → sinh script → thực thi & **Dual-Loop Self-Healing** → xuất bằng chứng & báo cáo kiểm toán.
- **Luồng hoạt động:** xem KB-003 (TaskStep DAG).
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* chat tự do hoặc tài liệu/mã nguồn.
  - *Core Logic / Rules:* **6 bất biến kiến trúc** (`:29-42`):
    1. **Tách cứng UI / Orchestrator / Execution** — UI không chạy tác vụ blocking; mỗi browser/runner ở tiến trình riêng qua MCP, crash chỉ restart tiến trình con.
    2. **SOP-Driven, không chat tự do giữa Agent** — Agent trao đổi qua JSON/YAML Artifact có schema `Pydantic` (kế thừa MetaGPT + AutoGen).
    3. **Không đổ Raw HTML/JSON vào LLM hoặc UI** — chỉ Accessibility Tree rút gọn `[e1]`…; UI hiển thị form/bảng/diff.
    4. **Kiểm soát token + Auto-Continuation** — chia lô `15–25 cases/batch`, lưu DB sau mỗi batch.
    5. **Dual-Loop Self-Healing có ngưỡng** — `0.65` (chạy tiếp) / `0.85` (đề xuất vá mã).
    6. **Zero-Leak Outbound** — mọi chuỗi đi qua `SecretMasker` trước khi gửi LLM/log.
  - *Outputs / Side-effects:* cây SOP, script test, kết quả chạy, bằng chứng.
- **Điểm lưu ý & Rủi ro:** Đây là đặc tả thiết kế; workspace chưa có code triển khai (xem Gaps).

### [KB-002] Phân chia trách nhiệm Python/Rust & Ma trận rủi ro
- **Nguồn tham chiếu:** MS v2.0 §2, `:46-61`; §7.2 `:410-417`
- **Tags:** `#rust #python #tauri #autogen #sqlite #risk-matrix`
- **Mục đích cốt lõi:** Định ranh giới trách nhiệm hai ngôn ngữ + ghi nhận các rủi ro vận hành kèm biện pháp.
- **Thành phần kỹ thuật chính:**
  - *Core Logic / Rules:* Ma trận trách nhiệm (`:50-55`):
    | Tầng | Công nghệ | Trách nhiệm |
    |---|---|---|
    | Desktop Shell & Process Supervisor | Rust (`Tauri v2`, `tokio`, `serde`, `tokio-tungstenite`) | UI 3 cột; khởi động/giám sát heartbeat/restart/tắt sạch tiến trình con |
    | Native Performance / File / Log Engine | Rust (`qa-workspace-mcp`, `qa-runner-mcp`, tùy chọn `PyO3`) | Quét thư mục, đọc/ghi file, diff/checksum, chạy CLI test có timeout, thu bằng chứng |
    | Multi-Agent Orchestrator & QA Pipeline | Python (`autogen-agentchat`, `FastAPI`, `WebSocket`, `Pydantic`) | Điều phối 4 agent; phân loại intent; batch continuation; sinh ISO 29119 + POM |
    | Knowledge & SOP State Store | Python + SQLite (WAL+FTS5) | Lưu `Project`, `SourceDoc`, `Chunk(FTS5)`, `TestStory`, `TestScenario`, `TestCase`, `ExecutionRun`, `HealingPatch` |
    | Outbound Sanitizer | Python (`SecretMasker`) | Che bí mật trước khi gọi model |
  - *Hai mô hình kết nối:* **Sidecar + RPC/MCP** (mặc định) và **Hybrid PyO3** (`qa-core-py`).
  - *Ma trận rủi ro (4):*
    | Rủi ro | Biện pháp |
    |---|---|
    | Treo tiến trình con / mồ côi | Rust Supervisor quản lý `Child`/process group, timeout bắt buộc, kill clean-up khi thoát/cancel |
    | Vỡ JSON khi sinh hàng loạt | structured output + Pydantic, batch 15–25, retry parse tối đa 2 lần |
    | Khóa DB khi song song | `WAL` + `busy_timeout=5000` + lớp repository chuẩn hóa |
    | Self-healing sửa sai selector | đối chiếu `role`+`accessible name`+ngữ cảnh bước; tách ngưỡng 0.65/0.85; bắt buộc duyệt cho `test_type` nhạy cảm |
- **Điểm lưu ý & Rủi ro:** Ma trận rủi ro là ràng buộc thiết kế bắt buộc, không phải gợi ý.

### [KB-003] Kiến trúc tổng thể & Luồng TaskStep
- **Nguồn tham chiếu:** MS v2.0 §2.3, `:63-100`; §5 `:337`
- **Tags:** `#architecture #data-flow #taskstep #mcp #websocket`
- **Mục đích cốt lõi:** Sơ đồ 3 tầng (Rust Desktop Shell → Rust Supervisor & MCP Layer → Python Orchestrator) và DAG 6 bước.
- **Luồng hoạt động:** `OrchestratorAgent` chia mục tiêu thành `TaskStep` có thứ tự/phụ thuộc: `ingest → generate_cases → bind_ui → generate_script → run_test → heal` (`:337`).
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* yêu cầu qua WebSocket/REST.
  - *Core Logic / Rules:* pipeline nội bộ orchestrator: `[Intent Router] → [SecretMasker] → [Orchestrator Agent (Batch Loop)]`; các agent con `TestArchitect` (ISO 29119), `AutoCoder` (DOM→POM), `Runner & Healer` (0.65 run / 0.85 diff); SQLite WAL+FTS5 là state store.
  - *Outputs / Side-effects:* SOP tree, script, kết quả run.
- **Điểm lưu ý & Rủi ro:** Tauri Commands + WebSocket giữa UI↔supervisor; JSON-RPC/HTTP/WebSocket giữa supervisor↔orchestrator.

### [KB-004] Tiếp nhận đầu vào — 4 Intent Mode
- **Nguồn tham chiếu:** MS v2.0 §3 Bước 1, `:108-115`
- **Tags:** `#ingestion #intent-router #chat #spec #batch`
- **Mục đích cốt lõi:** `Intent & Scope Classifier` phân loại yêu cầu vào 4 luồng xử lý.
- **Luồng hoạt động (4 mode):**
  1. **`CHAT_QUICK_CASE`** — chat ngắn (vd "OTP sai 5 lần khóa 15 phút, gửi lại OTP sau 60s") → gọi thẳng `TestArchitect` sinh Happy/Negative/Boundary/Edge; phần tự suy diễn gắn `review_flag = "ASSUMPTION_NEEDS_REVIEW"`.
  2. **`DOC_INGEST_AND_GENERATE`** — import tài liệu (`.md/.docx/.pdf/.xlsx/.csv/OpenAPI/SQL schema/ảnh UI`) hoặc folder/code/URL → băm chunk → lưu SQLite + chỉ mục FTS5.
  3. **`SYNC_AND_AUTOMATE`** — ánh xạ case `UNBOUND` với UI thật qua `@playwright/mcp` → `BOUND` + sinh script.
  4. **`EXECUTE_AND_HEAL`** — chạy test qua `qa-runner-mcp` + Dual-Loop Self-Healing.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* chat hoặc tài liệu/code/URL.
  - *Core Logic / Rules:* —.
  - *Outputs / Side-effects:* case `UNBOUND`; cờ `ASSUMPTION_NEEDS_REVIEW`.
- **Điểm lưu ý & Rủi ro:** Cờ suy diễn là bắt buộc với mọi nhánh người dùng không nói rõ.

### [KB-005] Băm tài liệu & Chia lô tự động (Chunking + FTS5 + Auto-Continuation)
- **Nguồn tham chiếu:** MS v2.0 §3 Bước 2-3, `:117-128`
- **Tags:** `#chunking #fts5 #batch #auto-continuation #token-budget`
- **Mục đích cốt lõi:** Băm tài liệu dài thành đoạn có ngữ cảnh, chỉ mục FTS5, sinh test theo lô để không vỡ JSON/tràn token.
- **Luồng hoạt động:** chia theo heading (hoặc sliding window overlap nhỏ nếu không có heading) → lưu chunk → `TestArchitect` truy vấn FTS5 (`MATCH` + rank) kéo đúng đoạn → sinh batch → validate Pydantic → ghi DB → tiếp batch kế tiếp.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* tài liệu import.
  - *Core Logic / Rules:* chunk lưu `doc_id`, `section_path`, `content`, `token_estimate`, `fts5_rowid`; **ngưỡng batch 15–25 cases/lần** (hoặc theo `Scenario`); vòng lặp dừng khi hết `Scenario` hoặc đạt `max_batches`.
  - *Outputs / Side-effects:* chunk trong `document_chunks` + `document_chunks_fts`; case `UNBOUND`; event tiến độ WebSocket.
- **Điểm lưu ý & Rủi ro:** retry parse JSON tối đa 2 lần khi output bị cắt (KB-002).

### [KB-006] Đội ngũ Multi-Agent (4 vai)
- **Nguồn tham chiếu:** MS v2.0 §5, `:331-351`
- **Tags:** `#agents #autogen #orchestrator #roles`
- **Mục đích cốt lõi:** 4 agent chuyên biệt dưới sự điều phối của `OrchestratorAgent` (xây trên `autogen-agentchat`), tuân thủ SOP.
- **Luồng hoạt động:** OrchestratorAgent (Intent Router + SecretMasker + batch loop) → giao `TaskStep` cho 3 agent chuyên môn.
- **Thành phần kỹ thuật chính:**
  - *Core Logic / Rules:*
    - **`OrchestratorAgent`** — điều phối, chia `TaskStep`, điều khiển Auto-Continuation, phát event tiến độ.
    - **`TestArchitectAgent`** — nhận context (chat/FTS5) → SOP Artifact `Story→Scenario→TestCase`; đảm bảo phủ Happy/Negative/Boundary/ngoại lệ.
    - **`BrowserCoderAgent`** — gọi `@playwright/mcp` lấy A11y tree; đối chiếu từng step với phần tử thật: khớp → `BOUND` + `bound_elements` (role/label + locator ưu tiên `get_by_role`/`get_by_test_id`/`get_by_label`/`get_by_placeholder`); không thấy → giữ `UNBOUND` + lý do `missing_screen_or_element`; sinh POM (`playwright-python`/`playwright-ts`/`playwright-dotnet`).
    - **`RunnerHealerAgent`** — gọi `qa-runner-mcp` chạy test; đọc exit code/log/screenshot/trace; lỗi `ElementNotFound`/`TimeoutError`/`StrictModeViolation` → Dual-Loop Self-Healing.
  - *Outputs / Side-effects:* trạng thái agent realtime; case BOUND; kết quả run.
- **Điểm lưu ý & Rủi ro:** Tên agent chuẩn (không dấu cách) là định danh giao tiếp — dùng đúng `OrchestratorAgent`/`TestArchitectAgent`/`BrowserCoderAgent`/`RunnerHealerAgent`.

### [KB-007] SOP Artifact & Chuẩn ISO/IEEE 29119
- **Nguồn tham chiếu:** MS v2.0 §3 Bước 4 `:130-141`; §4.2 `:260-321`
- **Tags:** `#sop #schema #json #pydantic #iso29119`
- **Mục đích cốt lõi:** Chuẩn dữ liệu có cấu trúc để agent trao đổi (JSON) và lưu trữ, tuân thủ ISO/IEEE 29119.
- **Luồng hoạt động:** TestArchitect sinh JSON → validate Pydantic → ghi SQLite (`payload_json`) → BrowserCoder bổ sung `automation_ref`/`bound_elements` → RunnerHealer cập nhật `last_run_status`.
- **Thành phần kỹ thuật chính:**
  - *Core Logic / Rules:* Cấu trúc JSON (ví dụ `:262-320`): root `{sop_version:"1.0", project_id, stories[]}`; mỗi Story→Scenario→TestCase. Mỗi `TestCase` tối thiểu: `case_id`, `title`, `objective`, `test_type`, `priority`, `preconditions[]`, `test_data{}`, `steps[]` (`step_no`/`action`/`input_data`/`expected_result`), `postconditions[]`, `binding_status`, `review_flag`, `automation_ref{}` (`framework`, `page_object`, `test_file`, `bound_elements[]`).
  - *Enum:* `test_type` = `functional|negative|boundary|security|integration|regression`; `priority` = `Critical|High|Medium|Low`.
  - *Outputs / Side-effects:* bản ghi `test_cases` (payload_json giữ toàn bộ ISO JSON).
- **Điểm lưu ý & Rủi ro:** `heal_confidence` tồn tại (confidence ∈ [0,1]) nhưng công thức tính không mô tả — Gaps.

### [KB-008] Schema SQLite (WAL + FTS5)
- **Nguồn tham chiếu:** MS v2.0 §4.1, `:147-258`
- **Tags:** `#sqlite #schema #wal #fts5 #database`
- **Mục đích cốt lõi:** Mô hình lưu trữ duy nhất của hệ thống — 9 bảng + FTS5 + index.
- **Thành phần kỹ thuật chính:**
  - *Core Logic / Rules:* PRAGMA: `journal_mode=WAL`, `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=5000`. Bảng:
    - `projects(id, name, target_url, target_framework DEFAULT 'playwright-python', workspace_path, created_at, updated_at)`
    - `source_documents(id, project_id FK, title, source_type, file_path, checksum_sha256, created_at)` — `source_type` ∈ chat|markdown|docx|pdf|xlsx|openapi|code|image
    - `document_chunks(id, doc_id FK, project_id FK, section_path, content, token_estimate)`
    - `document_chunks_fts` (virtual FTS5, `tokenize='unicode61 remove_diacritics 2'`, cột `chunk_id UNINDEXED`, `project_id UNINDEXED`, `section_path`, `content`)
    - `test_stories(id, project_id FK, code, title, description, source_doc_id, created_at)`
    - `test_scenarios(id, story_id FK, code, title, description, created_at)`
    - `test_cases(id, scenario_id FK, code, title, objective, test_type, priority, binding_status DEFAULT 'UNBOUND', review_flag DEFAULT 'VERIFIED', payload_json, script_path, last_run_status DEFAULT 'PENDING', heal_confidence REAL, updated_at)`
    - `execution_runs(id, project_id FK, case_id FK SET NULL, runner_type, status, exit_code, duration_ms, summary_text, evidence_dir, created_at)`
    - `healing_patches(id, run_id FK, case_id FK, confidence, loop_tier, old_selector, new_selector, unified_diff, approval_status DEFAULT 'PENDING_APPROVAL', created_at)`
  - *Index:* `idx_cases_scenario`, `idx_cases_binding`, `idx_cases_run_status`, `idx_runs_project`.
  - *Outputs / Side-effects:* toàn bộ trạng thái dự án nằm trong DB này.
- **Điểm lưu ý & Rủi ro:** `payload_json` là trường TEXT chứa toàn bộ ISO 29119 JSON — cần quyết định có tách cột riêng cho `steps`/`test_data` để truy vấn hay không (Gaps). `document_chunks_fts` không có `fts5_rowid` tường minh trong DDL mẫu dù §3 nêu trường này — Gaps.

### [KB-009] Vòng đời trạng thái của Test Case
- **Nguồn tham chiếu:** MS v2.0 §4.3, `:323-327`
- **Tags:** `#state-machine #lifecycle #status #binding #execution`
- **Mục đích cốt lõi:** 3 trục trạng thái độc lập của một Test Case.
- **Luồng hoạt động:** `UNBOUND → BOUND`; review `VERIFIED | ASSUMPTION_NEEDS_REVIEW`; execution `PENDING → PASSED | FAILED | HEALED | SKIPPED`.
- **Thành phần kỹ thuật chính:**
  - *Core Logic / Rules:* `last_run_status` thêm `SKIPPED` so với v1.0; riêng bảng `execution_runs.status` có thêm `RUNNING/TIMEOUT/CANCELLED`.
  - *Outputs / Side-effects:* badge UI; cập nhật DB.
- **Điểm lưu ý & Rủi ro:** Phân biệt `test_cases.last_run_status` (kết quả case) và `execution_runs.status` (trạng thái một lần chạy) — hai enum khác nhau.

### [KB-010] Rút gọn DOM bằng Accessibility Tree
- **Nguồn tham chiếu:** MS v2.0 §6.1, `:357-360`
- **Tags:** `#accessibility-tree #dom #token-budget #a11y`
- **Mục đích cốt lõi:** Thay raw HTML bằng snapshot chỉ chứa node tương tác/ngữ nghĩa để khỏi phình token.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* khám phá UI / tự sửa locator qua `@playwright/mcp`.
  - *Core Logic / Rules:* Giữ `role` (button/textbox/link/combobox/checkbox/alert/dialog/tab/menuitem), `name`, `testId`, trạng thái (`disabled/checked/expanded/required`) + mã `[eN]`; loại `script`/`style`/`svg` rỗng/`aria-hidden`/kích thước 0×0; **giới hạn 120–150 interactive elements/snapshot**.
  - *Outputs / Side-effects:* `a11y_snapshot.json`.
- **Điểm lưu ý & Rủi ro:** Ngưỡng 120–150 là hằng số chống tràn token — vượt ngưỡng phải phân trang khám phá.

### [KB-011] Dual-Loop Self-Healing & Evidence Store
- **Nguồn tham chiếu:** MS v2.0 §6.2-6.3, `:362-396`
- **Tags:** `#self-healing #locator #confidence #threshold #evidence`
- **Mục đích cốt lõi:** Tự phục hồi locator theo 2 ngưỡng tin cậy + lưu gói bằng chứng theo `run_id`/`case_id`.
- **Luồng hoạt động (sơ đồ `:366-388`):**
  1. Step fail (locator/timeout) → thu thập `[Step Action + Expected] + [Old Locator] + [Compact A11y Tree] + [Screenshot]`.
  2. Đánh giá locator ứng viên + tính `confidence ∈ [0,1]`.
  3. `confidence < 0.65` → không tự sửa, giữ `FAILED`, xuất bằng chứng.
  4. `0.65 ≤ confidence < 0.85` (**LOOP 1: RUN RECOVERY**) → thử lại trong phiên, nếu PASS → `HEALED` + lưu bằng chứng, **không ghi đè file** vĩnh viễn.
  5. `confidence ≥ 0.85` (**LOOP 2: PERSIST DIFF PROPOSAL**) → chạy tiếp (như Loop 1) ĐỒNG THỜI sinh Unified Diff → lưu `healing_patches` (`PENDING_APPROVAL`) → người dùng duyệt Side-by-Side Diff (Approve/Reject, hoặc auto-apply nếu bật).
- **Thành phần kỹ thuật chính:**
  - *Core Logic / Rules:* `loop_tier` = `RUN_LOOP_065` | `PERSIST_DIFF_085`; `approval_status` = `PENDING_APPROVAL` | `APPLIED` | `REJECTED`.
  - *Outputs / Side-effects:* gói bằng chứng 4 file: `screenshot.png`, `a11y_snapshot.json`, `runner_log.txt`, `patch.diff`.
- **Điểm lưu ý & Rủi ro:** Loop 1 không ghi đè file là điểm khác biệt quan trọng với v1.0 (chống sửa sai selector vĩnh viễn). Bắt buộc duyệt cho `test_type` nhạy cảm.

### [KB-012] Bảo mật Outbound (`SecretMasker`)
- **Nguồn tham chiếu:** MS v2.0 §7.1, `:400-408`
- **Tags:** `#security #secret-masking #redact #llm`
- **Mục đích cốt lõi:** Che bí mật trước mọi lời gọi LLM (chat, chunk, a11y tree, log).
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* mọi chuỗi gửi tới LLM provider.
  - *Core Logic / Rules:* token thay thế có định danh: `[REDACTED_API_KEY]`, `[REDACTED_JWT]`, `[REDACTED_PASSWORD]`, `[REDACTED_CONN_STR]`, `[REDACTED_PRIVATE_KEY]`. Mẫu nhận diện: khóa `sk-...`/`ghp_...`/`AIza...`/`Bearer <token>`/JWT `eyJ...`; cặp `password=`/`pwd=`/`secret=`/`token=`/`api_key=`; connection string (`Server=...;Password=...;`, `postgres://`, `mongodb+srv://`); khối `-----BEGIN ... PRIVATE KEY-----`.
  - *Outputs / Side-effects:* chuỗi đã che.
- **Điểm lưu ý & Rủi ro:** Tên placeholder là `[REDACTED_*]` (không phải `[MASKED_*]` của v1.0) — dùng đúng để khớp kiểm thử checklist.

### [KB-013] Giao diện Desktop 3 Cột (Tauri v2 + React + TS)
- **Nguồn tham chiếu:** MS v2.0 §8, `:421-435`
- **Tags:** `#ui #desktop #tauri #react #virtual-list #monaco`
- **Mục đích cốt lõi:** UI mượt với hàng trăm test case; khóa `100vh`, không nested scroll; không raw JSON.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* WebSocket events; nút `Import Doc` / `Sync UI` / `Run Selected` / `Run Suite` / `Pause` / `Resume` / `Stop`.
  - *Core Logic / Rules:* 3 cột:
    - **Cột Trái — Test Explorer:** toolbar project + nút 4 lệnh; cây Virtualization `Project→Story→Scenario→TestCase`; badge `binding_status`/`last_run_status`/`ASSUMPTION_NEEDS_REVIEW`; lọc theo trạng thái/priority/ô tìm kiếm.
    - **Cột Giữa — Workspace/Diff/Evidence:** tab `Test Case (ISO 29119)` (form sửa objective/priority/preconditions/test_data/steps/postconditions); tab `Automation & Diff` (Monaco + Side-by-Side Diff cho `healing_patches ≥0.85`, nút `Approve & Apply`/`Reject`); tab `Evidence`.
    - **Cột Phải — Multi-Agent Stream & Quick Chat:** chat + đính kèm file; bảng tiến độ 4 agent + số batch đã lưu.
  - *Outputs / Side-effects:* lệnh → WebSocket → orchestrator.
- **Điểm lưu ý & Rủi ro:** "không nested scroll" là quy tắc hiệu năng bắt buộc.

### [KB-014] Cấu trúc Monorepo (đề xuất)
- **Nguồn tham chiếu:** MS v2.0 §9, `:441-494`
- **Tags:** `#monorepo #structure #crates #services #apps`
- **Mục đích cốt lõi:** Khung thư mục chuẩn (chưa tồn tại trên đĩa — chỉ là đề xuất).
- **Thành phần kỹ thuật chính:**
  - *Core Logic / Rules:* `apps/desktop-ui/` (Tauri v2: `components/{explorer,workspace,agents}`, `hooks/`, `types/`, `App.tsx`; `src-tauri/src/{main.rs, supervisor.rs, commands.rs}`); `crates/{qa-runner-mcp, qa-workspace-mcp, qa-core-py}`; `services/agent-orchestrator/app/` gồm `agents/{orchestrator,test_architect,browser_coder,runner_healer}.py`, `ingestion/{intent_router.py, chunker.py, parsers/}`, `schemas/sop_models.py`, `security/secret_masker.py`, `storage/{db.py, repository.py}`, `api/server.py`, `main.py`; `docs/MASTER_SPECIFICATION.md`.
  - *Outputs / Side-effects:* —.
- **Điểm lưu ý & Rủi ro:** Đã xử lý — đặc tả đã đổi tên thành `docs/MASTER_SPECIFICATION.md` (Q-08, M-001/F-001). `apps/desktop-ui` (v2.0) khác `apps/desktop-tauri` (v1.0).

### [KB-015] Đặc tả giao thức: WebSocket Events & MCP Tools
- **Nguồn tham chiếu:** MS v2.0 §10, `:498-518`
- **Tags:** `#protocol #websocket #mcp #events #tools`
- **Mục đích cốt lõi:** Hợp đồng giao tiếp giữa 3 tầng.
- **Thành phần kỹ thuật chính:**
  - *Core Logic / Rules:* **Sự kiện WebSocket:** `session.started` (`mode`: CHAT|SPEC|SYNC_BIND|RUN_SUITE); `agent.status` (IDLE/THINKING/CALLING_TOOL/HEALING/WAITING_APPROVAL); `sop.updated` (kèm `current_batch/total_batches`); `test.progress` (`case_id`,`status`,`duration_ms`); `healing.diff_ready` (≥0.85: `case_id`,`file_path`,`confidence`,`unified_diff`); `session.completed`/`session.error`. **MCP tools:** `@playwright/mcp` (điều hướng/thao tác/screenshot/A11y); `qa-runner-mcp` (`run_tests` có `timeout_sec`, trả `exit_code`+kết quả case+đường dẫn bằng chứng; `collect_evidence`); `qa-workspace-mcp` (`list_files`/`read_file` chặn path traversal; `preview_diff`/`apply_patch` kiểm checksum trước khi ghi).
  - *Outputs / Side-effects:* UI realtime; file test/POM đã vá.
- **Điểm lưu ý & Rủi ro:** Tên tool v2.0 (`run_tests`, `list_files`, `preview_diff`, `apply_patch`) khác v1.0 (`run_test_suite`, `scan_workspace`, `write_file`, `apply_unified_diff`) — dùng theo v2.0. `apply_patch` kiểm checksum chống ghi đè file đã sửa tay.

### [KB-016] Lộ trình triển khai & Checklist vận hành
- **Nguồn tham chiếu:** MS v2.0 §11-12, `:522-558`
- **Tags:** `#roadmap #phases #checklist #operations`
- **Mục đích cốt lõi:** 4 giai đoạn tuần tự, mỗi giai đoạn có tiêu chí hoàn tất + 5 mục checklist vận hành.
- **Thành phần kỹ thuật chính:**
  - *Core Logic / Rules:*
    - **GĐ1** Core Storage + `SecretMasker` + Ingestion + `TestArchitectAgent`; tiêu chí: chat/file spec đều sinh cây Story→Scenario→Case hợp lệ ở `UNBOUND`, không đứt batch.
    - **GĐ2** Rust MCP (`qa-runner-mcp`, `qa-workspace-mcp`) + `@playwright/mcp` + `BrowserCoderAgent`; tiêu chí: map case lên màn hình thật (`BOUND`), chạy được ≥1 case qua `qa-runner-mcp`.
    - **GĐ3** Dual-Loop Self-Healing (0.65/0.85) + bằng chứng (`execution_runs`); tiêu chí: đổi locator → tự phục hồi (≥0.65) + tạo diff (≥0.85) để duyệt.
    - **GĐ4** Tauri v2 3 cột + `supervisor.rs` (sidecar, healthcheck, tắt sạch tiến trình con); tiêu chí: thao tác xuyên suốt chat→sinh→bind→script→run→diff không treo UI.
    - **Checklist (5):** 500+ cases không lag; Stop/đóng app không sót tiến trình con; chat mơ hồ có cờ + tài liệu dài >40 cases lưu đủ; SecretMasker che đúng; Self-healing đúng 0.65/0.85 + diff rõ.
  - *Outputs / Side-effects:* —.
- **Điểm lưu ý & Rủi ro:** Tiêu chí hoàn tất mỗi giai đoạn là acceptance gate có thể kiểm chứng.

---

## Kho tham khảo `knowledges/` (chuyển tiếp)

Mỗi dự án tham khảo có một module riêng ở Phần B (KB-101..KB-136). Liên hệ với đặc tả chỉ là đề xuất đối chiếu — chưa có code nội bộ nào tham chiếu kho này.

---

## PHẦN B — KHO THAM KHẢO `knowledges/` (KB-101..KB-136)

> Mỗi module = một dự án mã nguồn mở vendored. Nguồn đọc: README gốc + (khi có) `AGENTS.md` của từng repo.
> Mục "Liên hệ với QA Studio" chỉ nêu mối liên hệ nhìn thấy được từ nguồn, kèm dẫn chứng; không suy diễn quyết định triển khai.

---

### [KB-101] Skyvern — Tự động hóa trình duyệt bằng LLM + Computer Vision
- **Nguồn tham chiếu:** `knowledges/skyvern/README.md:26`, `knowledges/skyvern/AGENTS.md`
- **Tags:** `#browser-automation #llm #computer-vision #playwright #agent-swarm`
- **Mục đích cốt lõi:** Tự động hóa workflow trên trình duyệt bằng LLM + thị giác máy tính; cung cấp SDK tương thích Playwright có thêm năng lực AI + trình dựng workflow no-code.
- **Luồng hoạt động:** nhận workflow → swarm các agent hiểu trang, lập kế hoạch và thực thi hành động → dùng Vision LLM định vị phần tử (thay vì XPath cố định).
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* workflow người dùng định nghĩa (no-code) hoặc qua SDK.
  - *Core Logic / Rules:* mô hình "Task-Driven autonomous agent" (lấy cảm hứng BabyAGI/AutoGPT); kháng thay đổi layout vì không dùng selector cố định; DB mặc định SQLite (`~/.skyvern/data.db`) hoặc Postgres.
  - *Outputs / Side-effects:* thao tác trình duyệt, kết quả workflow. Cấu trúc gói Python theo `AGENTS.md`: `skyvern/cli`, `client`, `forge` (core), `library`, `schemas`, `services`, `utils`, `webeye`; kèm `skyvern-frontend`, `integrations/`, `alembic/`.
- **Điểm lưu ý & Rủi ro:** Tư tưởng "không XPath, định vị bằng vision" đối lập với mô hình POM + selector của MS v2.0 — tham khảo để so sánh hai hướng. License riêng (xem `LICENSE`).

### [KB-102] Hermes Agent — Desktop AI agent tự cải thiện
- **Nguồn tham chiếu:** `knowledges/agent/hermes-agent-main/README.md:19`, `knowledges/agent/hermes-agent-main/AGENTS.md`
- **Tags:** `#desktop-agent #memory #skills #gateway #electron #fts5`
- **Mục đích cốt lõi:** AI agent cá nhân của Nous Research, chạy cùng lõi agent trên CLI, gateway nhắn tin (~20 nền tảng), TUI và desktop Electron; tự học qua memory + skills.
- **Luồng hoạt động:** vòng học khép kín — tạo skill từ trải nghiệm → cải thiện khi dùng → nhắc tự lưu kiến thức → tìm lại hội thoại cũ → dựng mô hình người dùng qua các phiên.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* CLI / Telegram / Discord / Slack / WhatsApp / Signal / cron.
  - *Core Logic / Rules:* tìm kiếm phiên bằng **FTS5** + tóm tắt LLM; mô hình người dùng kiểu **Honcho**; 6 terminal backend (local/Docker/SSH/Modal/Daytona/Vercel Sandbox). `AGENTS.md` nêu 2 bất biến: **prompt-caching per-conversation là thiêng liêng**; **core là narrow waist, năng lực ở rìa** (plugin + skill).
  - *Outputs / Side-effects:* subagent song song; skill tự sinh; giao diện desktop (`apps/desktop/`).
- **Điểm lưu ý & Rủi ro:** `AGENTS.md` là hướng dẫn phát triển chi tiết (routing table theo thư mục) — chỉ áp dụng bên trong repo Hermes, không phải cho dự án chủ. MIT.

### [KB-103] Agency Agents — Bộ sưu tập "nhân vật" agent AI
- **Nguồn tham chiếu:** `knowledges/agent/agency-agents-main/README.md:19`
- **Tags:** `#agent-roster #prompts #claude-code #integrations`
- **Mục đích cốt lõi:** Bộ sưu tập các định nghĩa agent AI chuyên biệt (dạng markdown) — mỗi agent có cá tính, quy trình và deliverable riêng.
- **Luồng hoạt động:** cài qua app desktop hoặc `scripts/install.sh` vào Claude Code / Cursor / Codex / Gemini CLI / Qwen…; hoặc dùng làm tài liệu tham khảo.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* —.
  - *Core Logic / Rules:* mỗi file agent gồm identity, personality, mission, workflow, deliverable, success metrics; `scripts/convert.sh` sinh file tích hợp cho nhiều tool; `integrations/` (~20 nền tảng).
  - *Outputs / Side-effects:* file agent cài vào `~/.claude/agents/` v.v.
- **Điểm lưu ý & Rủi ro:** Là kho prompt/định nghĩa, không phải runtime. Tham khảo cho việc "phân vai 4 agent" của MS v2.0 (§5). MIT.

### [KB-104] AutoGen — Khung multi-agent (đã lưu trữ)
- **Nguồn tham chiếu:** `knowledges/AutoGen/README.md:14`
- **Tags:** `#multi-agent #actor-model #agentchat #mcp #archived`
- **Mục đích cốt lõi:** Framework xây ứng dụng multi-agent, hoạt động tự chủ hoặc song hành cùng con người.
- **Luồng hoạt động:** actor event-driven; `autogen_agentchat` (AgentChat) + `autogen_ext` (OpenAI client, MCP adapter); `autogenstudio` cho GUI no-code.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* task do agent nhận.
  - *Core Logic / Rules:* hỗ trợ MCP server (ví dụ `@playwright/mcp` trong README `:71-80`); Python ≥3.10; cũng có bản .NET (`dotnet/`).
  - *Outputs / Side-effects:* —.
- **Điểm lưu ý & Rủi ro:** **Đã ARCHIVED — Microsoft ngừng bảo trì**, khuyến nghị dùng **Microsoft Agent Framework** (MAF). MS v2.0 §2 chọn `autogen-agentchat` làm khung điều phối — đây là rủi ro kỹ thuật cần cân nhắc (Gap). Gói con: `autogen-core`, `autogen-agentchat`, `autogen-ext`, `autogen-magentic-one`, `autogen-studio`, `agbench`.

### [KB-105] MetaGPT — Multi-agent theo SOP (Công ty phần mềm)
- **Nguồn tham chiếu:** `knowledges/Meta GPT/README.md:2`
- **Tags:** `#multi-agent #sop #role #software-company`
- **Mục đích cốt lõi:** Framework multi-agent gán vai (PM/kiến trúc sư/kỹ sư) để biến "một dòng yêu cầu" thành user story, requirement, data structure, API, tài liệu.
- **Luồng hoạt động:** một dòng requirement → team các Role theo SOP → artifacts đầy đủ.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* một dòng yêu cầu (one-line requirement).
  - *Core Logic / Rules:* triết lý **`Code = SOP(Team)`** — vật chất hóa SOP áp lên team LLM (`:44`).
  - *Outputs / Side-effects:* user stories / competitive analysis / requirements / data structures / APIs / docs. Gói chính `metagpt/` (roles, actions, provider, config).
- **Điểm lưu ý & Rủi ro:** MS v2.0 nêu rõ bất biến #2 "kế thừa MetaGPT + AutoGen" cho khái niệm SOP Artifacts. MIT.

### [KB-106] MarkItDown — Chuyển file → Markdown cho LLM
- **Nguồn tham chiếu:** `knowledges/markitdown/README.md:9`
- **Tags:** `#doc-conversion #markdown #mcp #ingestion`
- **Mục đích cốt lõi:** Tiện ích Python nhẹ chuyển nhiều định dạng file sang Markdown để nạp cho LLM và pipeline phân tích văn bản.
- **Luồng hoạt động:** `markitdown file.pdf > doc.md` hoặc gọi `convert_stream()/convert_local()` trong pipeline.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* PDF, PowerPoint, Word, Excel, ảnh (EXIF+OCR), audio (transcript), HTML, CSV/JSON/XML, ZIP, YouTube URL, EPub.
  - *Core Logic / Rules:* giữ cấu trúc tài liệu (heading/list/table/link); Python 3.10–3.14; bảo mật: chạy với quyền tiến trình hiện tại → sanitize input ở môi trường không tin cậy.
  - *Outputs / Side-effects:* Markdown; gói `markitdown-mcp` cung cấp MCP server.
- **Điểm lưu ý & Rủi ro:** Trùng khớp danh sách định dạng nhập của MS v2.0 §3 (`DOC_INGEST_AND_GENERATE`) — ứng viên cho tầng doc ingestion. MIT.

### [KB-107] RUFLO — Meta-harness cho Claude Code & Codex
- **Nguồn tham chiếu:** `knowledges/skills/ruflo/README.md:5`
- **Tags:** `#agent-harness #mcp #swarm #rust #plugins`
- **Mục đích cốt lõi:** "agent meta-harness" cho Claude Code và Codex — cài agents, hooks, memory và MCP server vào dự án bằng `npx ruflo@latest init`.
- **Luồng hoạt động:** `init` thêm ruflo vào dự án → Claude Code/Codex nhận agent/MCP → dùng swarm review repo, viết test, tóm tắt.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* lệnh npx; MCP client trỏ tới `npx -y ruflo@latest mcp start`.
  - *Core Logic / Rules:* swarm, missions, console/TUI; các plugin (`ruflo-agentdb`, `ruflo-ai-team`, `ruflo-rvf`, `ruflo-graph-intelligence`…); `v3/` kế thừa dòng **Claude Flow** (`@claude-flow/*`), kèm MCP tools, DDD coherence engine.
  - *Outputs / Side-effects:* agent/hooks/memory/MCP trong dự án; bảng điều khiển swarm.
- **Điểm lưu ý & Rủi ro:** `AGENTS.md` repo ruflo >24KB (chỉ đọc khi sửa trong thư mục đó). MIT.

### [KB-108] Orca — Điều phối nhiều coding agent song song
- **Nguồn tham chiếu:** `knowledges/skills/orca/README.md:19`
- **Tags:** `#orchestrator #parallel-agents #worktree #desktop #remote`
- **Mục đích cốt lõi:** "AI Orchestrator for 100x builders" — chạy Claude Code, Codex và các coding agent khác song song, mỗi agent một worktree riêng; chat hoặc terminal, local hoặc cloud.
- **Luồng hoạt động:** giao task lớn cho một agent điều phối → nó tách việc → worker agent chạy trong workspace riêng → gom kết quả về.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* task từ người dùng (chat UI hoặc CLI).
  - *Core Logic / Rules:* chạy mọi nơi (Remote Orca Server, SSH host, cloud VM mỗi worktree); di chuyển hội thoại giữa chat và terminal không mất ngữ cảnh; `src/main` (Rust), `cloud/`, `mobile/`, `native/`.
  - *Outputs / Side-effects:* kết quả worker gom về; diffs; browser; CLI trong một app.
- **Điểm lưu ý & Rủi ro:** Mẫu hình "orchestrator + worker trong worktree riêng" tương đồng kiến trúc orchestrator của MS v2.0. MIT.

### [KB-109] Dify — Nền tảng phát triển ứng dụng LLM
- **Nguồn tham chiếu:** `knowledges/skills/dify/README.md:64`
- **Tags:** `#llm-platform #rag #workflow #agent #observability`
- **Mục đích cốt lõi:** Nền tảng mã nguồn mở xây ứng dụng LLM: AI workflow, RAG pipeline, agent, quản lý model, observability (Opik/Langfuse/Arize Phoenix).
- **Luồng hoạt động:** triển khai qua Docker Compose → dựng workflow/RAG → publish API.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* —.
  - *Core Logic / Rules:* monorepo `api/` (backend), `web/` (frontend), `cli/`, `packages/`, `sdks/`, `docker/`; yêu cầu tối thiểu 2 CPU / 4 GiB RAM; backend qua `uv run --project api`.
  - *Outputs / Side-effects:* ứng dụng LLM publish được.
- **Điểm lưu ý & Rủi ro:** Tham khảo RAG + workflow cho phần "đánh chỉ mục FTS5 và truy xuất đúng đoạn" của MS v2.0 §3. Có bản dịch README tiếng Việt (`docs/vi-VN/README.md`).

### [KB-110] ECC — Plugin coding AI "harness OS"
- **Nguồn tham chiếu:** `knowledges/skills/ECC/README.md:2`, `knowledges/skills/ECC/AGENTS.md`
- **Tags:** `#coding-plugin #agents #skills #tdd #security`
- **Mục đích cốt lõi:** "The agent harness operating system" — plugin coding AI production-ready: **71 agents, 311 skills, 97 commands, hooks** (v2.2.3).
- **Luồng hoạt động:** agent-first — delegate task chuyên biệt (planner, architect, tdd-guide, code-reviewer, e2e-runner, security-reviewer, rag-pipeline-reviewer…) thay vì tự làm.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* lệnh `ecc:<agent>`.
  - *Core Logic / Rules:* bắt buộc **TDD, coverage ≥80%**; immutability; security-first; cấu trúc `agents/`, `skills/`, `commands/`, `hooks/`, `rules/`, `scripts/`, `mcp-configs/` (14 MCP config).
  - *Outputs / Side-effects:* plan, code, test, review, security scan.
- **Điểm lưu ý & Rủi ro:** Danh mục agent phủ cả `e2e-runner` (Playwright) và `rag-pipeline-reviewer` — liên hệ trực tiếp tới vai Runner/Healer và tầng RAG của QA Studio. MIT.

### [KB-111] Fabric — Framework "patterns" dùng AI cho con người
- **Nguồn tham chiếu:** `knowledges/skills/Fabric/README.md:29`
- **Tags:** `#patterns #prompts #cli #ai-augmentation`
- **Mục đích cốt lõi:** Framework mã nguồn mở tổ chức các prompt ("patterns") theo tác vụ thực tế để dùng trong công cụ yêu thích hoặc qua CLI.
- **Luồng hoạt động:** chọn/viết pattern → chạy qua CLI hoặc tích hợp → nhận đầu ra AI.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* input + pattern.
  - *Core Logic / Rules:* `data/patterns/` (hàng chục pattern như `create_git_diff_commit`, `extract_wisdom`, `write_hackerone_report`); có REST API server; CLI.
  - *Outputs / Side-effects:* đầu ra theo pattern.
- **Điểm lưu ý & Rủi ro:** Liên hệ gián tiếp: ý tưởng "SOP Artifacts có cấu trúc" (MS §5) tương đương "pattern hóa" prompt. MIT.

### [KB-112] Midscene.js — E2E testing bằng ngôn ngữ tự nhiên + AI vision
- **Nguồn tham chiếu:** `knowledges/skills/midscene/README.md:3`
- **Tags:** `#ai-testing #e2e #vision #yaml #playwright`
- **Mục đích cốt lõi:** "See interfaces like a human. E2E testing in natural language." — đưa AI vision vào kiểm thử E2E cho web/mobile/desktop.
- **Luồng hoạt động:** mô tả bước + kết quả mong đợi bằng ngôn ngữ tự nhiên → GUI Agent quan sát màn hình, hành động, xác minh.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* test YAML (Midscene Test) hoặc API `PlaywrightAgent` trong test hiện có.
  - *Core Logic / Rules:* `aiAct` / `aiWaitFor` / `aiAssert`; định vị phần tử theo vẻ ngoài và vị trí (không cần selector); hỗ trợ icon-only, `<canvas>`, cross-origin iframe; một API chạy đa nền tảng (Playwright/Puppeteer web, ADB Android, WebDriverAgent iOS).
  - *Outputs / Side-effects:* HTML report (screenshot, vị trí phần tử, quyết định AI, kết quả action/assertion).
- **Điểm lưu ý & Rủi ro:** Gần nhất với mục tiêu "tự sinh và tự sửa locator" của MS v2.0 — nhưng Midscene định vị bằng vision thay vì selector POM. MIT.

### [KB-113] Headroom — Lớp nén ngữ cảnh cho AI agent
- **Nguồn tham chiếu:** `knowledges/skills/headroom/README.md:36`
- **Tags:** `#context-compression #token-saving #llm #rust-pyo3`
- **Mục đích cốt lõi:** Nén mọi thứ agent đọc (tool output, log, RAG chunk, file, lịch sử hội thoại) trước khi tới LLM — cùng đáp án, ít token đầu vào hơn.
- **Luồng hoạt động:** `compress(messages, model=...)` (Python) hoặc proxy (`headroom proxy --port 8787`) cho TypeScript; `headroom wrap claude` cho coding agent.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* messages gửi tới LLM.
  - *Core Logic / Rules:* đo được **21–57% token đầu vào** trên 4 kịch bản agent, **90%+** trên JSON/log lặp; chạy in-process, không gửi nội dung đi đâu; `HEADROOM_OFFLINE=1` cho zero-network; Rust core + PyO3 (`crates/`), TS SDK (`sdk/typescript/`).
  - *Outputs / Side-effects:* messages đã nén + `tokens_before/after/saved`.
- **Điểm lưu ý & Rủi ro:** Liên hệ trực tiếp với bất biến #3/#4 (chống tràn token) của MS v2.0 — Headroom là một cơ chế cụ thể có thể đối chiếu/áp dụng. Apache 2.0.

### [KB-114] Loop Engineering — Pattern library vận hành agent quanh codebase
- **Nguồn tham chiếu:** `knowledges/skills/loop-engineering/README.md:17`
- **Tags:** `#agent-loops #gate #audit #worktree #triage`
- **Mục đích cốt lõi:** "Stop prompting. Design the loop. Get a score." — thư viện pattern để vận hành agent quanh codebase (triage, PR babysitter, refactor), không phải "nút viết lại module".
- **Luồng hoạt động:** `npx @cobusgreyling/loop init . --pattern daily-triage --tool claude` → `loop doctor` → agent chạy vòng lặp, ghi `STATE.md`.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* lệnh loop; pattern (`daily-triage`, `pr-babysitter`, `thin-loop`…).
  - *Core Logic / Rules:* bộ tool `tools/` (`loop`, `loop-audit`, `loop-gate`, `loop-swarm`, `loop-cost`, `loop-worktree`, `goal-audit`…); tuần đầu report-only (L1); cách ly bằng git worktree cho thay đổi không giám sát.
  - *Outputs / Side-effects:* `STATE.md`, audit score, PR.
- **Điểm lưu ý & Rủi ro:** Khái niệm "loop + gate + verifier" tương đồng vòng Dual-Loop Self-Healing (MS §6.2). MIT.

### [KB-115] LangGraph — Khung orchestration cấp thấp cho agent stateful
- **Nguồn tham chiếu:** `knowledges/skills/langgraph/README.md:24`
- **Tags:** `#graph #stateful-agent #checkpoint #durable-execution`
- **Mục đích cốt lõi:** Khung orchestration cấp thấp để xây, quản lý, triển khai agent stateful, long-running.
- **Luồng hoạt động:** graph execution + checkpointing + streaming + interrupt/resume.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* —.
  - *Core Logic / Rules:* durable execution (phục hồi sau lỗi), human-in-the-loop, memory ngắn/dài hạn; các lib `libs/`: `langgraph`, `checkpoint`, `checkpoint-sqlite`, `checkpoint-postgres`, `sdk-py`, `sdk-js`, `cli`, `prebuilt`. Định hướng: LangGraph là **runtime**, xây agent nên dùng **Deep Agents** (harness tầng trên).
  - *Outputs / Side-effects:* —.
- **Điểm lưu ý & Rủi ro:** Là phương án thay thế AutoGen cho tầng orchestrator (MS §2) — đáng cân nhắc vì AutoGen đã archived (KB-104). MIT.

### [KB-116] ai-memory — Bộ nhớ dài hạn xuyên agent
- **Nguồn tham chiếu:** `knowledges/skills/ai-memory/README.md:8`
- **Tags:** `#memory #handoff #cross-agent #markdown-wiki #mcp`
- **Mục đích cốt lõi:** Bộ nhớ dài hạn cho AI coding agent: chuyển tay giữa 20+ harness (Claude Code, Codex, Cursor, Gemini CLI…) mà không phải giải thích lại kiến trúc.
- **Luồng hoạt động:** lifecycle hook ghi lại prompt/tool call/session → sanitize tại biên privacy → server hợp nhất thành trang markdown → agent kế tiếp đọc handoff.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* hoạt động của agent; `ai-memory run codex`.
  - *Core Logic / Rules:* handoff là **giao thức typed, mỗi handoff có owner và được claim đúng một lần**; nguồn sự thật là **wiki markdown git-backed** (không vector store); Rust ≥1.95; đa máy, đa người dùng, audit log.
  - *Outputs / Side-effects:* handoff, cross-project profile, memory server.
- **Điểm lưu ý & Rủi ro:** Liên hệ với việc duy trì trạng thái dự án QA giữa các phiên. MIT. `AGENTS.md` repo >51KB (chỉ đọc khi sửa trong đó).

### [KB-117] Automa — Extension tự động hóa trình duyệt bằng block
- **Nguồn tham chiếu:** `knowledges/skills/automa/README.md:14`
- **Tags:** `#browser-extension #workflow #automation #no-code`
- **Mục đích cốt lõi:** Extension Chrome/Firefox tự động hóa trình duyệt bằng cách nối các "block" (auto-fill, lặp tác vụ, screenshot, scrape, lập lịch).
- **Luồng hoạt động:** kéo-thả block thành workflow → chạy/lập lịch.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* workflow người dùng dựng; trigger theo lịch.
  - *Core Logic / Rules:* workflow dạng block; marketplace chia sẻ; **Automa CEB** sinh extension độc lập từ workflow.
  - *Outputs / Side-effects:* thao tác trình duyệt, dữ liệu scrape.
- **Điểm lưu ý & Rủi ro:** Liên hệ gián tiếp — MS v2.0 dùng Playwright trực tiếp qua `@playwright/mcp` thay vì extension block. MIT.

### [KB-118] Open WebUI — Nền tảng AI self-hosted, offline
- **Nguồn tham chiếu:** `knowledges/skills/open-webui/README.md:3`
- **Tags:** `#self-hosted #chat-ui #ollama #offline`
- **Mục đích cốt lõi:** "A home for AI" — nền tảng mở rộng, dễ dùng, tự host, chạy hoàn toàn offline; nối model local qua Ollama hoặc API tương thích OpenAI.
- **Luồng hoạt động:** cài `uvx --python 3.12 open-webui@latest serve` → kết nối model → chat.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* —.
  - *Core Logic / Rules:* self-hosted offline; extensible; có bản README tiếng Việt (`README.vi.md`).
  - *Outputs / Side-effects:* —.
- **Điểm lưu ý & Rủi ro:** Tham khảo cho "Quick Chat" pane của MS v2.0 (§8, cột phải) — nhưng Open WebUI là sản phẩm chat độc lập, không phải component.

### [KB-119] Vibe Kanban — Kanban điều phối coding agent (đang sunset)
- **Nguồn tham chiếu:** `knowledges/vibe Kanban/README.md:27`, `knowledges/vibe Kanban/AGENTS.md`
- **Tags:** `#kanban #coding-agents #rust #react #workspace`
- **Mục đích cốt lõi:** Kanban để lập kế hoạch và review coding agent: issue → workspace (branch + terminal + dev server) → review diff → merge.
- **Luồng hoạt động:** tạo issue trên board → mở workspace cho agent chạy → duyệt diff + comment inline → preview app → mở PR → merge.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* `npx vibe-kanban`; 10+ coding agent (Claude Code, Codex, Gemini CLI, Copilot, Amp, Cursor…).
  - *Core Logic / Rules:* Rust workspace `crates/` (server, db SQLx, executors, git, review) + React/TS `packages/` (local-web, remote-web, web-core); remote dùng ElectricSQL/Postgres; `ts-rs` sinh type dùng chung từ Rust struct.
  - *Outputs / Side-effects:* issue, workspace, diff review, PR.
- **Điểm lưu ý & Rủi ro:** **Dự án đang SUNSET** (`README.md:18`). Mẫu hình "board + workspace + review agent" tương đồng Test Explorer (cột trái) của MS v2.0 §8.

### [KB-120] Testsigma — Nền tảng test automation codeless (GenAI)
- **Nguồn tham chiếu:** `knowledges/testsigma-dev/README.md:28`
- **Tags:** `#test-automation #codeless #self-healing #agent #genai`
- **Mục đích cốt lõi:** Nền tảng test automation GenAI, không cần code; sinh test case từ user story/design/user journey/ứng dụng đang chạy; chạy trên web/mobile/desktop/ERP.
- **Luồng hoạt động:** sinh test (Copilot/Atto) → chạy song song (Runner Agent) → chẩn đoán lỗi (Analyzer) → tự sửa UI (Healer) → tối ưu suite (Optimizer).
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* requirement, UI, API (qua prompt engineering).
  - *Core Logic / Rules:* 5 agent — **Generator / Runner / Analyzer / Healer-Maintenance / Optimizer**; AI self-healing giảm ~90% công bảo trì; tích hợp 30+ công cụ (CI/CD, device lab, bug report); thư mục `server/`, `agent/`, `agent-launcher/`, `automator/`, `ui/`, `deploy/`.
  - *Outputs / Side-effects:* test case, kết quả chạy, report, traceability.
- **Điểm lưu ý & Rủi ro:** Đối chiếu trực tiếp nhất với toàn bộ MS v2.0 — bộ 5 agent của Testsigma gần như ánh xạ 1-1 với 4 agent của QA Studio (Generator↔TestArchitect, Runner↔RunnerHealer, Healer↔RunnerHealer). Đây là tài liệu tham khảo giá trị nhất trong kho.

### [KB-121] OpenViking — Context Database (filesystem ảo) cho AI agent
- **Nguồn tham chiếu:** `knowledges/OpenViking/README.md:44`, `knowledges/OpenViking/README.md:89`, `knowledges/OpenViking/README.md:60`
- **Tags:** `#agent-memory #rag #context-database #filesystem #retrieval #session`
- **Mục đích cốt lõi:** CSDL ngữ cảnh mã nguồn mở: một filesystem duy nhất chứa mọi thứ agent "biết" — knowledge, memory và skills — truy cập qua URI `viking://` thay vì vector store hộp đen.
- **Luồng hoạt động:** nạp tài liệu/repo/trang web vào `resources/` → xử lý ngữ nghĩa sinh summary cho từng thư mục → agent duyệt bằng `ls`/`tree`/`read`/`write`/`grep` → `find` (truy vấn trực tiếp) hoặc `search` (lập kế hoạch truy hồi từ session context) → commit session để lưu hội thoại thành file Markdown + trích xuất memory.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* CLI `ov` / `openviking_cli`, gateway, SDK (`sdk/`), integrations cho coding agent; ingest tài liệu, repo, web page, phiên hội thoại.
  - *Core Logic / Rules:* **3 tầng ngữ cảnh** L0 `.abstract.md` (một câu), L1 `.overview.md` (cấu trúc + điểm chính), L2 nội dung đầy đủ; tìm kiếm theo **phạm vi thư mục** thay vì quét toàn index phẳng; cây `viking://` gồm `resources/` và `user/{id}/{memories,resources,skills,peers}`; Rust crates `ragfs`, `ragfs-python`, `ov_cli` + package Python `openviking/` (`core`, `retrieve`, `ingest`, `parse`, `privacy`, `scheduling`, `server`, `service`…); web studio ở `web-studio/` và `frontend/`.
  - *Outputs / Side-effects:* memory/preferences dạng file có thể đọc–sửa–merge; `ov compile` (VikingBot) biên dịch tài liệu nguồn thành wiki / knowledge graph / report; benchmark trong `benchmark/`.
- **Điểm lưu ý & Rủi ro:** **AGPLv3** — dùng làm tham khảo thiết kế, tuyệt đối không copy mã vào sản phẩm (D-10). Điểm đáng đối chiếu với QA Studio: mô hình **L0/L1/L2** rất gần hướng "DOM rút gọn bằng Accessibility Tree" (ADR-003) ở chỗ cho agent xem bản tóm tắt trước khi tải nội dung đầy đủ; cơ chế `privacy/` + `crypto/` cũng là gợi ý cho tầng `SecretMasker` (KB-006/ADR-006); commit session → file Markdown gợi ý cho evidence/audit trail (D-12).

### [KB-122] Awesome Harness Engineering — Danh mục mẫu hình "harness" cho AI agent
- **Nguồn tham chiếu:** `knowledges/awesome-harness-engineering/README.md:4`, `knowledges/awesome-harness-engineering/README.md:728`
- **Tags:** `#awesome-list #harness-engineering #agent #evals #memory #mcp #observability`
- **Mục đích cốt lõi:** Tuyển tập tài nguyên, mẫu hình (patterns) và template để dựng "harness" — lớp bao quanh LLM (quyền, công cụ, vòng lặp, eval) — đủ tin cậy cho agent AI.
- **Luồng hoạt động:** đọc danh mục theo chủ đề (planning & task decomposition, memory, MCP, permissions, observability, orchestration) → lấy template tương ứng trong `templates/` → áp vào dự án.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* tài liệu/bài viết được tuyển chọn (mỗi mục có dẫn chứng arXiv hoặc blog); `verify_urls.py` kiểm link.
  - *Core Logic / Rules:* bộ `templates/` gồm `AGENTS.md` (quy ước + quyền công cụ), `PLAN.md` (milestone + verification gate), `IMPLEMENT.md` (log quyết định/độ lệch), `HARNESS_CHECKLIST.md` (checklist trước khi ship), `VERIFICATION_GATES.md` (gate phải fail được — negative control).
  - *Outputs / Side-effects:* không có runtime; chỉ tài liệu Markdown + script kiểm link.
- **Điểm lưu ý & Rủi ro:** **CC0 1.0** (public domain) — dùng lại tự do, kể cả template. Giá trị trực tiếp: `VERIFICATION_GATES.md` và `HARNESS_CHECKLIST.md` là khuôn mẫu tốt cho gate "lint + test + invariant" mà QA Studio đang chạy thủ công; cũng là nguồn để soát lại `AGENTS.md` của chính repo này.

### [KB-123] Browser Use — Hạ tầng browser agent mã nguồn mở
- **Nguồn tham chiếu:** `knowledges/browser-use/README.md:121`, `knowledges/browser-use/README.md:116`
- **Tags:** `#browser-automation #agent #python #playwright #llm #benchmark`
- **Mục đích cốt lõi:** Thư viện/hạ tầng agent điều khiển trình duyệt: cho LLM tự quyết định bước tiếp theo thay vì chạy kịch bản selector cố định.
- **Luồng hoạt động:** cấu hình LLM → agent nhận snapshot trang → gọi action (click/type/navigate) → lặp tới khi xong task; có `browser-use login` để lưu API key, hỗ trợ chạy headless/CI/container.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* Python 3.11+, `pip install 'browser-use==1.0.11'`; prompt nhiệm vụ bằng ngôn ngữ tự nhiên; model qua Pydantic AI (`ChatAnthropic`, `ChatGoogle`, chuỗi `provider:model`).
  - *Core Logic / Rules:* package `browser_use/` (agent + tools), `skills/` (skill cho agent), `examples/`, `docker/`, `bin/`, `scripts/`, `tests/`; benchmark v2 chấm điểm theo rubric + chi phí.
  - *Outputs / Side-effects:* thao tác DOM thật trên trình duyệt; trace/kết quả task; cấu hình lưu cục bộ sau khi login.
- **Điểm lưu ý & Rủi ro:** MIT. Khác Skyvern (KB-101) ở chỗ Browser Use thiên về **thư viện nhúng cho lập trình viên** (Python API) hơn là nền tảng workflow no-code — gần với cách `qa-runner-mcp` sẽ gọi Playwright qua MCP. Có `skills/` riêng: đáng đối chiếu với quy ước skill của QA Studio.

### [KB-124] Anthropic Cybersecurity Skills — 818 skill an ninh mạng theo 6 framework
- **Nguồn tham chiếu:** `knowledges/skills/anthropic-cybersecurity-skills/README.md:27`, `knowledges/skills/anthropic-cybersecurity-skills/README.md:191`
- **Tags:** `#skills #security #mitre-attack #nist #agentskills #threat-modeling`
- **Mục đích cốt lõi:** Thư viện skill an ninh mạng lớn nhất cho agent AI: 818 skill có cấu trúc, trải trên 34 lĩnh vực, ánh xạ 6 framework (MITRE ATT&CK, NIST CSF 2.0, MITRE ATLAS, D3FEND, NIST AI RMF, MITRE F3).
- **Luồng hoạt động:** agent quét frontmatter của 818 skill (~30 token/skill) → chọn skill liên quan → nạp toàn bộ workflow (500–2.000 token) → thực thi.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* chuẩn `agentskills.io`; dùng được với Claude Code, Copilot, Codex CLI, Cursor, Gemini CLI và 26+ nền tảng; plugin ở `.claude-plugin/`.
  - *Core Logic / Rules:* `skills/` (SKILL.md từng lĩnh vực), `mappings/` (ánh xạ 6 framework), `docs/`, `tools/`, `assets/`; **progressive disclosure** — frontmatter rẻ, thân skill đắt.
  - *Outputs / Side-effects:* hướng dẫn/thủ tục bảo mật do agent thực thi; không có runtime server.
- **Điểm lưu ý & Rủi ro:** **Apache 2.0**. Đáng đối chiếu trực tiếp với M-003 (Security & Ingestion): cách `mappings/` tách "nội dung skill" khỏi "ánh xạ framework" là mẫu tốt để tách `SecretMasker`/policy khỏi logic pipeline; cách đếm token theo frontmatter cũng là kỹ thuật giảm context đáng học.

### [KB-125] Diagram Design — Skill vẽ diagram dạng HTML + SVG tự chứa
- **Nguồn tham chiếu:** `knowledges/skills/diagram-design/README.md:10`, `knowledges/skills/diagram-design/README.md:263`
- **Tags:** `#skills #diagram #svg #html #visualization #editorial-design`
- **Mục đích cốt lõi:** Skill cho agent vẽ diagram theo phong cách editorial: một file HTML + SVG tự chứa, đúng brand; 54 loại diagram; chủ ý **không** dùng Mermaid và không dùng shadow.
- **Luồng hoạt động:** agent đọc `skills/` để chọn loại diagram + biến thể (minimal light / minimal dark / full-editorial) → sinh HTML+SVG → xuất SVG cho Figma/slide/social card.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* plugin cho Claude Code/Codex/Copilot/Cursor/Factory Droid/Qoder/Pi (`.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin`…) hoặc `.agents/`; `commands/`, `prompts/`, `scripts/`.
  - *Core Logic / Rules:* 54 loại diagram × 3 biến thể tĩnh; mỗi biến thể mở trực tiếp bằng browser; SVG export giữ CDATA-wrapped style; palette/typography theo brand.
  - *Outputs / Side-effects:* file HTML+SVG; có thể kèm asset ảnh (`assets/`, `docs/hero/`).
- **Điểm lưu ý & Rủi ro:** MIT. Giá trị cho QA Studio: mẫu "artifact tự chứa, không phụ thuộc runtime render" — cùng triết lý với báo cáo HTML evidence (D-12); 3 biến thể light/dark/editorial là cách tổ chức token theme đáng tham khảo cho `apps/desktop-ui`.

### [KB-126] Scientific Agent Skills — 177 skill khoa học + 100+ CSDL
- **Nguồn tham chiếu:** `knowledges/skills/scientific-agent-skills/README.md:29`, `knowledges/skills/scientific-agent-skills/README.md:637`
- **Tags:** `#skills #science #bioinformatics #agentskills #databases #research`
- **Mục đích cốt lõi:** Thư viện skill biến agent thành "AI Scientist": 177 skill đã kiểm chứng + 100+ CSDL khoa học (sinh học, hoá học, y học, phát triển thuốc) theo chuẩn Agent Skills.
- **Luồng hoạt động:** agent nhận câu hỏi nghiên cứu → chọn skill theo lĩnh vực → gọi CSDL/công cụ tương ứng → tổng hợp kết quả; mỗi skill có `SKILL.md` mô tả cách dùng.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* chuẩn `agentskills.io` + `agent-plugins.org`; tương thích Cursor, Claude Code, Codex, Google Antigravity; cài theo release tag hoặc commit SHA để tái lập.
  - *Core Logic / Rules:* `skills/` (177 skill, gồm 9 skill tích hợp nền tảng như Benchling, DNAnexus, LatchBio, OMERO, Protocols.io), `tests/` (skill tests), `scripts/` (security scanner chạy trước khi submit), `docs/`.
  - *Outputs / Side-effects:* kết quả phân tích, script/ghi chú khoa học; có CI `security-scan` + `skill-tests`.
- **Điểm lưu ý & Rủi ro:** Repo **MIT**, nhưng **mỗi skill có license riêng** trong metadata `SKILL.md` (một số vendored từ `anthropics/skills`) — phải đọc license từng skill trước khi tái dùng, đúng tinh thần D-10. Mẫu đáng học: pipeline scan bảo mật + test cho từng skill.

### [KB-127] agentmemory — Bộ nhớ bền vững cho coding agent (MCP core)
- **Nguồn tham chiếu:** `knowledges/skills/agentmemory/README.md:7`, `knowledges/skills/agentmemory/README.md:69`
- **Tags:** `#memory #mcp #hooks #skills #coding-agents #sqlite`
- **Mục đích cốt lõi:** Bộ nhớ bền vững xuyên phiên và xuyên agent: một memory server dùng chung cho Claude Code, Copilot CLI, Cursor, Gemini CLI, Codex CLI, Hermes, OpenCode và mọi MCP client.
- **Luồng hoạt động:** hook tự động bắt sự kiện phiên → trích xuất/lưu memory → agent truy hồi qua MCP tool hoặc REST API → cùng một server phục vụ nhiều agent.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* `npx -y @agentmemory/agentmemory@latest`; 12 hook tự động (native plugin cho từng agent); `npx skills add rohitg00/agentmemory` để cài 17 skill hướng dẫn agent khi nào dùng memory.
  - *Core Logic / Rules:* **54 MCP tool**, **0 CSDL ngoài** (tự chứa), `packages/mcp`, `packages/` khác, `integrations/`, `eval/`, `benchmark/`; plugin cho `.cursor-plugin`, `.claude-plugin`, `.codex-plugin`.
  - *Outputs / Side-effects:* memory dùng chung giữa các agent; viewer để xem dữ liệu; API REST.
- **Điểm lưu ý & Rủi ro:** **Apache 2.0**. Đối chiếu: repo này và `skills/ai-memory` (KB-116) giải cùng bài toán bằng hai hướng khác nhau — agentmemory nặng về hook + MCP tool, ai-memory về file-based. Với QA Studio, mô hình "một memory server dùng chung + hook tự động" là gợi ý cho tầng cần lưu ngữ cảnh phiên giữa `AgentRuntime` và `qa-workspace-mcp`.

### [KB-128] mobile-agent-testers — 20 tester AI trên 20 điện thoại song song
- **Nguồn tham chiếu:** `knowledges/mobile-agent-testers/README.md:7`, `knowledges/mobile-agent-testers/README.md:32`, `knowledges/mobile-agent-testers/README.md:34`
- **Tags:** `#mobile-testing #claude-code #ios #android #persona #github-actions`
- **Mục đích cốt lõi:** Mỗi tester là một agent Claude Code với emulator Android hoặc Simulator iOS riêng trên GitHub Actions; đóng vai persona, dùng app như người mới, viết bug report kèm screenshot.
- **Luồng hoạt động:** tạo repo từ template → `setup.sh`/`setup.ps1` → `gh workflow run agent-testers.yml` → `scripts/collect.sh` giải mã report, ghi `runs/<id>/SUMMARY.md`.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* APK/IPA hoặc repo nguồn; brief + persona (`personas.json`); Claude token.
  - *Core Logic / Rules:* tối đa 400 lượt/agent, 120 phút/job; app bị coi là không tin cậy — agent chỉ dùng `adb` trên emulator dùng một lần; report/screenshot/trace mã hóa bằng public key của người chạy; hỗ trợ Flutter, React Native, Expo, Kotlin, Swift, KMP, Capacitor, .NET MAUI.
  - *Outputs / Side-effects:* bug report + screenshot; dashboard bản đồ màn hình; path replay (thử nghiệm).
- **Điểm lưu ý & Rủi ro:** **MIT**. README nói rõ agent run **không tất định** — giữ non-blocking, không thay E2E cho thanh toán/đăng nhập. Gần Midscene (KB-112) ở mobile testing nhưng chạy persona song song trên CI, không phải vision API nhúng trong test.

### [KB-129] agent-skills (Addy Osmani) — Skill kỹ thuật production cho coding agent
- **Nguồn tham chiếu:** `knowledges/skills/agent-skills/README.md:3`, `knowledges/skills/agent-skills/README.md:51`
- **Tags:** `#skills #sdlc #tdd #code-review #agentskills`
- **Mục đích cốt lõi:** Bộ skill mã hóa quy trình kỹ sư senior theo vòng đời DEFINE → PLAN → BUILD → VERIFY → REVIEW → SHIP, để agent làm đúng cùng một cách ở mọi giai đoạn.
- **Luồng hoạt động:** `npx skills add addyosmani/agent-skills` (26 skill) hoặc cài plugin Claude Code; 10 lệnh `/spec` `/plan` `/build` `/test` `/review` `/ship`… kích hoạt skill tương ứng.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* plugin marketplace hoặc thư mục `skills/`; Cursor: skill ở `.cursor/skills/`, chính sách ngắn ở `.cursor/rules/*.mdc`.
  - *Core Logic / Rules:* 26 thư mục skill (`using-agent-skills`, `spec-driven-development`, `test-driven-development`, `browser-testing-with-devtools`, `security-and-hardening`…); `/build auto` lập kế hoạch rồi implement từng task vẫn TDD.
  - *Outputs / Side-effects:* quy trình agent có gate; không có runtime server.
- **Điểm lưu ý & Rủi ro:** **MIT**. Đối chiếu với skill QA Studio: progressive disclosure + mô tả "khi nào dùng" trên frontmatter. Chỉ tham khảo, không copy (D-10).

### [KB-130] anthropics/skills — Skill mẫu chính thức của Anthropic
- **Nguồn tham chiếu:** `knowledges/skills/anthropics-skills/README.md:5`, `knowledges/skills/anthropics-skills/README.md:20`, `knowledges/skills/anthropics-skills/README.md:28`
- **Tags:** `#skills #anthropic #agentskills #docx #pdf #mcp-builder #webapp-testing`
- **Mục đích cốt lõi:** Repo công khai minh họa Agent Skills: thư mục + `SKILL.md` (YAML frontmatter + hướng dẫn) mà Claude nạp động cho tác vụ chuyên biệt.
- **Luồng hoạt động:** agent đọc `description` trên frontmatter → nạp thân skill khi khớp → thực thi hướng dẫn/script trong thư mục skill.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* Claude Code plugin marketplace, Claude.ai, Skills API; chuẩn tại `agentskills.io` và `./spec`.
  - *Core Logic / Rules:* `skills/` (docx, pdf, pptx, xlsx, mcp-builder, webapp-testing, skill-creator, frontend-design…), `template/` cho skill mới.
  - *Outputs / Side-effects:* tài liệu/artifact do skill tạo; không có server.
- **Điểm lưu ý & Rủi ro:** Repo **không có LICENSE ở gốc**; README ghi nhiều skill (kể cả docx/pdf/pptx/xlsx) là **Apache 2.0**, phần còn lại mang tính demo/giáo dục. Đọc license từng skill trước khi tái dùng (D-10). `webapp-testing` đáng đối chiếu với luồng Playwright của QA Studio.

### [KB-131] mattpocock/skills — Skill kỹ thuật nhỏ, ghép được
- **Nguồn tham chiếu:** `knowledges/skills/mattpocock-skills/README.md:14`, `knowledges/skills/mattpocock-skills/README.md:129`
- **Tags:** `#skills #grilling #tdd #domain-modeling #agents`
- **Mục đích cốt lõi:** Skill hàng ngày cho kỹ thuật thật: nhỏ, dễ sửa, ghép được, chạy với mọi model; chống misalignment bằng phiên "grilling" trước khi code.
- **Luồng hoạt động:** cài plugin hoặc `npx skills add mattpocock/skills` → một lần `/setup-matt-pocock-skills` (issue tracker, nhãn, chỗ lưu docs) → dùng skill theo việc.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* Claude Code, Codex, Copilot, Gemini CLI, Cursor (`npx skills … -a cursor`).
  - *Core Logic / Rules:* `skills/engineering` (tdd, diagnosing-bugs, domain-modeling, grill-with-docs, to-spec…), `skills/productivity` (grill-me, grilling, writing-for-agents…), `misc/`, `in-progress/`.
  - *Outputs / Side-effects:* spec, ticket, glossary, PR; có `AGENTS.md` trong repo.
- **Điểm lưu ý & Rủi ro:** **MIT**. `/grill-me` và glossary miền là mẫu cho Intent Router/spec ingestion của QA Studio. Chỉ tham khảo (D-10).

### [KB-132] FreeHand — Agent harness tối giản, để model tự quyết
- **Nguồn tham chiếu:** `knowledges/FreeHand/README.md:29`, `knowledges/FreeHand/README.md:41`, `knowledges/FreeHand/AGENTS.md:32`
- **Tags:** `#agent-harness #bash #context #benchmark #python`
- **Mục đích cốt lõi:** Harness chỉ còn prompt ~200 từ, một tool `bash`, ngữ cảnh do model tự quản, và đồng hồ context/cost/time — phần còn lại để model frontier tự quyết.
- **Luồng hoạt động:** `pip install freehand-ai` hoặc `install.sh` → `freehand` CLI / `freehand web` / desktop Electron; MCP server gọi từ bash, không biến thành tool của model.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* model frontier; lệnh bash trên máy người dùng.
  - *Core Logic / Rules:* `src/freehand/runtime/` stdlib-only, import được trên Python 3.9; prompt ở `src/freehand/prompt.md`; so sánh benchmark với Codex, Claude Code, Gemini CLI…
  - *Outputs / Side-effects:* lệnh chạy với quyền user; meter chi phí/thời gian.
- **Điểm lưu ý & Rủi ro:** **MIT**. **Alpha, không có sandbox** — lệnh model chạy với quyền người dùng. Native Windows "coming soon" (macOS/Linux/WSL2). Đối chiếu với harness nhiều tool/MCP của QA Studio; chỉ tham khảo (D-10).

### [KB-133] Open Suite — Bộ kiểm thử bảo mật web mã nguồn mở
- **Nguồn tham chiếu:** `knowledges/open-suite/README.md:32`, `knowledges/open-suite/README.md:63`
- **Tags:** `#security-testing #zap #proxy #mcp #agpl`
- **Mục đích cốt lõi:** Ứng dụng desktop kiểm thử bảo mật web: intercepting proxy (HTTP/1.1, HTTP/2, WebSocket), Repeater, Intruder, Collaborator, và scanner dựa trên engine ZAP.
- **Luồng hoạt động:** mở project → Proxy > Intercept > Open browser → crawl/audit (Lightweight/Fast/Balanced/Deep) → xem finding cạnh request/response.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* traffic trình duyệt; scope chung cho mọi tool; phiên đăng nhập của browser hoặc login riêng của scan.
  - *Core Logic / Rules:* Dashboard, Target, Proxy, Scanner, Intruder, Repeater, Collaborator, Sequencer, Decoder, Comparer, Logger, Organizer, Locator, Extensions; **Agents** cho AI trên cùng máy gọi Open Suite qua MCP (token riêng, pause, nhật ký lời gọi).
  - *Outputs / Side-effects:* finding theo mức độ; project lưu hàng chục nghìn request.
- **Điểm lưu ý & Rủi ro:** **AGPL-3.0** — chỉ tham khảo thiết kế, không copy mã (D-10). Điểm đối chiếu: MCP local có token + audit, gần tầng MCP policy của M-018.

### [KB-134] agent-desktop — Computer use qua Accessibility Tree, không screenshot
- **Nguồn tham chiếu:** `knowledges/agent/agent-desktop/README.md:3`, `knowledges/agent/agent-desktop/README.md:12`, `knowledges/agent/agent-desktop/README.md:64`
- **Tags:** `#computer-use #accessibility-tree #cli #desktop #json`
- **Mục đích cốt lõi:** CLI + thư viện C cho agent nhìn và điều khiển app desktop trên macOS, Windows, Linux qua cây accessibility của OS — không screenshot, không khớp pixel.
- **Luồng hoạt động:** `snapshot --app … -i` → nhận JSON + `ref` → `click`/`type` trên ref → snapshot lại để xác minh. Vòng lặp nằm ở agent; agent-desktop không chứa model.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* `npm install -g agent-desktop`; quyền Accessibility (macOS).
  - *Core Logic / Rules:* ref gắn với snapshot (`@s8f3k2p9:e8`); UI đổi thì `STALE_REF` / `AMBIGUOUS_TARGET`; mặc định headless (không chiếm chuột/focus); `--headed` mới gửi input vật lý.
  - *Outputs / Side-effects:* JSON envelope; snapshot/clipboard/screenshot có thể chứa nội dung riêng tư — không đưa vào log công khai.
- **Điểm lưu ý & Rủi ro:** **Apache 2.0**. Rất gần ADR-003 của QA Studio (DOM rút gọn bằng Accessibility Tree, mã `[eN]`). Chỉ tham khảo (D-10).

### [KB-135] playwright-cli — CLI Playwright + SKILLS cho coding agent
- **Nguồn tham chiếu:** `knowledges/playwright-cli/README.md:5`, `knowledges/playwright-cli/README.md:8`, `knowledges/playwright-cli/AGENTS.md:3`
- **Tags:** `#playwright #cli #skills #browser-automation #token-efficient`
- **Mục đích cốt lõi:** Giao diện CLI vào Playwright; README khuyến nghị CLI+SKILLS cho coding agent vì ít tốn token hơn MCP (không nạp schema tool lớn và accessibility tree đầy đủ vào context).
- **Luồng hoạt động:** `npm install -g @playwright/cli@latest` → `playwright-cli install --skills` → agent gọi `open` / `goto` / `snapshot` / `click eN` / `fill` / `screenshot`.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* Node.js 20+; skill cài vào `.claude/skills` hoặc `.agents/skills`.
  - *Core Logic / Rules:* MCP vẫn phù hợp vòng lặp cần state bền, khám phá, self-healing; CLI phù hợp agent phải cân bằng automation với codebase lớn. Repo này đóng gói `@playwright/cli`; lệnh thật nằm trong `microsoft/playwright` (`playwright-core`).
  - *Outputs / Side-effects:* thao tác trình duyệt; snapshot ref kiểu `e21`.
- **Điểm lưu ý & Rủi ro:** **Apache 2.0**. QA Studio đặc tả `@playwright/mcp` (INDEX §3.8) — tài liệu này là đối trọng CLI+skill, không thay quyết định MCP hiện tại. Chỉ tham khảo (D-10).

### [KB-136] Agent Reach — CLI cho agent đọc/tìm trên nền tảng agent thường không với tới
- **Nguồn tham chiếu:** `knowledges/agent-reach/docs/README_en.md:3`, `knowledges/agent-reach/README.md:80`, `knowledges/agent-reach/README.md:89`
- **Tags:** `#cli #web-search #youtube #github #read-only #python`
- **Mục đích cốt lõi:** Một CLI để agent tìm và đọc nội dung trên các kênh mà search/web-read mặc định thường không với tới (GitHub, YouTube, Bilibili, V2EX, và kênh tùy chọn cần đăng nhập).
- **Luồng hoạt động:** `agent-reach channels` → `agent-reach <channel> <action>` hoặc `agent-reach read <url>` (tự chọn kênh). Mỗi hành động có danh sách công cụ ưu tiên + dự phòng.
- **Thành phần kỹ thuật chính:**
  - *Inputs / Triggers:* Python 3.10+; cài theo `docs/install.md` trên GitHub (README cảnh báo gói PyPI trùng tên không phải dự án này).
  - *Core Logic / Rules:* kênh mặc định không cần login: bilibili, v2ex, github, youtube, web; kênh tùy chọn/thử nghiệm có thể cần phiên đăng nhập. README: chỉ đọc, không đăng bài; lần đầu một số site có thể sao chép phiên đăng nhập từ Chrome sang trình duyệt riêng.
  - *Outputs / Side-effects:* nội dung đã đọc/tìm; cấu hình nằm trong `~/.agent-reach/`.
- **Điểm lưu ý & Rủi ro:** **MIT**. Sao chép phiên đăng nhập và kênh mạng xã hội là rủi ro tài khoản — QA Studio chỉ giữ repo làm tham khảo CLI/fallback, không cài hay gọi từ sản phẩm (D-10). Ingestion web của QA Studio đi đường crawler/MCP riêng.

---

### 5. Gaps tổng kết Phần B
- Các mô tả ở Phần B dựa trên **README + AGENTS.md gốc** (phần mở đầu); chưa đọc sâu toàn bộ mã của từng dự án (khối lượng ~GB) — cấu trúc chi tiết lớp dưới (`forge/`, `metagpt/roles/`, …) chưa được lập chỉ mục.
- Chưa có bằng chứng mã nội bộ nào trong workspace tham chiếu kho `knowledges/` — mọi liên hệ là đề xuất đối chiếu, không phải phụ thuộc thực tế.
- Vài repo đang ở trạng thái đặc biệt cần lưu ý khi tái sử dụng: **AutoGen archived** (KB-104), **Vibe Kanban sunsetting** (KB-119), **Testsigma** là bản nguồn `-dev` (có thể chưa phải bản phát hành ổn định), **FreeHand alpha không sandbox** (KB-132).
- Giấy phép không đồng nhất: **OpenViking AGPLv3** (KB-121), **Open Suite AGPL-3.0** (KB-133), **Anthropic Cybersecurity Skills** Apache 2.0, **anthropics/skills** không có LICENSE ở gốc (KB-130), **Scientific Agent Skills** (KB-126) dùng MIT cho repo mà **mỗi skill có license riêng** trong `SKILL.md` (một phần vendored từ `anthropics/skills`) — phải đọc license từng skill trước khi tái dùng (D-10).
- `freellmapi` đã có trong `scripts/knowledges-sources.json` và trên đĩa (`knowledges/skills/freellmapi`) nhưng chưa có module KB riêng.
