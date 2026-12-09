---
id: F-029
name: Tool snapshot (7th IPC tool)
slug: snapshot-tool
module-id: M-009
status: implemented
classification: local
priority: medium
created: 2026-12-08T11:45:21Z
last-updated: 2026-12-09T01:47:53Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - crates/qa-core-py/src/lib.rs
  - crates/qa-core-py/contracts/ipc.schema.json
  - crates/qa-core-py/tests/contract_shape.rs
  - crates/qa-runner-mcp/src/main.rs
  - crates/qa-runner-mcp/tests/tools_list.rs
  - services/agent-orchestrator/app/browser/playwright_binding.py
  - services/agent-orchestrator/tests/test_ipc_contract.py
  - services/agent-orchestrator/tests/test/test_mcp_runner_client_snapshot.py
---
# Feature: Tool snapshot (7th IPC tool)

## Description

`snapshot` được thêm như tool IPC **thứ 7 kiểu additive** vào contract dùng chung `crates/qa-core-py/contracts/ipc.schema.json`: đầu vào `{url: string (bắt buộc), include_iframes: boolean (mặc định false)}`, đầu ra `{"nodes": [...], "meta": {...}}` là accessibility tree đã rút gọn, tối đa 150 node mỗi lần gọi, kèm `meta` gồm `url`, `include_iframes`, `node_count`, `total_nodes`, `truncated`, `fixture_meta`. Hằng `TOOL_SNAPSHOT` và `ALL_TOOL_NAMES` trong `qa-core-py` phải bằng đúng tập 7 tool của schema; `qa-runner-mcp` publish `snapshot` trong `tools/list` với description nêu rõ "reduced accessibility tree". Backend của tool chọn qua biến môi trường (`QA_SNAPSHOT_BACKEND=fixture` + `QA_SNAPSHOT_ROOT` + `QA_SNAPSHOT_FIXTURE`) và fixture phải nằm trong `QA_SNAPSHOT_ROOT`; chưa cấu hình backend thì trả tool error có kiểu, không làm chết server. Phía Python, `McpRunnerClient.snapshot(url, include_iframes=False)` gọi tool này qua seam stdio và chỉ trả dict đã rút gọn — raw HTML không bao giờ đi qua (ADR-003).

## Business Intent

Module phân tích trang (M-010) và self-healing (M-006) cần nhìn thấy cấu trúc trang như người dùng thấy, không phải HTML thô: một accessibility tree rút gọn vừa ngân sách token của LLM và ổn định giữa các lần gọi. Đưa `snapshot` vào contract IPC chung nghĩa là cả server Rust lẫn client Python cùng thấy một định nghĩa duy nhất, và giới hạn 150 node + kiểm soát đường dẫn fixture là hàng rào chi phí và an toàn (đọc tệp ngoài workspace bị từ chối).

## Flow Summary

Caller (Python `McpRunnerClient.snapshot`) kiểm `url` không rỗng → gửi `tools/call` `{"name": "snapshot", "arguments": {"url", "include_iframes"}}` qua stdin, một dòng JSON-RPC 2.0 → `qa-runner-mcp` validate tham số (thiếu `url` → `-32602`) → chọn backend theo `QA_SNAPSHOT_BACKEND` (chưa cấu hình → `result.is_error = true` với nội dung "not configured") → backend `fixture` đọc `QA_SNAPSHOT_FIXTURE` sau khi canonicalize và từ chối nếu nằm ngoài `QA_SNAPSHOT_ROOT` → cắt còn 150 node đầu, tính `node_count`/`total_nodes`/`truncated`, echo `url` + `include_iframes`, giữ `fixture_meta` → trả `{"nodes", "meta"}` trong `result.content` → client trả dict đó cho tầng agent.

## Acceptance Criteria

- AC-1 (Must): Given `contracts/ipc.schema.json` và crate `qa-core-py`, when chạy contract test, then schema khai đúng 7 tool, mỗi tool có `input_schema.type = "object"` kèm `properties`, tập `ALL_TOOL_NAMES` bằng đúng tập tên của schema, và required params được pin — riêng `snapshot` chỉ bắt buộc `{url}`. (trace: `crates/qa-core-py/tests/contract_shape.rs::constants_equal_schema_tools_exactly`, `::required_param_sets_are_pinned`; `services/agent-orchestrator/tests/test_ipc_contract.py::test_ipc_schema_asserts_six_tools_and_required_params`)
- AC-2 (Must): Given binary `qa-runner-mcp`, when client gửi `tools/list`, then danh sách là 3 tool server này cài đặt, đúng thứ tự schema và **kết thúc bằng** `snapshot`; entry `snapshot` có `required = ["url"]`, `include_iframes` là optional, và description chứa "accessibility". (trace: `crates/qa-runner-mcp/tests/tools_list.rs::tools_list_returns_runner_tools_in_schema_order`, `crates/qa-runner-mcp/tests/tools_contract.rs::tools_list_names_and_descriptions_match_schema`)
- AC-3 (Must, boundary): Given fixture 200 node và `QA_SNAPSHOT_BACKEND=fixture`, when gọi `snapshot(url, include_iframes=true)`, then trả đúng 150 node, `meta.node_count = 150`, `meta.total_nodes = 200`, `meta.truncated = true`, `meta.url`/`meta.include_iframes` phản ánh tham số, `meta.fixture_meta` được chuyển tiếp, và gọi lại cùng tham số cho cùng nội dung. (trace: `crates/qa-runner-mcp/tests/tools_list.rs::snapshot_fixture_backend_returns_a_capped_content_dict`)
- AC-4 (Must, unhappy — invalid input / unconfigured): Given gọi thiếu `url`, when `tools/call` `snapshot`, then trả lỗi JSON-RPC `-32602`; given không cấu hình backend, when gọi với `url` hợp lệ, then `result.is_error = true` với nội dung chứa "not configured"; cả hai trường hợp server vẫn trả lời `initialize` sau đó. (trace: `::snapshot_without_url_is_invalid_params`, `::snapshot_without_a_backend_is_a_typed_tool_error`)
- AC-5 (Must, unhappy — permission boundary): Given `QA_SNAPSHOT_FIXTURE` trỏ tới tệp nằm ngoài `QA_SNAPSHOT_ROOT` (kể cả qua symlink), when gọi `snapshot`, then lời gọi bị từ chối (tool error) và nội dung tệp ngoài root không bao giờ được trả về. (trace: `::snapshot_fixture_outside_its_root_is_refused`)
- AC-6 (Must): Given client Python, when `McpRunnerClient.snapshot(url)` với `url` rỗng/toàn khoảng trắng, then ném `ValueError` trước khi gửi đi; when `url` hợp lệ, then gửi đúng `{"url", "include_iframes"}` tới tool `snapshot`, trả `content` là dict `{nodes, meta}`, và một `is_error` từ server nổi lên thành `McpToolError` — không trả HTML thô. (trace: `[derived: chưa có test riêng cho client — hành vi tại services/agent-orchestrator/app/browser/playwright_binding.py:236-248, docstring M-006/F-020]`)

## In Scope

- Tool `snapshot` trong contract chung: schema entry (description, `input_schema` với `url` bắt buộc, `include_iframes` optional mặc định false), hằng `TOOL_SNAPSHOT` + `ALL_TOOL_NAMES` (7 phần tử) ở `qa-core-py`.
- Cài đặt phía `qa-runner-mcp`: validate tham số, `tools/list` publish entry, dispatch `tools/call`, backend `fixture` (đọc JSON a11y từ tệp), cắt 150 node, dựng `meta`, tool error có kiểu, không chết server.
- Hàng rào an toàn: mọi fixture phải nằm trong `QA_SNAPSHOT_ROOT` (sau canonicalize); chưa cấu hình backend là lỗi tường minh.
- Client Python `McpRunnerClient.snapshot()` trong `app/browser/playwright_binding.py`: validate `url`, gọi qua seam stdio, trả dict rút gọn / ném `McpToolError`.

## Out of Scope

- Backend trình duyệt thật (Playwright/CDP chụp a11y tree từ trang sống) — P0 chỉ có backend `fixture`; backend thật thuộc M-006/M-010.
- Cắt cây theo giá trị (ưu tiên node tương tác theo viewport/visibility): cắt hiện tại là 150 node đầu theo thứ tự nguồn.
- Ghi evidence/artifact của snapshot ra `~/.ai-qa-test-studio/evidence` — tool chỉ trả nội dung trong `result.content`.
- Thay đổi 6 tool còn lại của contract (run_tests, collect_evidence, list_files, read_file, preview_diff, apply_patch) — `snapshot` chỉ additive.
- Bảo đảm tương thích ngược với client cũ không biết `snapshot`: client cũ bỏ qua entry lạ; contract không tạo version mới.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Agent runtime Python (`McpRunnerClient`) | client | Quyền gọi `snapshot`; chỉ nhận dict đã rút gọn, `url` rỗng bị chặn tại client. |
| `qa-runner-mcp` server | system | Quyền đọc tệp fixture **chỉ trong** `QA_SNAPSHOT_ROOT`; từ chối mọi đường dẫn ngoài root. |
| Người vận hành | operator | Đặt `QA_SNAPSHOT_BACKEND`, `QA_SNAPSHOT_ROOT`, `QA_SNAPSHOT_FIXTURE` khi khởi động server; không cấu hình → tool error, không phải fallback ngầm. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `SnapshotRequest` | `url` (string, required, non-blank), `include_iframes` (boolean, default false). |
| `SnapshotContent` | `{"nodes": [node…≤150], "meta": {...}}` — kết quả trong `result.content`. |
| `SnapshotMeta` | `url`, `include_iframes`, `node_count`, `total_nodes`, `truncated`, `fixture_meta` (passthrough từ fixture). |
| `ToolDescriptor` (schema) | `name`, `description`, `input_schema {type: object, properties, required}`; 7 phần tử trong `ipc.schema.json`. |
| `McpToolError` (client) | Lỗi tool có kiểu ở phía Python khi server trả `is_error = true`; mang `tool` và message. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | `snapshot` là tool thứ 7 additive: `ALL_TOOL_NAMES` và schema phải luôn khớp tuyệt đối; thêm/bớt tool phải sửa schema trước, hằng số theo sau. | contract | `crates/qa-core-py/src/lib.rs:20-42`, `contract_shape.rs` |
| BR-2 | Mỗi lần gọi trả tối đa 150 node; vượt thì cắt và đặt `truncated = true`, vẫn báo `total_nodes` thật để caller biết đã mất mát. | snapshot | `crates/qa-runner-mcp/src/main.rs:443` |
| BR-3 | Thiếu `url` (hoặc rỗng) là lỗi tham số `-32602`; lỗi cấu hình backend là `result.is_error` — không trường hợp nào làm server thoát. | tools/call | `tools_list.rs::snapshot_without_url_is_invalid_params`, `::snapshot_without_a_backend_is_a_typed_tool_error` |
| BR-4 | Đường dẫn fixture được canonicalize và phải nằm dưới `QA_SNAPSHOT_ROOT`; ngoài root bị từ chối. | fixture backend | `tools_list.rs::snapshot_fixture_outside_its_root_is_refused` |
| BR-5 | Raw HTML không bao giờ đi qua seam LLM: tool chỉ trả cây a11y đã rút gọn (ADR-003). | snapshot, client | `playwright_binding.py:236-243` |

## Testing Strategy

(populated by qa stage)
