---
module: M-009
stage: engineering-business-analyst
output: lean
source: code P0 tại main 7d69abd83, docs/JOURNAL.md 2026-12-08, docs/MODULE_PLAN.md §1.1, TRI-1796777942010-97e0
features: F-026, F-027, F-028, F-029
---
# Lean Spec — M-009 Runtime Platform

Backfill: brief và tiêu chí viết từ code đã giao (P0), không thêm phạm vi; docstring ghi "module M-008" là id cũ.
## Scope & Non-Goals
**Scope** (nền M-002 storage + M-005 IPC contract):
- F-026 WS/HTTP bridge: FastAPI `GET /healthz` + `WS /ws`, `EventBus` 7 tên sự kiện đóng, gate token, loopback-only.
- F-027 Project lifecycle + migration: CRUD `projects` qua single-writer queue, cascade khi xoá, bậc `PRAGMA user_version` v0→v1 (`task_steps`), idempotent.
- F-028 Orchestrator DAG: checkpoint/resume/cancel trên `task_steps`, step key theo run, phát sự kiện trạng thái.
- F-029 `snapshot`: tool IPC thứ 7 additive (a11y tree rút gọn ≤150 node, backend fixture có hàng rào root).

**Non-goals:** bind LAN/TLS/auth multi-user; DAG song song, retry/backoff; backend trình duyệt thật cho `snapshot`; route REST cho project; xoá mềm/audit; campaign & verdict (M-013), page analysis (M-010), artifact generation (M-011).
## Actors & Flows
- **Desktop UI** (client): mở `/ws` (kèm token nếu có), nhận `{event, payload}`; `GET /healthz` kiểm sống; không chạm DB trực tiếp.
- **Orchestrator/agent runtime** (system): CRUD project qua `Repository` (một writer thread), chạy plan qua `AgentRuntime`, phát sự kiện.
- **Operator** (dev/ops): đặt `QA_ORCH_TOKEN`, `QA_ORCH_PORT`, `QA_DB_PATH`, `QA_SNAPSHOT_{BACKEND,ROOT,FIXTURE}`; chọn host/port qua `run()`.
- **Python MCP client** (`McpRunnerClient`): gọi `snapshot` qua seam stdio, nhận dict rút gọn.

**Main:** UI mở `/ws` → token hợp lệ → subscribe → `run(run_id, plan, project_id)` → `session.started` → mỗi step `PENDING/RUNNING/DONE` kèm `agent.status`/`test.progress` → `session.completed`; project và step sống qua restart.
**Alternate:** crash giữa plan → `FAILED` + checkpoint → `resume()` chạy tiếp từ step chưa `DONE`, không chạy lại step xong.
**Error:** token sai → close 1008; tên sự kiện lạ → `publish` ném, không frame; update field lạ → `ValueError`; project lạ → `KeyError`; resume không plan → `KeyError`; snapshot thiếu `url` → `-32602`; thiếu backend → tool error "not configured"; fixture ngoài root → từ chối; `migrate()` lỗi → rollback giữ version cũ.
## Acceptance Map (F-026..F-029)
| Feature | Oracle file(s) | AC ids | Priority |
|---|---|---|---|
| F-026 | `services/agent-orchestrator/tests/api/test_ws_bridge.py` | AC-1 healthz, AC-2 fanout, AC-3 7 tên round-trip, AC-4 invalid-input (tên lạ), AC-5 unauthorized (1008), AC-6 boundary (DB file) | Must |
| F-027 | `services/agent-orchestrator/tests/acceptance/test_f027_project_lifecycle.py` | AC-1 create, AC-2 read/list/update/delete, AC-3 invalid-input + not-found, AC-4 cascade, AC-5 durability, AC-6 boundary (v0→v1, PK/FK/CHECK) | Must |
| F-028 | `services/agent-orchestrator/tests/test_orchestrator_resume.py` | AC-1 checkpoint FAILED, AC-2 resume skip, AC-3 boundary (step key), AC-4 events, AC-5 cancel, AC-6 invalid-input/not-found | Must |
| F-029 | `crates/qa-runner-mcp/tests/{tools_list,tools_contract}.rs`, `crates/qa-core-py/tests/contract_shape.rs`, `services/agent-orchestrator/tests/test_ipc_contract.py` | AC-1 contract 7 tool, AC-2 tools/list, AC-3 boundary (cap 150), AC-4 invalid-input/unconfigured, AC-5 permission boundary (root), AC-6 client seam | Must |

Criterion text chỉ sống trong `## Acceptance Criteria` của từng `feature-brief.md`; QA map và work order cite `AC-n`. `docs/MODULE_PLAN.md` §1.1 không có AC riêng cho F-026..F-029: mọi AC dẫn xuất từ code + oracle test đóng băng hành vi, mỗi AC mang dòng `trace:`.
## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | Một writer duy nhất cho mọi ghi SQLite; đọc không xếp hàng; lỗi op nhốt trong `Future`, không retry. | `app/repository/queue.py:1-6` |
| BR-2 | Tên sự kiện là tập đóng 7 tên khớp `WS_EVENT_NAMES` (`apps/desktop-ui/src/types/sop.ts`); sai tên bị chặn tại `publish`. | `app/api/events.py:1-6` |
| BR-3 | DB mặc định là file (`~/.ai-qa-test-studio/studio.db` hoặc `QA_DB_PATH`); `:memory:` chỉ khi chỉ định; boot chạy `initialize_schema()` rồi `migrate()`. | `app/api/server.py:43`, `app/main.py:27-45` |
| BR-4 | Trạng thái bền của step là `task_steps`; UI chỉ là bản chiếu từ sự kiện — cancel/FAILED phải khớp cả hai; một dòng mỗi `(run_id, step_index)`. | `app/agents/orchestrator.py:125-138` |
| BR-5 | Đổi contract IPC phải sửa `ipc.schema.json` trước; `ALL_TOOL_NAMES` luôn bằng đúng tập schema (7 tool). | `crates/qa-core-py/src/lib.rs:20-42` |
## Non-Functional Requirements
| ID | Quality | Measurable target | Source |
|---|---|---|---|
| NFR-1 | Security — loopback-only | Chỉ bind `127.0.0.1` (port `8765`, ghi đè `QA_ORCH_PORT`); `create_app()` không tự bind; không bind LAN/TLS. | `app/api/server.py:33-38,169-175` |
| NFR-2 | Security — token gate | Khi `QA_ORCH_TOKEN` đặt, chưa xác thực thì không subscribe; thiếu/sai token hoặc quá `DEFAULT_AUTH_TIMEOUT=5s` → close 1008. | `app/api/server.py:9-41`, `test_ws_bridge.py::test_missing_token_closes_with_1008` |
| NFR-3 | Data integrity — WAL/FK | Mỗi connection mang `journal_mode=WAL`, `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=5000`; đọc không bị chặn bởi ghi. | `app/storage/db.py:11-16` |
| NFR-4 | Durability — migration ladder | Bậc `PRAGMA user_version` v0→v1: mỗi bước là một transaction DDL + bump; crash để DB ở version áp dụng trọn vẹn cuối; chạy lại = no-op. | `app/storage/migrations.py:59-76` |
| NFR-5 | Compatibility — additive IPC | `snapshot` là tool thứ 7 additive: schema 7 tool = `ALL_TOOL_NAMES`; client cũ bỏ qua entry lạ; 6 tool cũ không đổi. | `contract_shape.rs::constants_equal_schema_tools_exactly` |
| NFR-6 | Availability & cost | `GET /healthz` → 200 + JSON `status=ok`, không ghi DB; `snapshot` ≤150 node/lần; frame JSON-RPC ≤ ~1 MiB. | `main.rs:52`, `tools_list.rs::snapshot_fixture_backend_returns_a_capped_content_dict` |
## Constraints & Data/Permission Boundaries
- P0 không thêm bảng ngoài `task_steps`; `projects`/`execution_runs` dùng schema M-002 hiện có; dữ liệu bền nằm trong DB file, UI không có quyền ghi trực tiếp.
- `snapshot` chỉ đọc tệp dưới `QA_SNAPSHOT_ROOT`; không ghi evidence; không đưa HTML thô vào LLM (ADR-003, `app/browser/playwright_binding.py:236-243`).
- Không phụ thuộc mạng ngoài loopback; token/secret không ghi vào log thường.
## Open Decisions
- Backend trình duyệt thật cho `snapshot` (Playwright/CDP) + thuật toán cắt cây theo visibility: chưa có ở P0, phải quyết trước khi M-010 dùng `snapshot` ngoài fixture. Owner: engineering-solution-designer (+ owner M-010).
- 7 tên sự kiện đang mirror thủ công giữa `sop.ts` và `events.py`: có nên sinh từ một nguồn? Vòng đời `QA_ORCH_TOKEN` (xoay/lưu) và hành vi khi chưa đặt token (mở trên loopback) chấp nhận ở P0 nhưng cần quyết trước bản phát hành desktop. Owner: engineering-solution-designer / security.
