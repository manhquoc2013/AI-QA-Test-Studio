# AI QA TEST STUDIO — TÀI LIỆU THIẾT KẾ & TRIỂN KHAI CHI TIẾT (PYTHON + RUST)

Phiên bản: 1.0  
Kiến trúc: **Rust Desktop Shell & MCP/Process Supervisor + Python Multi-Agent Orchestrator (`AutoGen`) + SOP Artifacts (`ISO/IEEE 29119`) + MCP Execution Layer**

---

## Mục Lục

1. [Tổng Quan & Lý Do Chuyển Đổi Kiến Trúc](#1-tổng-quan--lý-do-chuyển-đổi-kiến-trúc)
2. [Phân Chia Trách Nhiệm Python & Rust](#2-phân-chia-trách-nhiệm-python--rust)
3. [Kiến Trúc Tổng Thể & Luồng Dữ Liệu](#3-kiến-trúc-tổng-thể--luồng-dữ-liệu)
4. [Tiếp Nhận Đầu Vào Đa Nguồn: Chat Tự Do & Tài Liệu Đặc Tả](#4-tiếp-nhận-đầu-vào-đa-nguồn-chat-tự-do--tài-liệu-đặc-tả)
5. [Đội Ngũ Multi-Agent & Chuẩn Dữ Liệu SOP (ISO/IEEE 29119)](#5-đội-ngũ-multi-agent--chuẩn-dữ-liệu-sop-isoieee-29119)
6. [Cơ Chế Dual-Loop Self-Healing & Quản Lý Bằng Chứng](#6-cơ-chế-dual-loop-self-healing--quản-lý-bằng-chứng)
7. [Bảo Mật Outbound & Kiểm Soát Ngân Sách Token](#7-bảo-mật-outbound--kiểm-soát-ngân-sách-token)
8. [Thiết Kế Giao Diện Desktop 3 Cột (3-Pane Workspace)](#8-thiết-kế-giao-diện-desktop-3-cột-3-pane-workspace)
9. [Cấu Trúc Thư Mục Monorepo Chuẩn (Python + Rust)](#9-cấu-trúc-thư-mục-monorepo-chuẩn-python--rust)
10. [Đặc Tả Giao Thức Giao Tiếp (WebSocket Events & MCP Tools)](#10-đặc-tả-giao-thức-giao-tiếp-websocket-events--mcp-tools)
11. [Lộ Trình Triển Khai Chi Tiết Theo Từng Giai Đoạn](#11-lộ-trình-triển-khai-chi-tiết-theo-từng-giai-đoạn)
12. [Checklist Kiểm Thử & Vận Hành Thực Tế](#12-checklist-kiểm-thử--vận-hành-thực-tế)

---

## 1. Tổng Quan & Lý Do Chuyển Đổi Kiến Trúc

Hệ thống **AI QA Test Studio** được thiết kế nhằm tự động hóa toàn bộ vòng đời kiểm thử chất lượng phần mềm từ giai đoạn phân tích yêu cầu cho tới kiểm thử tự động và duy trì kịch bản:

- **Sinh Test Story → Test Scenario → Test Case (chuẩn ISO/IEEE 29119)** từ **chat tự do** hoặc **tài liệu đặc tả/mã nguồn/API/DB**.
- **Ánh xạ Test Case với UI thực tế** (`UNBOUND` → `BOUND`) và sinh mã kiểm thử tự động theo mô hình **Page Object Model (POM)** cho `Playwright (Python / TypeScript)` hoặc `C# (NUnit / xUnit)`.
- **Thực thi bộ kiểm thử** và **tự phục hồi locator (Dual-Loop Self-Healing)** khi giao diện thay đổi, kèm theo lưu trữ bằng chứng (screenshot, DOM snapshot, log đã lọc).

### Các Vấn Đề Cốt Lõi Được Giải Quyết Triệt Để
1. **Giật lag giao diện & đơ event loop:** Tách biệt hoàn toàn giao diện desktop và vòng đời tiến trình khỏi vòng lặp chạy trình duyệt, test runner và gọi LLM.
2. **Tràn token & nhiễu ngữ cảnh:** Thay vì đổ toàn bộ HTML/DOM hoặc raw JSON vào prompt, hệ thống dùng **Accessibility Tree rút gọn** và giao tiếp giữa các Agent bằng **SOP Artifacts có cấu trúc**.
3. **Khó mở rộng & khó bảo trì:** Thay vì nhúng mọi logic vào một khối mã duy nhất, tách rõ **Rust Core/Shell**, **Python Multi-Agent Orchestrator**, và **MCP Execution Layer**.

---

## 2. Phân Chia Trách Nhiệm Python & Rust

Việc kết hợp **Rust** và **Python** tận dụng đúng thế mạnh của từng ngôn ngữ:

| Tầng hệ thống | Ngôn ngữ | Công nghệ / Thư viện đề xuất | Trách nhiệm chính |
| :--- | :--- | :--- | :--- |
| **Desktop Shell & UI** | **Rust + TypeScript/React** | `Tauri v2`, `React`, `TypeScript`, `Monaco Editor`, Virtual List | Hiển thị giao diện 3 cột mượt mà, quản lý cửa sổ, duyệt diff code, xem bằng chứng lỗi, điều khiển tiến trình sidecar. |
| **Process & MCP Supervisor** | **Rust** | `tokio`, `serde`, `serde_json`, `rmcp` / JSON-RPC over `stdio` | Khởi chạy, giám sát health-check, áp dụng timeout và dọn dẹp sạch tiến trình con (tránh process mồ côi khi đóng app hoặc khi runner treo). |
| **Native Heavy Utilities (Tùy chọn)** | **Rust (`PyO3`)** | `pyo3`, `regex`, `walkdir` | Xử lý nhanh các tác vụ quét thư mục lớn, lọc/băm file log dung lượng lớn, tính toán diff/so khớp chuỗi khi Python gọi trực tiếp. |
| **Multi-Agent Orchestrator** | **Python** | `autogen-agentchat`, `FastAPI` / `WebSocket`, `Pydantic v2` | Điều phối nhóm Agent (`Orchestrator`, `Test Architect`, `Coder`, `Healer`), phân loại đầu vào (Chat vs Tài liệu), chia batch sinh test case. |
| **Storage & Search** | **Python + SQLite** | `SQLite` (`WAL mode` + `FTS5`) | Lưu trữ `Story`, `Scenario`, `Test Case`, trạng thái `UNBOUND/BOUND`, lịch sử chạy test và tìm kiếm toàn văn tốc độ cao. |
| **Outbound Security** | **Python** | `SecretMasker` | Tự động che giấu thông tin nhạy cảm (`API key`, `token`, `password`, `connection string`, `secret`) trước khi gửi dữ liệu ra LLM. |

### Hai Mô Hình Kết Nối Python & Rust
- **Mô hình Sidecar + RPC/MCP (Khuyến nghị mặc định):** Rust chạy Tauri shell và giám sát các tiến trình con (`agent-orchestrator` Python, `qa-runner-mcp`, `qa-workspace-mcp`, `@playwright/mcp`). Giao diện giao tiếp với Python qua WebSocket/HTTP; Python giao tiếp với công cụ qua MCP.
- **Mô hình Hybrid `PyO3`:** Khi cần xử lý tác vụ nặng cục bộ trên dữ liệu lớn mà không muốn tốn chi phí tuần tự hóa lớn qua IPC, đóng gói hàm Rust vào crate `qa-core-py` để Python import trực tiếp.

---

## 3. Kiến Trúc Tổng Thể & Luồng Dữ Liệu

```text
+---------------------------------------------------------------------------------+
|                   RUST DESKTOP SHELL & SUPERVISOR (Tauri v2)                    |
|  +---------------------------+  +--------------------------+  +---------------+ |
|  |   1. Test Explorer Tree   |  |  2. Case / Diff / Proof  |  |  3. Agent     | |
|  |  (Story/Scenario/Case)    |  |  (Editor, Monaco, Img)   |  |  Stream/Chat  | |
|  +---------------------------+  +--------------------------+  +---------------+ |
|  |          Process & Lifecycle Manager (Start/Stop/Timeout/Cleanup)         |
+----------------------------------------+----------------------------------------+
                                         | WebSocket / JSON-RPC
                                         v
+---------------------------------------------------------------------------------+
|                 PYTHON MULTI-AGENT ORCHESTRATOR (AutoGen)                       |
|                                                                                 |
|  +--------------------------+           +------------------------------------+  |
|  |    Orchestrator Agent    |---------->|       SOP State Store (SQLite)     |  |
|  |  - Intent Router         |           |  - Stories / Scenarios / Cases     |  |
|  |  - Task Delegation       |           |  - Binding: UNBOUND / BOUND        |  |
|  |  - Batch Continuation    |           |  - Run & Healing History           |  |
|  +------------+-------------+           +------------------------------------+  |
|               |                                                                 |
|       +-------+----------------+-----------------------+                        |
|       v                        v                       v                        |
|  [Test Architect Agent]   [Browser & Coder Agent]  [Runner & Healer Agent]      |
|  - Chat / Spec -> ISO     - Accessibility Tree     - Run test via MCP            |
|  - Happy/Neg/Boundary     - UNBOUND -> BOUND       - Dual-Loop Self-Healing      |
+-------+------------------------+-----------------------+------------------------+
        |                        |                       |
        v                        v                       v
+---------------------------------------------------------------------------------+
|                         MCP & NATIVE EXECUTION LAYER                            |
|  +--------------------+   +--------------------+   +-------------------------+  |
|  |  @playwright/mcp   |   |  qa-runner-mcp     |   |  qa-workspace-mcp       |  |
|  |  (Browser/A11y)    |   |  (pytest/dotnet/   |   |  (Files/Repo/Git Diff)  |  |
|  |                    |   |   playwright CLI)  |   |                         |  |
|  +--------------------+   +--------------------+   +-------------------------+  |
+---------------------------------------------------------------------------------+
```

### Luồng Hoạt Động Chuẩn Từ Đầu Đến Cuối
1. **Tiếp nhận yêu cầu:** Người dùng nhập chat nhanh hoặc chọn tài liệu/project trên Desktop UI.
2. **Lọc bảo mật & phân loại:** `SecretMasker` che dữ liệu nhạy cảm; `Orchestrator Agent` xác định chế độ xử lý (`FAST_CHAT` hoặc `SPEC_INGESTION`).
3. **Sinh SOP Artifacts:** `Test Architect Agent` tạo `Story → Scenario → Test Case` chuẩn ISO/IEEE 29119 ở trạng thái `UNBOUND` và lưu vào SQLite.
4. **Ánh xạ UI & sinh script:** `Browser & Coder Agent` kết nối `@playwright/mcp`, đọc Accessibility Tree rút gọn, chuyển trạng thái sang `BOUND` và sinh code kiểm thử POM.
5. **Thực thi & tự phục hồi:** `qa-runner-mcp` chạy bộ test; nếu lỗi locator/timeout, `Runner & Healer Agent` chạy **Dual-Loop Self-Healing**, lưu bằng chứng và gửi diff/kết quả về UI.

---

## 4. Tiếp Nhận Đầu Vào Đa Nguồn: Chat Tự Do & Tài Liệu Đặc Tả

Ứng dụng hỗ trợ hai luồng tiếp nhận chính để đảm bảo linh hoạt trong mọi tình huống làm việc:

### 4.1. Luồng Chat Tự Do (Quick Prompt / Ad-hoc Requirement)
- **Ví dụ đầu vào:** *"Luồng đặt lại mật khẩu qua email: link hết hạn sau 15 phút, không cho dùng lại mật khẩu trong 3 lần gần nhất."*
- **Cách xử lý:**
  - Bỏ qua bước truy vấn kho tài liệu dài.
  - `Test Architect Agent` phân tách ngay thành **Test Story**, **Test Scenario** và các **Test Case** bao gồm: *Happy path*, *Negative cases* (link hết hạn, link sai/đã dùng, trùng mật khẩu cũ) và *Boundary cases* (mật khẩu tối thiểu/tối đa, thời điểm sát mốc 15 phút).
  - Các chi tiết chưa được nêu rõ trong câu chat sẽ được tự động bổ sung hợp lý và gắn cờ `review_flag = "ASSUMPTION_NEEDS_REVIEW"` để QA kiểm tra nhanh.

### 4.2. Luồng Tài Liệu Đặc Tả, Mã Nguồn & API
- **Định dạng hỗ trợ:** `.md`, `.txt`, `.docx`, `.pdf`, `.xlsx` / `.csv`, OpenAPI/Swagger (`.json` / `.yaml`), SQL schema, mã nguồn ứng dụng, ảnh chụp màn hình UI/luồng nghiệp vụ.
- **Quy trình băm & truy xuất:**
  1. Trích xuất văn bản/bảng/cấu trúc và phân đoạn theo heading/mục logic.
  2. Đánh chỉ mục toàn văn vào **SQLite FTS5** để truy xuất đúng đoạn liên quan cho từng module.
  3. **Auto-Continuation (Chia lô tự động):** Khi tài liệu lớn có thể sinh hàng chục đến hàng trăm test case, `Orchestrator Agent` chia theo từng `Story` hoặc từng lô nhỏ (`15–25 test cases / lần gọi`), lưu liên tục vào DB dưới trạng thái `UNBOUND` và tự động gọi tiếp lô kế tiếp cho đến khi hoàn tất.

---

## 5. Đội Ngũ Multi-Agent & Chuẩn Dữ Liệu SOP (ISO/IEEE 29119)

### 5.1. Phân Vai Các Agent
- **Orchestrator Agent:** Nhận mục tiêu từ người dùng, lập kế hoạch thực thi, phân công task cho các Agent chuyên môn, quản lý vòng lặp `Auto-Continuation` và tổng hợp trạng thái gửi về UI.
- **Test Architect Agent:** Chuyên chuyển đổi chat hoặc tài liệu thành cấu trúc phân cấp `Story → Scenario → Test Case` theo chuẩn **ISO/IEEE 29119**, gắn trạng thái ban đầu `UNBOUND`.
- **Browser & Coder Agent:** Tương tác trình duyệt qua `@playwright/mcp`, trích xuất **Accessibility Tree rút gọn** (chỉ giữ các node tương tác/ngữ nghĩa kèm mã tham chiếu ngắn gọn như `[e1]`, `[e2]`), liên kết test case thành `BOUND` và sinh mã script theo chuẩn POM.
- **Runner & Healer Agent:** Gọi `qa-runner-mcp` để chạy test, đọc log/stacktrace/screenshot khi thất bại, thực hiện **Dual-Loop Self-Healing** và cập nhật trạng thái thực thi (`PASSED`, `FAILED`, `HEALED`).

### 5.2. Schema SOP Artifact (JSON / Pydantic)

```json
{
  "project_id": "proj-checkout-v1",
  "story": {
    "story_id": "ST-001",
    "title": "Thanh toán đơn hàng trực tuyến",
    "source_type": "SPEC_DOC",
    "source_ref": "docs/SRS_Checkout.md#3.2"
  },
  "scenarios": [
    {
      "scenario_id": "SC-001",
      "title": "Thanh toán thất bại khi không đủ số dư",
      "test_type": "NEGATIVE",
      "test_cases": [
        {
          "case_id": "TC-001",
          "standard": "ISO-29119",
          "title": "Từ chối giao dịch khi số dư nhỏ hơn giá trị đơn hàng",
          "priority": "HIGH",
          "binding_status": "BOUND",
          "review_flag": "VERIFIED",
          "preconditions": [
            "Tài khoản đã đăng nhập với số dư khả dụng 50.000 VND",
            "Giỏ hàng có đơn hàng trị giá 120.000 VND"
          ],
          "steps": [
            {
              "step_no": 1,
              "action": "Mở trang thanh toán và chọn phương thức Ví nội bộ",
              "target_hint": "button:has-text('Ví nội bộ')",
              "expected": "Hiển thị số dư khả dụng 50.000 VND"
            },
            {
              "step_no": 2,
              "action": "Nhấn nút Xác nhận thanh toán",
              "target_hint": "button:has-text('Xác nhận thanh toán')",
              "expected": "Hiển thị thông báo lỗi số dư không đủ và không trừ tiền"
            }
          ],
          "test_data": {
            "balance": 50000,
            "order_total": 120000
          },
          "automation": {
            "framework": "playwright-python",
            "page_object": "pages/checkout_page.py",
            "test_file": "tests/checkout/test_insufficient_balance.py",
            "last_run_status": "HEALED",
            "heal_confidence": 0.88
          }
        }
      ]
    }
  ]
}
```

### 5.3. Vòng Đời Trạng Thái Của Test Case
- **Trạng thái liên kết UI:** `UNBOUND` (mới sinh từ chat/tài liệu, chưa ánh xạ selector/script) → `BOUND` (đã ánh xạ thành phần UI và sinh/gắn script tự động).
- **Trạng thái kiểm duyệt:** `VERIFIED` (khớp rõ yêu cầu/tài liệu) hoặc `ASSUMPTION_NEEDS_REVIEW` (có phần suy diễn từ chat/spec mơ hồ, cần QA xác nhận).
- **Trạng thái thực thi:** `PENDING` → `PASSED` | `FAILED` | `HEALED`.

---

## 6. Cơ Chế Dual-Loop Self-Healing & Quản Lý Bằng Chứng

Khi một bước kiểm thử thất bại do thay đổi locator hoặc độ trễ UI (`TimeoutError` / `Element not found` / `Strict mode violation`), hệ thống kích hoạt **Dual-Loop Self-Healing** với hai ngưỡng tin cậy tách biệt:

### Ngưỡng 1 — Runtime Loop ($\text{Confidence} \ge 0.65$): Giữ Mạch Chạy Hiện Tại
1. Thu thập trạng thái lỗi: thông điệp lỗi, bước đang thực thi, **Accessibility Tree rút gọn** hiện tại và ảnh chụp màn hình.
2. `Healer Agent` đề xuất locator ứng viên mới và tính điểm tin cậy ($\text{Confidence}$).
3. Nếu $\text{Confidence} \ge 0.65$: áp dụng locator tạm thời trong phiên chạy hiện tại để thử lại bước đó và đi tiếp các bước sau (không làm đứt gãy toàn bộ test suite). Đánh dấu case là `HEALED`.

### Ngưỡng 2 — Persistence Loop ($\text{Confidence} \ge 0.85$): Đề Xuất Vá Mã Nguồn
1. Khi $\text{Confidence} \ge 0.85$ (hoặc sau khi chạy thử thành công với locator mới), `Healer Agent` sinh **Unified Diff** cho file Page Object / Test Script.
2. Tùy theo cấu hình dự án:
   - **Chế độ Review (Mặc định):** Hiển thị diff trên tab **Automation Code & Diff** để người dùng duyệt (`Approve & Apply`) trước khi ghi đè file trên đĩa.
   - **Chế độ Auto-Apply:** Tự động ghi diff vào file và ghi nhận lịch sử thay đổi để kiểm tra lại.
3. Nếu $\text{Confidence} < 0.65$: dừng tự sửa cho bước đó, giữ trạng thái `FAILED` và đính kèm đầy đủ bằng chứng để QA/Dev kiểm tra.

### Lưu Trữ Bằng Chứng (Evidence Store)
Mỗi lần chạy test hoặc tự phục hồi đều lưu gói bằng chứng theo `run_id` và `case_id`:
- `screenshot.png`: ảnh chụp tại thời điểm lỗi/tự sửa.
- `a11y_snapshot.json`: cây phần tử rút gọn tại thời điểm lỗi.
- `runner_log.txt`: log thực thi đã lọc sạch nhiễu và che thông tin nhạy cảm.
- `patch.diff`: bản vá code (nếu có).

---

## 7. Bảo Mật Outbound & Kiểm Soát Ngân Sách Token

### 7.1. Lớp `SecretMasker` Trước Khi Gửi Ra LLM
Mọi nội dung văn bản, tài liệu, DOM/Accessibility Tree, log lỗi hoặc đoạn mã trước khi gửi tới model (đặc biệt khi dùng model cloud) đều đi qua `SecretMasker`:
- Che các mẫu khóa/token (`API keys`, `Bearer tokens`, `JWT`, `AWS/GCP/GitHub secrets`, `private keys`).
- Che chuỗi kết nối CSDL (`connection strings`), mật khẩu, mã OTP/PIN trong dữ liệu mẫu hoặc log.
- Thay thế bằng placeholder có định dạng như `[MASKED_SECRET]`, `[MASKED_PASSWORD]`, `[MASKED_TOKEN]` để giữ ngữ cảnh cấu trúc mà không rò rỉ bí mật.

### 7.2. Kiểm Soát Ngân Sách Token
- **Không gửi raw HTML:** Luôn chuyển đổi sang Accessibility Tree rút gọn, chỉ giữ `role`, `name`, `label`, `placeholder`, `test_id` và chỉ mục `[eN]`.
- **Giới hạn kích thước log & snippet:** Cắt gọn stacktrace về các frame liên quan đến mã kiểm thử/ứng dụng và giới hạn số lượng phần tử UI trong mỗi lượt khám phá.
- **Phân tầng model linh hoạt:** Có thể cấu hình model nhanh/rẻ hoặc local cho các tác vụ lặp nhiều (sinh test case hàng loạt, trích xuất bước) và model mạnh hơn cho phân tích lỗi phức tạp hoặc sinh code/diff.

---

## 8. Thiết Kế Giao Diện Desktop 3 Cột (3-Pane Workspace)

Giao diện áp dụng nguyên tắc **3-Pane Workspace** trên **Tauri v2 + React + TypeScript**:
- Cố định chiều cao khung nhìn (`100vh`), **không lồng vùng cuộn (`nested scroll`)** gây giật lag.
- Sử dụng **Virtual List / Virtual Tree** để duyệt mượt các bộ hàng trăm Test Case.
- **Không đổ raw JSON thô ra màn hình chính**; mọi dữ liệu đều hiển thị qua form, bảng, tree, diff viewer và thẻ trạng thái trực quan.

### Bố Cục 3 Cột
1. **Cột Trái (25% — Test Explorer):**
   - Cây phân cấp: `Project` → `Test Story` → `Test Scenario` → `Test Case`.
   - Badge trạng thái rõ ràng (`UNBOUND`, `BOUND`, `PASSED`, `HEALED`, `FAILED`, `NEEDS_REVIEW`).
   - Thanh nút thao tác nhanh: **`Import Spec`**, **`Sync UI (Bind)`**, **`Run Suite`**, **`Audit Report`**.
2. **Cột Giữa (45% — Workspace, Diff & Evidence):**
   - **Tab Test Case:** Chỉnh sửa trực tiếp `Preconditions`, `Steps` (`Action`, `Target Hint`, `Expected`), `Test Data`, trạng thái duyệt.
   - **Tab Automation & Diff:** Trình soạn thảo code (`Monaco Editor`) + chế độ so sánh diff để duyệt bản vá Self-Healing.
   - **Tab Evidence:** Xem ảnh chụp màn hình, snapshot rút gọn và log chạy test.
3. **Cột Phải (30% — Multi-Agent Stream & Quick Chat):**
   - Khung chat tự do để nhập yêu cầu nhanh hoặc ra lệnh cho đội Agent.
   - Luồng hoạt động theo thời gian thực của từng Agent (`Orchestrator`, `Test Architect`, `Browser & Coder`, `Runner & Healer`) kèm các nút điều khiển `Pause`, `Resume`, `Stop`, `Approve`.

---

## 9. Cấu Trúc Thư Mục Monorepo Chuẩn (Python + Rust)

```text
ai-qa-test-studio/
├── apps/
│   └── desktop-tauri/                        # Tauri v2 (Rust) + React + TypeScript
│       ├── src/
│       │   ├── components/
│       │   │   ├── explorer/                 # Cây Story / Scenario / Test Case (Virtual)
│       │   │   ├── workspace/                # Case Editor, Monaco Code/Diff, Evidence Viewer
│       │   │   └── agents/                   # Quick Chat & Multi-Agent Live Stream
│       │   ├── hooks/                        # WebSocket client & state store
│       │   └── types/                        # TypeScript types khớp SOP Schema
│       └── src-tauri/
│           ├── Cargo.toml
│           └── src/
│               ├── main.rs                   # Khởi chạy Tauri app
│               └── supervisor.rs             # Quản lý tiến trình sidecar Python & MCP
├── crates/
│   ├── qa-runner-mcp/                        # Rust MCP Server: chạy test & thu thập evidence
│   │   ├── Cargo.toml
│   │   └── src/main.rs
│   ├── qa-workspace-mcp/                     # Rust MCP Server: quét file, đọc/ghi script & diff
│   │   ├── Cargo.toml
│   │   └── src/main.rs
│   └── qa-core-py/                           # (Tùy chọn) PyO3 crate xử lý file/log nặng cho Python
│       ├── Cargo.toml
│       └── src/lib.rs
├── services/
│   └── agent-orchestrator/                   # Python Backend (AutoGen + FastAPI + SQLite)
│       ├── pyproject.toml
│       └── app/
│           ├── main.py                       # FastAPI + WebSocket gateway
│           ├── agents/
│           │   ├── orchestrator.py           # Điều phối, Intent Router, Batch Continuation
│           │   ├── test_architect.py         # Sinh Story/Scenario/Case chuẩn ISO 29119
│           │   ├── browser_coder.py          # Ánh xạ UNBOUND->BOUND & sinh code POM
│           │   └── runner_healer.py          # Chạy test & Dual-Loop Self-Healing
│           ├── schemas/
│           │   └── sop_models.py             # Pydantic models cho SOP Artifacts
│           ├── ingestion/
│           │   ├── chat_parser.py            # Xử lý đầu vào chat tự do
│           │   └── doc_indexer.py            # Đọc & băm tài liệu vào SQLite FTS5
│           ├── security/
│           │   └── secret_masker.py          # Che thông tin nhạy cảm trước khi gửi LLM
│           └── storage/
│               └── sqlite_store.py           # SQLite WAL mode + FTS5 + Evidence metadata
├── docs/
│   └── ARCHITECTURE.md                       # Tài liệu kiến trúc
└── README.md
```

---

## 10. Đặc Tả Giao Thức Giao Tiếp (WebSocket Events & MCP Tools)

### 10.1. Sự Kiện WebSocket Từ Python Orchestrator Tới Rust Desktop UI
- `session.started`: Bắt đầu một phiên làm việc (`session_id`, `mode`: `CHAT` | `SPEC` | `SYNC_BIND` | `RUN_SUITE`).
- `agent.status`: Cập nhật trạng thái từng Agent (`IDLE`, `THINKING`, `CALLING_TOOL`, `HEALING`, `WAITING_APPROVAL`) kèm thông điệp ngắn gọn.
- `sop.updated`: Khi có `Story`, `Scenario` hoặc `Test Case` mới được tạo/cập nhật/chuyển `UNBOUND -> BOUND` (kèm thông tin batch hiện tại `current_batch / total_batches`).
- `test.progress`: Tiến độ chạy từng test case (`case_id`, `status`: `PASSED` | `FAILED` | `HEALED`, `duration_ms`).
- `healing.diff_ready`: Khi có bản vá locator đạt ngưỡng lưu (`>= 0.85`), gửi kèm `case_id`, `file_path`, `confidence` và `unified_diff` để người dùng duyệt.
- `session.completed` / `session.error`: Kết thúc phiên hoặc báo lỗi có cấu trúc.

### 10.2. Nhóm Công Cụ Chuẩn Trên Tầng MCP
1. **`@playwright/mcp` (Browser & A11y):**
   - Điều hướng trang, thao tác click/fill/select, chụp ảnh màn hình và lấy Accessibility Tree rút gọn để khám phá UI hoặc tự phục hồi locator.
2. **`qa-runner-mcp` (Rust):**
   - `run_test_suite`: Chạy lệnh kiểm thử (`pytest`, `playwright test`, `dotnet test`) với giới hạn thời gian (`timeout_sec`), trả về `exit_code`, danh sách kết quả từng case và đường dẫn file bằng chứng.
   - `collect_evidence`: Gom ảnh chụp màn hình, snapshot và log sạch theo `run_id`.
3. **`qa-workspace-mcp` (Rust):**
   - `scan_workspace`: Liệt kê cấu trúc thư mục dự án test / Page Objects hiện có.
   - `read_file` / `write_file` / `apply_unified_diff`: Đọc file mẫu POM, ghi script mới hoặc áp dụng diff đã được duyệt an toàn trong phạm vi thư mục workspace được phép.

---

## 11. Lộ Trình Triển Khai Chi Tiết Theo Từng Giai Đoạn

### Giai Đoạn 1 — Nền Tảng Python Orchestrator, `SecretMasker` & SOP Store
- Khởi tạo `services/agent-orchestrator` với `FastAPI`, `WebSocket` và `Pydantic` schemas (`Story`, `Scenario`, `TestCase`).
- Cấu hình `SQLite` chế độ `WAL` và bảng `FTS5` cho tài liệu/test case.
- Xây dựng `SecretMasker` và áp dụng bắt buộc ở lớp gửi prompt/context ra LLM.
- Cài đặt `Test Architect Agent` hỗ trợ cả **chat tự do** lẫn **tài liệu**, có cơ chế **Auto-Continuation** theo từng batch (`15–25 cases/lần`).

### Giai Đoạn 2 — Rust MCP Servers (`qa-runner-mcp`, `qa-workspace-mcp`) & `@playwright/mcp`
- Dựng `crates/qa-runner-mcp` và `crates/qa-workspace-mcp` bằng Rust (`tokio`), hỗ trợ hủy tiến trình con sạch sẽ khi hết giờ hoặc khi người dùng bấm `Stop`.
- Kết nối `@playwright/mcp` để trích xuất Accessibility Tree rút gọn.
- Xây dựng `Browser & Coder Agent` ánh xạ test case từ `UNBOUND` sang `BOUND` và sinh mã kiểm thử theo cấu trúc POM.

### Giai Đoạn 3 — Dual-Loop Self-Healing & Bằng Chứng
- Hoàn thiện `Runner & Healer Agent` với hai ngưỡng tin cậy:
  - $\ge 0.65$: thử lại ngay trong lượt chạy và gắn nhãn `HEALED`.
  - $\ge 0.85$: tạo `unified_diff` chờ duyệt hoặc tự động áp dụng theo cấu hình.
- Chuẩn hóa lưu trữ bằng chứng (`screenshot.png`, `a11y_snapshot.json`, `runner_log.txt`) gắn với từng `case_id` và `run_id`.

### Giai Đoạn 4 — Tauri v2 Desktop Shell (Rust + React/TS) & Đóng Gói
- Xây dựng giao diện 3 cột (`Test Explorer`, `Workspace/Diff/Evidence`, `Agent Stream/Chat`) dùng Virtual List và Monaco Editor.
- Viết `supervisor.rs` trong `src-tauri` để khởi động sidecar Python, kiểm tra sức khỏe (`health-check`) và tắt gọn mọi tiến trình con khi thoát ứng dụng.

---

## 12. Checklist Kiểm Thử & Vận Hành Thực Tế

- [ ] **Không đơ/lag UI:** Mở bộ dữ liệu gồm 500+ test cases và chạy đồng thời 1 luồng sinh batch + 1 luồng chạy test; giao diện vẫn phản hồi mượt mà.
- [ ] **Không sót tiến trình con:** Bấm `Stop` giữa chừng hoặc đóng cửa sổ ứng dụng Tauri khi đang chạy Playwright/test runner; kiểm tra tiến trình con không bị treo mồ côi.
- [ ] **Sinh test từ cả Chat và Tài liệu:** Thử 1 câu chat ngắn mơ hồ (kiểm tra có cờ `ASSUMPTION_NEEDS_REVIEW`) và 1 tài liệu dài sinh trên 40 test cases (kiểm tra `Auto-Continuation` lưu đủ vào DB).
- [ ] **Che dữ liệu nhạy cảm:** Đưa chuỗi chứa API key/mật khẩu/connection string vào tài liệu/chat/log; xác nhận dữ liệu gửi ra LLM đã bị `SecretMasker` che an toàn.
- [ ] **Self-Healing đúng ngưỡng:** Đổi nhẹ attribute/text của một nút trên trang test; kiểm tra vòng lặp tự sửa chạy đúng logic ngưỡng `0.65` và `0.85` và hiển thị diff rõ ràng.