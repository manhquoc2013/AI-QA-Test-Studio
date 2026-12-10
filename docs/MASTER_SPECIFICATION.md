# AI QA TEST STUDIO (PYTHON + RUST) — TÀI LIỆU KIẾN TRÚC & ĐẶC TẢ CHI TIẾT (MASTER SPECIFICATION)

- **Phiên bản tài liệu:** `2.0.0-DETAILED`
- **Kiến trúc tổng thể:** `Rust Desktop Shell & Process/MCP Supervisor (Tauri v2)` + `Python Multi-Agent Orchestrator (AutoGen + SOP Artifacts)` + `SQLite WAL/FTS5` + `MCP Execution Layer`
- **Mục tiêu cốt lõi:** Xây dựng hệ thống QA & Test Automation Studio khép kín từ tiếp nhận đầu vào (chat tự do hoặc tài liệu/mã nguồn lớn) → sinh **Test Story → Test Scenario → Test Case (ISO/IEEE 29119)** → đồng bộ thực thể UI (`UNBOUND → BOUND`) → sinh script tự động → thực thi test & **Dual-Loop Self-Healing** → xuất bằng chứng & báo cáo kiểm toán.

---

## MỤC LỤC
1. [Triết Lý Thiết Kế & Khắc Phục Điểm Nghẽn Kiến Trúc Cũ](#1-triết-lý-thiết-kế--khắc-phục-điểm-nghẽn-kiến-trúc-cũ)
2. [Kiến Trúc Tổng Thể & Phân Chia Trách Nhiệm Python – Rust](#2-kiến-trúc-tổng-thể--phân-chia-trách-nhiệm-python--rust)
3. [Luồng Tiếp Nhận Đầu Vào Đa Nguồn (Chat Tự Do & Tài Liệu Lớn)](#3-luồng-tiếp-nhận-đầu-vào-đa-nguồn-chat-tự-do--tài-liệu-lớn)
4. [Chuẩn Dữ Liệu SOP & Mô Hình Lưu Trữ (SQLite WAL + FTS5)](#4-chuẩn-dữ-liệu-sop--mô-hình-lưu-trữ-sqlite-wal--fts5)
5. [Đội Ngũ Multi-Agent & Quy Trình Điều Phối](#5-đội-ngũ-multi-agent--quy-trình-điều-phối)
6. [Tích Hợp MCP, Rút Gọn DOM & Dual-Loop Self-Healing](#6-tích-hợp-mcp-rút-gọn-dom--dual-loop-self-healing)
7. [Bảo Mật Outbound (`SecretMasker`) & Kiểm Soát Rủi Ro](#7-bảo-mật-outbound-secretmasker--kiểm-soát-rủi-ro)
8. [Đặc Tả Giao Diện Desktop 3 Cột (Tauri v2 + React + TypeScript)](#8-đặc-tả-giao-diện-desktop-3-cột-tauri-v2--react--typescript)
9. [Cấu Trúc Thư Mục Repo & Quy Tắc Kỹ Thuật](#9-cấu-trúc-thư-mục-repo--quy-tắc-kỹ-thuật)
10. [Đặc Tả Giao Thức Giao Tiếp (WebSocket Events & MCP Tools)](#10-đặc-tả-giao-thức-giao-tiếp-websocket-events--mcp-tools)
11. [Lộ Trình Triển Khai Chi Tiết Theo Từng Giai Đoạn](#11-lộ-trình-triển-khai-chi-tiết-theo-từng-giai-đoạn)
12. [Checklist Kiểm Thử & Vận Hành Thực Tế](#12-checklist-kiểm-thử--vận-hành-thực-tế)

---

## 1. Triết Lý Thiết Kế & Khắc Phục Điểm Nghẽn Kiến Trúc Cũ

Khi chuyển từ ứng dụng desktop cũ sang kiến trúc mới, toàn bộ thiết kế tuân thủ **6 bất biến kiến trúc (Architectural Invariants)**:

1. **Tách biệt cứng giữa UI, Orchestrator và Execution:**
   * Giao diện desktop tuyệt đối không chạy tác vụ blocking (chạy Playwright, chạy CLI test runner, băm file lớn).
   * Mỗi trình duyệt hoặc test runner chạy ở tiến trình riêng qua **MCP**; nếu bị treo hoặc crash, chỉ restart tiến trình con đó mà không làm sập ứng dụng.
2. **SOP-Driven thay vì Chat tự do giữa các Agent (Kế thừa MetaGPT + AutoGen):**
   * Các Agent giao tiếp qua **JSON/YAML Artifact** có schema kiểm chứng chặt chẽ (`Pydantic`), tránh hội thoại dài dòng làm loãng context hoặc sai lệch cấu trúc test case.
3. **Không bao giờ đổ Raw HTML / Raw JSON thô vào Context LLM hoặc UI:**
   * Trình duyệt chỉ trích xuất **Accessibility Tree rút gọn** kèm mã định danh ngắn (`[e1]`, `[e2]`, ...).
   * Giao diện hiển thị bảng/form/diff trực quan; JSON chỉ dùng làm payload giao tiếp nội bộ.
4. **Kiểm soát ngân sách Token & Chia lô tự động (Auto-Continuation):**
   * Khi sinh số lượng lớn test cases hoặc quét tài liệu dài, hệ thống chia theo từng lô nhỏ (`15–25 cases/batch`), lưu ngay vào DB sau mỗi batch và tự động chạy tiếp cho đến khi hoàn tất.
5. **Dual-Loop Self-Healing có ngưỡng tin cậy rõ ràng:**
   * Phân tách rõ **phục hồi tạm thời để chạy tiếp luồng test** (`confidence >= 0.65`) và **đề xuất cập nhật vĩnh viễn mã nguồn script** (`confidence >= 0.85`).
6. **Zero-Leak Outbound Security:**
   * Mọi chuỗi văn bản, file spec, DOM snapshot, log lỗi hoặc biến môi trường đều đi qua `SecretMasker` trước khi gửi tới LLM hoặc ghi ra log chia sẻ.

---

## 2. Kiến Trúc Tổng Thể & Phân Chia Trách Nhiệm Python – Rust

### 2.1. Ma trận trách nhiệm

| Tầng / Thành phần | Ngôn ngữ / Công nghệ | Trách nhiệm chi tiết |
| :--- | :--- | :--- |
| **Desktop Shell & Process Supervisor** | **Rust** (`Tauri v2`, `tokio`, `serde`, `tokio-tungstenite`) | Render giao diện 3 cột; khởi động, giám sát heartbeat, restart khi lỗi và tắt sạch toàn bộ tiến trình con (Python sidecar, MCP servers, browser/runner) khi thoát app. |
| **Native Performance / File / Log Engine** | **Rust** (`qa-workspace-mcp`, `qa-runner-mcp`, tùy chọn `PyO3`) | Quét cây thư mục lớn, đọc/ghi file nhanh, tính diff/checksum, chạy lệnh CLI test (`pytest`, `dotnet test`, `playwright test`) với timeout cứng, thu thập screenshot/log/trace. |
| **Multi-Agent Orchestrator & QA Pipeline** | **Python** (`autogen-agentchat`, `FastAPI`, `WebSocket`, `Pydantic`) | Điều phối `Orchestrator`, `TestArchitect`, `Coder`, `RunnerHealer`; phân loại intent (chat vs tài liệu); chạy batch continuation; sinh chuẩn ISO/IEEE 29119 và mã test POM. |
| **Knowledge & SOP State Store** | **Python + SQLite (WAL + FTS5)** | Lưu `Project`, `SourceDoc`, `Chunk (FTS5)`, `TestStory`, `TestScenario`, `TestCase`, `ExecutionRun`, `HealingPatch` và trạng thái `UNBOUND / BOUND`. |
| **Outbound Sanitizer** | **Python** (`SecretMasker`) | Phát hiện và che giấu thông tin nhạy cảm (`API key`, `Bearer token`, `JWT`, `password`, `connection string`, private key) trước khi gọi model. |

### 2.2. Hai mô hình kết nối Python & Rust

* **Mô hình Sidecar + RPC/MCP (Khuyến nghị mặc định):** Rust chạy Tauri shell và giám sát các tiến trình con (`agent-orchestrator` Python, `qa-runner-mcp`, `qa-workspace-mcp`, `@playwright/mcp`). Giao diện giao tiếp với Python qua WebSocket/HTTP; Python giao tiếp với công cụ qua MCP.
* **Mô hình Hybrid `PyO3`:** Khi cần xử lý tác vụ nặng cục bộ trên dữ liệu lớn mà không muốn tốn chi phí tuần tự hóa lớn qua IPC, đóng gói hàm Rust vào crate `qa-core-py` để Python import trực tiếp.

### 2.3. Sơ đồ kiến trúc chi tiết

```text
+-------------------------------------------------------------------------------+
|                     RUST DESKTOP SHELL (TAURI V2 + REACT/TS)                  |
|  +-------------------------+ +-------------------------+ +-----------------+ |
|  |  1. Test Explorer Tree  | |  2. Workspace & Diff    | |  3. Agent Flow  | |
|  |  (Story/Scenario/Case,  | |  - ISO 29119 Case Form  | |  - Quick Chat   | |
|  |   Status Badges)        | |  - Code & Healing Diff  | |  - Live Agents  | |
|  +-------------------------+ |  - Evidence & Trace     | |  - Stop/Approve | |
|                              +-------------------------+ +-----------------+ |
+---------------------------------------+---------------------------------------+
                                        | Tauri Commands + WebSocket Events
                                        v
+-------------------------------------------------------------------------------+
|                  RUST SUPERVISOR & MCP EXECUTION LAYER                        |
|  +------------------------+ +------------------------+ +-------------------+ |
|  |  Sidecar & Process Mgr | |  qa-runner-mcp (Rust)  | | @playwright/mcp   | |
|  |  - Start/Stop/Kill tree| |  - Run test CLI        | | - Accessibility   | |
|  |  - Healthcheck/Timeout | |  - Capture screenshot/ | |   Tree snapshot   | |
|  +------------------------+ |    trace/exit code     | | - Action & heal   | |
|                             +------------------------+ +-------------------+ |
+---------------------------------------+---------------------------------------+
                                        | JSON-RPC / HTTP / WebSocket
                                        v
+-------------------------------------------------------------------------------+
|               PYTHON MULTI-AGENT ORCHESTRATOR (AUTOGEN + FASTAPI)               |
|                                                                               |
|  [Intent Router] --> [SecretMasker] --> [Orchestrator Agent (Batch Loop)]     |
|         |                                        |                            |
|         v                                        v                            |
|  [SQLite WAL + FTS5]              +-------------+-------------+              |
|  - Docs & FTS5 chunks             |             |             |              |
|  - SOP Tree (UNBOUND/BOUND)       v             v             v              |
|                            [TestArchitect] [AutoCoder] [Runner & Healer]    |
|                            (ISO 29119)    (DOM->POM)  (0.65 Run / 0.85 Diff)|
+-------------------------------------------------------------------------------+
```

---

## 3. Luồng Tiếp Nhận Đầu Vào Đa Nguồn (Chat Tự Do & Tài Liệu Lớn)

Hệ thống hỗ trợ sinh **Test Story → Test Scenario → Test Case (ISO/IEEE 29119)** từ cả **chat tự do** lẫn **tài liệu/mã nguồn** qua 4 bước:

### Bước 1: Nhận diện ý định & phạm vi (Intent & Scope Classifier)
* **`CHAT_QUICK_CASE`:** Người dùng mô tả ngắn gọn luồng hoặc quy tắc nghiệp vụ trong khung chat (ví dụ: *"Đăng nhập OTP sai 5 lần thì khóa 15 phút, gửi lại OTP sau 60s"*).
  * **Hành động:** Bỏ qua bước quét toàn bộ kho tài liệu nặng; gọi thẳng `TestArchitect` sinh `Story → Scenario → Test Case` bao gồm Happy Path, Negative Path, Boundary & Edge Case.
  * **Gắn cờ:** Các nhánh nghiệp vụ người dùng không nói rõ nhưng Agent tự bổ sung sẽ gắn `review_flag = "ASSUMPTION_NEEDS_REVIEW"`.
* **`DOC_INGEST_AND_GENERATE`:** Người dùng import tài liệu (`.md`, `.docx`, `.pdf`, `.xlsx`, `.csv`, OpenAPI/Swagger, SQL schema, ảnh UI/flowchart) hoặc trỏ tới folder/code/URL.
  * **Hành động:** Băm tài liệu thành các đoạn có ngữ cảnh (`chunk` kèm heading/breadcrumb/mã nguồn), lưu vào SQLite và lập chỉ mục **FTS5**.
* **`SYNC_AND_AUTOMATE`:** Ánh xạ test case đang ở trạng thái `UNBOUND` với giao diện thực tế qua `@playwright/mcp` để chuyển sang `BOUND` và sinh script test.
* **`EXECUTE_AND_HEAL`:** Chạy test qua `qa-runner-mcp` và kích hoạt **Dual-Loop Self-Healing** khi gặp lỗi.

### Bước 2: Băm tài liệu & đánh chỉ mục FTS5
* Chia tài liệu theo cấu trúc mục/tiêu đề (hoặc sliding window có overlap nhỏ nếu văn bản dài không có heading).
* Mỗi chunk lưu kèm: `doc_id`, `section_path`, `content`, `token_estimate`, `fts5_rowid`.
* Khi sinh test case cho từng `Story` hoặc `Scenario`, `TestArchitect` truy vấn **FTS5** (`MATCH` + rank) để kéo đúng các đoạn liên quan thay vì nhồi toàn bộ file vào prompt.

### Bước 3: Chia lô tự động (Auto-Continuation Batch Loop)
* **Ngưỡng batch mặc định:** `15–25 test cases / lần gọi` (hoặc theo từng `Scenario` nhỏ) để đảm bảo output JSON không bị cắt cụt và giữ chất lượng bước kiểm thử cao.
* **Vòng lặp tiếp diễn:**
  1. `Orchestrator` xác định danh sách `Scenario` hoặc yêu cầu còn thiếu.
  2. Gọi `TestArchitect` sinh batch tiếp theo.
  3. Validate schema bằng `Pydantic` → ghi ngay vào SQLite với `binding_status = "UNBOUND"`.
  4. Kiểm tra còn `Scenario`/phần nào chưa sinh hay đạt `max_batches` chưa → nếu còn, tự động gọi batch kế tiếp và phát event tiến độ qua WebSocket.

### Bước 4: Chuẩn kiểm thử ISO/IEEE 29119 cho mỗi Test Case
Mỗi `TestCase` sinh ra phải có tối thiểu:
* `case_id` (định danh duy nhất, ví dụ `TC-AUTH-001`)
* `title` & `objective`
* `test_type` (`functional`, `negative`, `boundary`, `security`, `integration`, `regression`)
* `priority` (`Critical`, `High`, `Medium`, `Low`)
* `preconditions` (danh sách điều kiện tiên quyết)
* `test_data` (bộ dữ liệu đầu vào / tham số)
* `steps` (mảng bước tuần tự: `step_no`, `action`, `input_data`, `expected_result`)
* `postconditions` (trạng thái hệ thống sau khi kết thúc)
* `binding_status` (`UNBOUND` | `BOUND`)
* `review_flag` (`VERIFIED` | `ASSUMPTION_NEEDS_REVIEW`)

---

## 4. Chuẩn Dữ Liệu SOP & Mô Hình Lưu Trữ (SQLite WAL + FTS5)

### 4.1. Schema SQLite (WAL Mode + FTS5)

```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 5000;

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    target_url TEXT,
    target_framework TEXT DEFAULT 'playwright-python',
    workspace_path TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS source_documents (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    source_type TEXT NOT NULL, -- 'chat' | 'markdown' | 'docx' | 'pdf' | 'xlsx' | 'openapi' | 'code' | 'image'
    file_path TEXT,
    checksum_sha256 TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS document_chunks (
    id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL REFERENCES source_documents(id) ON DELETE CASCADE,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    section_path TEXT,
    content TEXT NOT NULL,
    token_estimate INTEGER DEFAULT 0
);

CREATE VIRTUAL TABLE IF NOT EXISTS document_chunks_fts USING fts5(
    chunk_id UNINDEXED,
    project_id UNINDEXED,
    section_path,
    content,
    tokenize = 'unicode61 remove_diacritics 2'
);

CREATE TABLE IF NOT EXISTS test_stories (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    source_doc_id TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS test_scenarios (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL REFERENCES test_stories(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS test_cases (
    id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL REFERENCES test_scenarios(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    objective TEXT,
    test_type TEXT NOT NULL,
    priority TEXT NOT NULL,
    binding_status TEXT NOT NULL DEFAULT 'UNBOUND', -- 'UNBOUND' | 'BOUND'
    review_flag TEXT NOT NULL DEFAULT 'VERIFIED',    -- 'VERIFIED' | 'ASSUMPTION_NEEDS_REVIEW'
    payload_json TEXT NOT NULL,                      -- Full ISO 29119 JSON (preconditions, steps, test_data, postconditions)
    script_path TEXT,
    last_run_status TEXT DEFAULT 'PENDING',          -- 'PENDING' | 'PASSED' | 'FAILED' | 'HEALED' | 'SKIPPED'
    heal_confidence REAL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS execution_runs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    case_id TEXT REFERENCES test_cases(id) ON DELETE SET NULL,
    runner_type TEXT NOT NULL,
    status TEXT NOT NULL,                            -- 'RUNNING' | 'PASSED' | 'FAILED' | 'HEALED' | 'TIMEOUT' | 'CANCELLED'
    exit_code INTEGER,
    duration_ms INTEGER,
    summary_text TEXT,
    evidence_dir TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS healing_patches (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES execution_runs(id) ON DELETE CASCADE,
    case_id TEXT NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,
    confidence REAL NOT NULL,
    loop_tier TEXT NOT NULL,                         -- 'RUN_LOOP_065' | 'PERSIST_DIFF_085'
    old_selector TEXT,
    new_selector TEXT,
    unified_diff TEXT NOT NULL,
    approval_status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL', -- 'PENDING_APPROVAL' | 'APPLIED' | 'REJECTED'
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_cases_scenario ON test_cases(scenario_id);
CREATE INDEX IF NOT EXISTS idx_cases_binding ON test_cases(binding_status);
CREATE INDEX IF NOT EXISTS idx_cases_run_status ON test_cases(last_run_status);
CREATE INDEX IF NOT EXISTS idx_runs_project ON execution_runs(project_id, created_at DESC);
```

### 4.2. Schema SOP Artifact chuẩn khi trao đổi giữa các Agent

```json
{
  "sop_version": "1.0",
  "project_id": "proj-web-portal",
  "stories": [
    {
      "story_id": "ST-AUTH-01",
      "title": "Đăng nhập hệ thống bằng tài khoản và xác thực OTP",
      "scenarios": [
        {
          "scenario_id": "SC-AUTH-01-02",
          "title": "Khóa đăng nhập tạm thời khi nhập sai OTP 5 lần liên tiếp",
          "test_cases": [
            {
              "case_id": "TC-AUTH-005",
              "title": "Xác minh khóa 15 phút sau lần nhập sai OTP thứ 5",
              "objective": "Đảm bảo hệ thống chặn brute-force OTP đúng giới hạn 5 lần và thời gian khóa 15 phút",
              "test_type": "negative",
              "priority": "High",
              "binding_status": "UNBOUND",
              "review_flag": "VERIFIED",
              "preconditions": [
                "Tài khoản hợp lệ đang ở bước nhập mã OTP 6 chữ số"
              ],
              "test_data": {
                "wrong_otp": "000000",
                "max_attempts": 5,
                "lock_minutes": 15
              },
              "steps": [
                {
                  "step_no": 1,
                  "action": "Nhập sai mã OTP lần thứ 1 đến lần thứ 4 và bấm Xác nhận",
                  "input_data": "000000",
                  "expected_result": "Hiển thị thông báo mã OTP không đúng và còn số lượt thử tương ứng"
                },
                {
                  "step_no": 2,
                  "action": "Nhập sai mã OTP lần thứ 5 và bấm Xác nhận",
                  "input_data": "000000",
                  "expected_result": "Hệ thống thông báo khóa tạm thời 15 phút và vô hiệu hóa thao tác xác nhận OTP"
                }
              ],
              "postconditions": [
                "Trạng thái phiên đăng nhập chuyển sang bị khóa tạm thời trong 15 phút"
              ],
              "automation_ref": {
                "framework": "playwright-python",
                "page_object": "pages/login_otp_page.py",
                "test_file": "tests/auth/test_otp_lockout.py",
                "bound_elements": []
              }
            }
          ]
        }
      ]
    }
  ]
}
```

### 4.3. Vòng đời trạng thái của Test Case

* **Trạng thái liên kết UI:** `UNBOUND` (mới sinh từ chat/tài liệu, chưa ánh xạ selector/script) → `BOUND` (đã ánh xạ thành phần UI và sinh/gắn script tự động).
* **Trạng thái kiểm duyệt:** `VERIFIED` (khớp rõ yêu cầu/tài liệu) hoặc `ASSUMPTION_NEEDS_REVIEW` (có phần suy diễn từ chat/spec mơ hồ, cần QA xác nhận).
* **Trạng thái thực thi:** `PENDING` → `PASSED` | `FAILED` | `HEALED` | `SKIPPED`.

---

## 5. Đội Ngũ Multi-Agent & Quy Trình Điều Phối

Hệ thống vận hành **4 Agent chuyên biệt** dưới sự điều phối của `OrchestratorAgent` (xây dựng trên `autogen-agentchat`), tuân thủ nghiêm ngặt quy trình **SOP**:

1. **`OrchestratorAgent` (Điều phối viên trung tâm):**
   * Tiếp nhận yêu cầu từ người dùng (qua WebSocket/REST), gọi `Intent Router` và áp dụng `SecretMasker`.
   * Chia nhỏ mục tiêu thành các `TaskStep` có thứ tự/phụ thuộc (`ingest` → `generate_cases` → `bind_ui` → `generate_script` → `run_test` → `heal`).
   * Điều khiển vòng lặp **Auto-Continuation** theo batch (`15–25 cases/batch`) và phát sự kiện tiến độ về UI.
2. **`TestArchitectAgent` (Chuyên gia thiết kế kiểm thử ISO 29119):**
   * Nhận ngữ cảnh từ chat hoặc kết quả truy vấn `SQLite FTS5`.
   * Xuất ra **SOP Artifact** đúng schema `Story → Scenario → TestCase`.
   * Đảm bảo phân phủ đủ các nhóm: luồng chính (Happy), dữ liệu/luồng sai (Negative), giá trị biên/giới hạn (Boundary), ngoại lệ/mạng/lỗi hệ thống.
3. **`BrowserCoderAgent` (Kỹ sư ánh xạ UI & sinh mã tự động):**
   * Gọi `@playwright/mcp` để mở màn hình/luồng liên quan và lấy **Accessibility Tree rút gọn** (`[e1]`, `[e2]`, ...).
   * Đối chiếu từng bước trong `steps` với các phần tử UI thực tế:
     * Nếu khớp đủ phần tử cốt lõi: cập nhật `binding_status = "BOUND"`, lưu danh sách `bound_elements` (role, label/accessible name, locator ưu tiên theo `get_by_role` / `get_by_test_id` / `get_by_label` / `get_by_placeholder`).
     * Nếu chưa thấy phần tử trên trang hiện tại: giữ `UNBOUND` và ghi rõ lý do (`missing_screen_or_element`) để xử lý ở bước khám phá tiếp theo.
   * Sinh mã kiểm thử theo kiến trúc **Page Object Model (POM)** đúng framework dự án (`playwright-python` / `playwright-ts` / `playwright-dotnet`).
4. **`RunnerHealerAgent` (Kỹ sư thực thi & tự phục hồi Dual-Loop):**
   * Gọi `qa-runner-mcp` để chạy test suite hoặc từng test case; đọc exit code, log lỗi đã lọc nhiễu, screenshot và trace/DOM snapshot.
   * Khi gặp lỗi liên quan đến định vị phần tử (`ElementNotFound`, `TimeoutError` khi wait/click/fill, `StrictModeViolation`), chạy **Dual-Loop Self-Healing**.

---

## 6. Tích Hợp MCP, Rút Gọn DOM & Dual-Loop Self-Healing

### 6.1. Rút gọn DOM bằng Accessibility Tree
Thay vì gửi toàn bộ `outerHTML` (dễ phình hàng chục nghìn token và chứa nhiều thẻ ẩn/layout noise), lớp browser chỉ trích xuất **các node tương tác hoặc có ngữ nghĩa**:
* Giữ lại: `role` (`button`, `textbox`, `link`, `combobox`, `checkbox`, `alert`, `dialog`, `tab`, `menuitem`), `name` (`accessible name`), `testId` (`data-testid` nếu có), trạng thái (`disabled`, `checked`, `expanded`, `required`), và gán mã tham chiếu ngắn `[e1]`, `[e2]`, ...
* Loại bỏ: `script`, `style`, `svg` path rỗng, node ẩn (`aria-hidden="true"`, kích thước $0 \times 0$), và giới hạn độ sâu/số node tối đa mỗi snapshot (ví dụ tối đa `120–150` interactive elements/snapshot).

### 6.2. Cơ chế Dual-Loop Self-Healing (2 Ngưỡng Tin Cậy)

Khi bước thực thi test thất bại vì thay đổi giao diện/locator:

```text
Test Step Failed (Locator / Timeout)
       |
       v
Thu thập ngữ cảnh lỗi: [Step Action + Expected] + [Old Locator] + [Compact A11y Tree] + [Screenshot]
       |
       v
Đánh giá ứng viên locator mới & tính điểm tin cậy (confidence in [0.0, 1.0])
       |
       +-- confidence < 0.65  --> Không tự sửa; giữ trạng thái FAILED & xuất bằng chứng cho QA.
       |
       +-- 0.65 <= confidence < 0.85 (LOOP 1: RUN RECOVERY)
       |        |
       |        +--> Thử lại ngay bước hiện tại với locator ứng viên trong phiên chạy hiện tại.
       |        +--> Nếu bước & phần còn lại PASS: ghi nhận case = HEALED, lưu bằng chứng,
       |        |    KHÔNG tự ghi đè file test vĩnh viễn; gắn cờ cảnh báo để QA kiểm tra.
       |
       +-- confidence >= 0.85 (LOOP 2: PERSIST DIFF PROPOSAL)
                |
                +--> Thực hiện bước chạy tiếp (giống Loop 1) ĐỒNG THỜI sinh Unified Diff
                |    cho file Page Object / Test Script.
                +--> Lưu bản ghi vào bảng `healing_patches` (`PENDING_APPROVAL`) để người dùng
                     xem Side-by-Side Diff trên UI và bấm Approve/Reject (hoặc auto-apply nếu cấu hình bật).
```

### 6.3. Lưu trữ bằng chứng (Evidence Store)
Mỗi lần chạy test hoặc tự phục hồi đều lưu gói bằng chứng theo `run_id` và `case_id`:
* `screenshot.png`: ảnh chụp tại thời điểm lỗi/tự sửa.
* `a11y_snapshot.json`: cây phần tử rút gọn tại thời điểm lỗi.
* `runner_log.txt`: log thực thi đã lọc sạch nhiễu và che thông tin nhạy cảm.
* `patch.diff`: bản vá code (nếu có).

---

## 7. Bảo Mật Outbound (`SecretMasker`) & Kiểm Soát Rủi Ro

### 7.1. Quy tắc `SecretMasker` trước mọi lời gọi LLM
Trước khi gửi bất kỳ chuỗi nào (nội dung chat, chunk tài liệu, accessibility tree, log lỗi) tới LLM provider:
* Che giấu tự động các mẫu dữ liệu nhạy cảm bằng token thay thế có định danh (ví dụ `[REDACTED_API_KEY]`, `[REDACTED_JWT]`, `[REDACTED_PASSWORD]`, `[REDACTED_CONN_STR]`, `[REDACTED_PRIVATE_KEY]`):
  * Khóa API / token dạng `sk-...`, `ghp_...`, `AIza...`, `Bearer <token>`, JWT 3 phần `eyJ...`.
  * Cặp `password=...`, `pwd=...`, `secret=...`, `token=...`, `api_key=...` trong config/URL/JSON/log.
  * Chuỗi kết nối database (`Server=...;Password=...;`, `postgres://user:pass@...`, `mongodb+srv://...`).
  * Khối `-----BEGIN ... PRIVATE KEY-----`.

### 7.2. Ma trận rủi ro & biện pháp xử lý

| Rủi ro | Biểu hiện | Biện pháp kỹ thuật |
| :--- | :--- | :--- |
| **Treo tiến trình con / Process mồ côi** | Trình duyệt Playwright hoặc runner bị kẹt khi đóng app | Rust Supervisor quản lý `Child` / process group, đặt timeout bắt buộc cho mọi lệnh chạy và kill clean-up khi app thoát hoặc cancel run. |
| **Vỡ JSON khi sinh hàng loạt test case** | Model trả về thiếu dấu ngoặc hoặc dừng giữa chừng | Ép structured output / schema validation bằng `Pydantic`, chia batch `15–25 cases/lần`, tự động retry parse tối đa 2 lần với thông báo lỗi schema cụ thể. |
| **Khóa database khi chạy song song** | `database is locked` khi nhiều tác vụ đọc/ghi SQLite | Bật `PRAGMA journal_mode = WAL; PRAGMA busy_timeout = 5000;` và gom thao tác ghi qua một lớp repository chuẩn hóa. |
| **Self-Healing sửa sai selector** | Locator mới khớp nhầm nút nguy hiểm (ví dụ nút Xóa/Hủy thay vì Lưu) | Yêu cầu đối chiếu `role` + `accessible name` + ngữ cảnh bước test; tách ngưỡng `0.65` (chạy thử) và `0.85` (đề xuất diff); luôn yêu cầu duyệt khi `test_type` là tác vụ nhạy cảm. |

---

## 8. Đặc Tả Giao Diện Desktop — Rail + Topbar + 3 Cột (Tauri v2 + React + TypeScript)

Cửa sổ ứng dụng khóa chiều cao `100vh`, không lồng nhiều vùng cuộn hỗn loạn. Shell gồm **rail điều hướng 56px**
(Dự án · Lượt chạy · Hiện vật · Tiện ích · Cấu hình), **topbar 48px** (tên app, project switcher, nút
**Cấu hình**, trạng thái kết nối) và **3 cột rõ ràng** bên dưới topbar (ADR-014):

1. **Cột Trái — Test Explorer (Kho Story / Scenario / Case):**
   * Thanh công cụ dự án: chọn Project, nút **`Import Doc`**, **`Sync UI`**, **`Run Selected`**, **`Run Suite`**.
   * Cây phân cấp có Virtualization (`Project → Story → Scenario → TestCase`), hiển thị badge trực quan cho `binding_status` (`UNBOUND` / `BOUND`), `last_run_status` (`PASSED` / `FAILED` / `HEALED` / `PENDING`) và cảnh báo `ASSUMPTION_NEEDS_REVIEW`.
   * Bộ lọc nhanh theo trạng thái, độ ưu tiên (`Critical`, `High`, `Medium`, `Low`) và ô tìm kiếm theo mã/tiêu đề.
2. **Cột Giữa — Workspace, Script Diff & Evidence:**
   * **Tab `Test Case (ISO 29119)`:** Form chỉnh sửa trực tiếp `objective`, `priority`, `preconditions`, `test_data`, bảng `steps` (thêm/sửa/xóa bước, kỳ vọng) và `postconditions` — **không hiển thị raw JSON thô**.
   * **Tab `Automation & Diff`:** Trình xem/soạn thảo code POM & test script; khi có `healing_patches` (`>= 0.85`), hiển thị **Side-by-Side Diff** kèm nút **`Approve & Apply`** hoặc **`Reject`**.
   * **Tab `Evidence`:** Hiển thị ảnh chụp màn hình lúc lỗi, DOM/A11y snapshot rút gọn, exit code, thời gian chạy và log đã lọc.
3. **Cột Phải — Multi-Agent Stream & Quick Chat:**
   * Ô nhập chat tự do (hỗ trợ gõ nhanh yêu cầu sinh test case, đính kèm file/tài liệu, ra lệnh đồng bộ UI hoặc chạy test).
   * Bảng theo dõi tiến độ từng Agent (`Orchestrator`, `TestArchitect`, `BrowserCoder`, `RunnerHealer`), số batch đã lưu và nút **`Pause`**, **`Resume`**, **`Stop`**.

* **Cấu hình là popup**, không phải cột thứ tư và không phải route chiếm workspace: overlay + dialog tối đa
  880×720 mở từ rail hoặc topbar, đóng bằng `Esc`/nút/backdrop, có focus trap. Nội dung: Chung · Nhà cung cấp
  model · MCP · Kỹ năng (M-020/F-072). Rail/topbar/popup dùng token trong
  `apps/desktop-ui/src/styles/tokens.css`; component không dùng mã màu trực tiếp.

---

## 9. Cấu Trúc Thư Mục Repo & Quy Tắc Kỹ Thuật

```text
ai-qa-test-studio/
├── apps/
│   └── desktop-ui/                        # Tauri v2 (Rust) + React + TypeScript
│       ├── src/
│       │   ├── components/
│       │   │   ├── explorer/              # TestTree, Filters, ProjectToolbar
│       │   │   ├── workspace/             # IsoCaseForm, ScriptDiffViewer, EvidenceTab
│       │   │   └── agents/                # AgentStreamPanel, QuickChatBox
│       │   ├── hooks/                     # WebSocket event stream & Tauri invoke hooks
│       │   ├── types/                     # TypeScript types khớp SOP & Run/Heal models
│       │   └── App.tsx                    # 3-Pane 100vh layout
│       └── src-tauri/
│           ├── src/
│           │   ├── main.rs
│           │   ├── supervisor.rs          # Quản lý vòng đời Python sidecar & MCP process
│           │   └── commands.rs            # Tauri IPC commands
│           └── Cargo.toml
├── crates/
│   ├── qa-runner-mcp/                     # Rust MCP Server thực thi test & thu thập evidence
│   │   ├── src/main.rs
│   │   └── Cargo.toml
│   ├── qa-workspace-mcp/                  # Rust MCP Server thao tác file/diff an toàn trong workspace
│   │   ├── src/main.rs
│   │   └── Cargo.toml
│   └── qa-core-py/                        # (Tùy chọn) PyO3 crate xử lý file/log nặng cho Python
│       ├── src/lib.rs
│       └── Cargo.toml
├── services/
│   └── agent-orchestrator/                # Python Service (FastAPI + AutoGen + SQLite)
│       ├── pyproject.toml
│       └── app/
│           ├── agents/
│           │   ├── orchestrator.py        # Điều phối task, intent & batch continuation
│           │   ├── test_architect.py      # Sinh Story/Scenario/Case chuẩn ISO 29119
│           │   ├── browser_coder.py       # Ánh xạ UNBOUND->BOUND & sinh code POM
│           │   └── runner_healer.py       # Chạy test & Dual-Loop Self-Healing (0.65 / 0.85)
│           ├── ingestion/
│           │   ├── intent_router.py       # Phân loại chat nhanh vs tài liệu/code
│           │   ├── chunker.py             # Băm tài liệu theo cấu trúc & ước lượng token
│           │   └── parsers/               # Đọc .md, .docx, .pdf, .xlsx/.csv, openapi, code
│           ├── schemas/
│           │   └── sop_models.py          # Pydantic v2 models cho SOP & HealingPatch
│           ├── security/
│           │   └── secret_masker.py       # Lọc & che dữ liệu nhạy cảm trước khi gọi LLM
│           ├── storage/
│           │   ├── db.py                  # Kết nối SQLite WAL + FTS5
│           │   └── repository.py          # CRUD & truy vấn FTS5
│           ├── api/
│           │   └── server.py              # REST + WebSocket bridge tới Tauri UI
│           └── main.py
└── docs/
    └── MASTER_SPECIFICATION.md            # Tài liệu đặc tả này
```

---

## 10. Đặc Tả Giao Thức Giao Tiếp (WebSocket Events & MCP Tools)

### 10.1. Sự Kiện WebSocket Từ Python Orchestrator Tới Rust Desktop UI

* `session.started`: Bắt đầu một phiên làm việc (`session_id`, `mode`: `CHAT` | `SPEC` | `SYNC_BIND` | `RUN_SUITE`).
* `agent.status`: Cập nhật trạng thái từng Agent (`IDLE`, `THINKING`, `CALLING_TOOL`, `HEALING`, `WAITING_APPROVAL`) kèm thông điệp ngắn gọn.
* `sop.updated`: Khi có `Story`, `Scenario` hoặc `Test Case` mới được tạo/cập nhật/chuyển `UNBOUND -> BOUND` (kèm thông tin batch hiện tại `current_batch / total_batches`).
* `test.progress`: Tiến độ chạy từng test case (`case_id`, `status`: `PASSED` | `FAILED` | `HEALED`, `duration_ms`).
* `healing.diff_ready`: Khi có bản vá locator đạt ngưỡng lưu (`>= 0.85`), gửi kèm `case_id`, `file_path`, `confidence` và `unified_diff` để người dùng duyệt.
* `session.completed` / `session.error`: Kết thúc phiên hoặc báo lỗi có cấu trúc.

### 10.2. Nhóm Công Cụ Chuẩn Trên Tầng MCP

1. **`@playwright/mcp` (Browser & A11y):**
   * Điều hướng trang, thao tác click/fill/select, chụp ảnh màn hình và lấy Accessibility Tree rút gọn để khám phá UI hoặc tự phục hồi locator.
2. **`qa-runner-mcp` (Rust):**
   * `run_tests`: Chạy lệnh kiểm thử (`pytest`, `playwright test`, `dotnet test`) với giới hạn thời gian (`timeout_sec`), trả về `exit_code`, danh sách kết quả từng case và đường dẫn file bằng chứng.
   * `collect_evidence`: Gom ảnh chụp màn hình, snapshot và log sạch theo `run_id`.
3. **`qa-workspace-mcp` (Rust):**
   * `list_files` / `read_file`: Đọc file mã nguồn POM/test hoặc tài liệu dự án theo đường dẫn tương đối an toàn (chặn path traversal ra ngoài workspace).
   * `preview_diff` / `apply_patch`: Tạo và áp dụng unified diff vào file test/POM có kiểm tra checksum file trước khi ghi để tránh ghi đè khi file đã bị sửa tay.

---

## 11. Lộ Trình Triển Khai Chi Tiết Theo Từng Giai Đoạn

### Giai đoạn 1: Core Storage, `SecretMasker`, Ingestion & `TestArchitectAgent`
* Khởi tạo SQLite (`WAL` + `FTS5`) và lớp `Repository`.
* Cài đặt `SecretMasker` áp dụng cho toàn bộ prompt, chunk và log gửi tới LLM.
* Xây dựng `IntentRouter` + `Chunker` + `TestArchitectAgent` hỗ trợ:
  * Sinh test case chuẩn ISO 29119 từ **chat ngắn** (kèm cờ `ASSUMPTION_NEEDS_REVIEW` cho phần suy diễn).
  * Import và truy vấn **tài liệu/file lớn** qua FTS5 với **Auto-Continuation batch (`15–25 cases/batch`)**.
* **Tiêu chí hoàn tất Giai đoạn 1:** Nhập 1 đoạn chat hoặc 1 file spec đều sinh ra cây `Story → Scenario → TestCase` hợp lệ trong SQLite ở trạng thái `UNBOUND` mà không đứt gãy batch.

### Giai đoạn 2: Rust MCP Servers (`qa-runner-mcp`, `qa-workspace-mcp`), `@playwright/mcp` & `BrowserCoderAgent`
* Dựng `qa-runner-mcp` và `qa-workspace-mcp` bằng Rust (có timeout, kill process con clean-up, kiểm tra đường dẫn workspace).
* Kết nối `@playwright/mcp` và viết bộ rút gọn **Accessibility Tree** (`[e1]`, `[e2]`, ...).
* Xây dựng `BrowserCoderAgent` để chuyển test case `UNBOUND → BOUND` và sinh mã kiểm thử POM (`playwright-python` / `playwright-dotnet` / `playwright-ts`).
* **Tiêu chí hoàn tất Giai đoạn 2:** Ánh xạ thành công test case lên màn hình web thật (`BOUND`), sinh file test/POM chuẩn và chạy được ít nhất 1 test case qua `qa-runner-mcp`.

### Giai đoạn 3: Dual-Loop Self-Healing (`0.65` / `0.85`) & Bằng Chứng Thực Thi
* Hoàn thiện `RunnerHealerAgent` xử lý lỗi locator/timeout theo 2 ngưỡng:
  * `>= 0.65`: Chạy tiếp luồng hiện tại và đánh dấu `HEALED`.
  * `>= 0.85`: Sinh unified diff lưu vào `healing_patches` (`PENDING_APPROVAL`) chờ duyệt cập nhật mã nguồn.
* Lưu trữ đầy đủ screenshot, log rút gọn và lịch sử chạy vào `execution_runs`.
* **Tiêu chí hoàn tất Giai đoạn 3:** Khi đổi tên/attribute một locator trên trang mẫu, hệ thống tự phục hồi lượt chạy (`>= 0.65`) và tạo diff sửa script (`>= 0.85`) để duyệt áp dụng.

### Giai đoạn 4: Tauri v2 Desktop Shell (Rust + React/TS) & Đóng Gói
* Dựng giao diện 3 cột (`100vh`) gồm `Test Explorer`, `Workspace/Diff/Evidence` và `Agent Stream/Quick Chat`.
* Viết `supervisor.rs` trong Tauri để khởi động Python `agent-orchestrator`, kiểm tra sức khỏe (healthcheck) và dừng toàn bộ tiến trình con khi đóng ứng dụng.
* **Tiêu chí hoàn tất Giai đoạn 4:** Mở ứng dụng Desktop duy nhất, thao tác xuyên suốt từ chat/tài liệu → sinh test case → bind UI → sinh script → chạy & duyệt diff self-healing mượt mà, không treo UI.

---

## 12. Checklist Kiểm Thử & Vận Hành Thực Tế

* [ ] **Không đơ/lag UI:** Mở bộ dữ liệu gồm 500+ test cases và chạy đồng thời 1 luồng sinh batch + 1 luồng chạy test; giao diện vẫn phản hồi mượt mà.
* [ ] **Không sót tiến trình con:** Bấm `Stop` giữa chừng hoặc đóng cửa sổ ứng dụng Tauri khi đang chạy Playwright/test runner; kiểm tra tiến trình con không bị treo mồ côi.
* [ ] **Sinh test từ cả Chat và Tài liệu:** Thử 1 câu chat ngắn mơ hồ (kiểm tra có cờ `ASSUMPTION_NEEDS_REVIEW`) và 1 tài liệu dài sinh trên 40 test cases (kiểm tra `Auto-Continuation` lưu đủ vào DB).
* [ ] **Che dữ liệu nhạy cảm:** Đưa chuỗi chứa API key/mật khẩu/connection string vào tài liệu/chat/log; xác nhận dữ liệu gửi ra LLM đã bị `SecretMasker` che an toàn.
* [ ] **Self-Healing đúng ngưỡng:** Đổi nhẹ attribute/text của một nút trên trang test; kiểm tra vòng lặp tự sửa chạy đúng logic ngưỡng `0.65` và `0.85` và hiển thị diff rõ ràng.

---

## 13. NHẬT KÝ QUYẾT ĐỊNH KIẾN TRÚC (bổ sung 2026-11-28)

> Phụ lục này **bổ sung** cho v2.0.0-DETAILED, không thay thế thân đặc tả. Khi phụ lục và thân đặc tả mâu thuẫn, **phụ lục thắng** (quyết định chốt sau, có người dùng xác nhận). Bản đầy đủ kèm ảnh hưởng task: `docs/MODULE_PLAN.md` §2.1.

| Mã | Hạng mục | Quyết định chốt | Ảnh hưởng kiến trúc |
|---|---|---|---|
| **Q-01** | Phạm vi MVP | Đăng ký đủ **4 intent mode** trên router; GĐ1 chỉ thực thi `CHAT_QUICK_CASE` + `DOC_INGEST_AND_GENERATE`; mở `SYNC_AND_AUTOMATE` ở GĐ2, `EXECUTE_AND_HEAL` ở GĐ3. | Không tạo dead-code ở GĐ1; hợp đồng payload khoá ngay từ router. |
| **Q-02** | Công nghệ điều phối | **Bỏ AutoGen**; giữ 4 vai (`Orchestrator/TestArchitect/BrowserCoder/RunnerHealer`) + `TaskStep` DAG sau interface `AgentRuntime`, giao tiếp qua SOP JSON Artifact. | Loại rủi ro thư viện archived; debug/replay từng step dễ hơn. |
| **Q-03** | Mô hình LLM | Adapter **OpenAI-compatible**, model chọn theo cấu hình; `max_tokens` động theo tác vụ; Auto-Continuation `15–25 cases/batch`. | Chạy được cả local (Ollama) lẫn cloud (OpenAI/DeepSeek/Claude) không sửa code lõi. |
| **Q-04** | Đa người dùng | **Một người dùng local**; không auth/RBAC trong MVP. | Schema DB và luồng khởi động app giữ đơn giản. |
| **Q-05** | Nền tảng | **macOS + Windows** (Tauri v2 + Python sidecar + Rust MCP). | Quản lý path và kill process group cross-platform là bắt buộc. |
| **Q-06** | Framework test đích | Chỉ sinh **`playwright-python`** trong MVP; hoãn `playwright-ts`/`playwright-dotnet`. | Tối giản codegen POM, `qa-runner-mcp` và bộ parser kết quả. |
| **Q-07** | Nơi lưu bằng chứng | Mặc định `<app_data_dir>/evidence/<project_id>/<run_id>/<case_id>/`; cho phép cấu hình theo Project qua cột `projects.evidence_root_dir TEXT NULL`; nếu nằm trong repo Git của dự án đích thì tự sinh `.gitignore`. | Không làm bẩn `git status` của dự án đích, vẫn linh hoạt khi cần xuất. |
| **Q-08** | Định danh tài liệu | Tên file chuẩn là **`docs/MASTER_SPECIFICATION.md`** (đổi tên thực thi ở M-001 F-001 kèm quét tham chiếu). | Thống nhất tham chiếu cho tài liệu con và chỉ mục. |
| **Q-09** | Giấy phép & tham khảo | `knowledges/` **chỉ tham khảo tư duy/thiết kế**, không copy mã nguồn. | An toàn pháp lý, codebase đồng nhất style. |
| **Q-10** | Mốc thời gian | **Không deadline cứng**; tuần tự GĐ1 → GĐ2 → GĐ3 → GĐ4, nghiệm thu sạch từng giai đoạn. | Ưu tiên độ ổn định GĐ1–GĐ2 trước khi mở rộng. |

**Bổ sung kỹ thuật kèm theo (đã đưa vào task, xem `docs/MODULE_PLAN.md` §4 và §6):**

- **D-04** Khoá idempotency `batch_key`/`step_key` cho batch và step; prompt batch kế tiếp mang `batch_index` + `generated_case_codes` để không lặp case và không lệch mã `TC-xxx`.
- **D-05** `AgentRuntime` có 2 hook bắt buộc: **pre-call** (`SecretMasker` + kiểm tra budget/token) và **post-call** (validate Pydantic, retry kèm lỗi, hết retry ⇒ step `FAILED`).
- **Single Writer Queue** ở tầng repository + tách `FTS5 rebuild/optimize` khỏi luồng ghi batch (M-002 F-005).
- **Giới hạn `max_nodes ≤ 150`** mỗi Accessibility snapshot; chỉ mở Iframe/Shadow DOM khi bước test nhắm đúng vùng (M-006 F-019).
- **Một nguồn hợp đồng IPC dùng chung** (JSON Schema/OpenAPI) giữa Rust (Tauri/MCP) và Python (`AgentRuntime`), có test contract trong CI (M-005 F-016).