---
id: F-030
name: Playwright MCP Adapter
slug: playwright-mcp-adapter
module-id: M-010
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:04:49Z
last-updated: 2026-12-09T03:23:07Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/browser/mcp_binding.py
  - services/agent-orchestrator/tests/test/test_mcp_binding.py
  - services/agent-orchestrator/tests/browser/test_mcp_binding_adapter.py
---
# Feature: Playwright MCP Adapter

## Description

`app/browser/mcp_binding.py` là cửa vào trình duyệt duy nhất của M-010: nó ánh xạ năm năng lực `navigate`, `click`, `type`, `snapshot`, `network` sang tool JSON-RPC 2.0 của `@playwright/mcp` qua stdio, rồi chuẩn hoá kết quả thành dict thuần cho tầng explorer (F-031..F-034). Adapter dùng lại `McpRunnerClient` đang có trong `playwright_binding.py` thay vì mở trình duyệt bằng API Playwright trực tiếp, và giữ nguyên hợp đồng `BrowserBackend.snapshot(url, include_iframes) -> {"nodes", "truncated"}` at `playwright_binding.py:90` để `BrowserCoderAgent` của M-006 không bị vỡ khi hai module dùng chung binding. Mọi lời gọi đều có ngưỡng thời gian, retry có giới hạn và khởi động lại subprocess một lần; không có đường nào đưa HTML thô (`outerHTML`) tới LLM (ADR-003).

## Business Intent

Phân tích trang (crawl, element, API, flow) chỉ cần một cửa vào trình duyệt và một cách xử lý lỗi duy nhất. Gom về một adapter cho phép thay backend — MCP thật khi có Playwright, fixture server cục bộ trong CI — mà không sửa crawler, đồng thời giữ bất biến zero-leak: model chỉ thấy văn bản a11y đã rút gọn (ADR-003, KB-006). Cổng của P1 chỉ đo được khi chính adapter không treo, không nuốt lỗi và không làm sập crawl.

## Flow Summary

Main: explorer gọi `navigate(url)` → `tools/call` JSON-RPC 2.0 tới `@playwright/mcp` (stdio) → tool result → chuẩn hoá `{ok, payload, attempts}`; `snapshot` trả đúng `{"nodes", "truncated"}`; `network` trả danh sách `NetworkEntry` cho F-033. Alternate: lỗi tạm thời (timeout, socket đóng, subprocess exit) → retry tối đa `max_retries` (mặc định 2) với backoff ngắn; subprocess chết → khởi động lại đúng một lần rồi thử lại. Error: hết lượt retry → `McpCallTimeout` kèm số lần thử; không khởi động lại được → `McpUnavailable`; cả hai là lỗi typed, không lộ traceback và không treo tiến trình crawl.

## Acceptance Criteria

- AC-1 (Must): Given fixture server cục bộ phục vụ 20 trang, when adapter gọi `navigate`, `click`, `type`, `snapshot`, `network`, then cả năm năng lực trả kết quả đúng kiểu đã khai báo và `snapshot` trả đúng hai khoá `nodes` + `truncated` theo hợp đồng `BrowserBackend.snapshot(url, include_iframes)` at `playwright_binding.py:90`. Nguồn: plan §2 P1 F-030 "Ánh xạ navigate/click/type/snapshot/network".
- AC-2 (Must): Given một tool call vượt `timeout_ms` (mặc định 5000), when hết thời gian, then adapter raise `McpCallTimeout` sau đúng ngưỡng, đã thử tối đa 2 lần retry và trả kèm số lần thử. Nguồn: "timeout + retry" [derived: ngưỡng 5000 ms và 2 lần retry do BA đặt, designer chốt lại].
- AC-3 (Must): Given một trang fixture có DOM lớn (> 2000 node), when `snapshot` chạy và kết quả đi vào đường LLM, then payload chỉ chứa node a11y đã rút gọn (`ref`, `role`, `name`, `value`, `depth`) và không chứa chuỗi `outerHTML`, `<html` hay `<div`. Nguồn: "không HTML thô vào LLM"; ADR-003.
- AC-4 (Must): Given MCP subprocess đã chết giữa hai lời gọi, when adapter gọi tiếp, then nó khởi động lại subprocess đúng một lần và trả kết quả; nếu lần hai vẫn chết thì trả `McpUnavailable` typed, không treo và không lộ traceback. Nguồn: [derived: mặt thất bại của "timeout + retry"; crawl phải đi tiếp].
- AC-5 (Must): Given fixture server tắt (port đóng), when `navigate` được gọi, then lỗi là `McpUnavailable` trong ≤ `timeout_ms` và lời gọi crawl của F-031 vẫn kết thúc được thay vì sập. Nguồn: negative control P1 "trang lỗi 500 vẫn vào inventory ở trạng thái `error` (không biến mất, không làm sập crawl)" [derived: áp cùng nguyên tắc cho seam mất kết nối].

## In Scope

- `app/browser/mcp_binding.py`: ánh xạ 5 năng lực, chuẩn hoá kết quả, timeout, retry, restart subprocess một lần, lỗi typed.
- Giữ hợp đồng `snapshot(url, include_iframes) -> {"nodes", "truncated"}` của `playwright_binding.py` (M-006 phụ thuộc).
- Fixture server cục bộ + stub JSON-RPC cùng hợp đồng để test không cần Playwright thật.

## Out of Scope

- Logic crawl, element model, API capture, flow graph — F-031..F-034 (chỉ tiêu thụ adapter).
- Thay đổi IPC contract hay thêm/bớt tool của qa-runner-mcp (chỉ additive, M-005 sở hữu `ipc.schema.json`).
- Vision fallback và đăng nhập/captcha ngoài session "record once" — xem open decision OD-1 của module.
- Mọi bề mặt UI; single local user, không auth/RBAC (Q-04).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Explorer orchestration (F-031..F-034) | caller | Gọi 5 năng lực qua adapter, không tự spawn Playwright |
| `@playwright/mcp` | provider | Cung cấp tool JSON-RPC 2.0 qua stdio |
| `BrowserCoderAgent` (M-006) | consumer | Giữ nguyên hợp đồng `snapshot` hai khoá, không bị đổi hành vi |
| LLM | consumer | Chỉ nhận văn bản a11y rút gọn (ADR-003) |
| QA/CI | verifier | Chạy test integration với fixture server, không skip |

## Entities

- `BrowserCall {op, url, target_ref, args, timeout_ms, attempts}` — một lời gọi đã chuẩn hoá.
- `Snapshot {nodes[], truncated}` — hợp đồng giữ nguyên từ M-006.
- `NetworkEntry {method, url, status, resource_type, started_at}` — đầu vào của F-033.
- Lỗi typed: `McpCallTimeout`, `McpUnavailable`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-030-BR-1 | Không bao giờ đưa HTML/DOM thô cho LLM; chỉ node a11y rút gọn | mọi đường ra của adapter | ADR-003; plan §2 P1 F-030 |
| F-030-BR-2 | `snapshot(url, include_iframes)` trả đúng `{"nodes","truncated"}`, không thêm/bớt khoá | adapter | `playwright_binding.py:90` |
| F-030-BR-3 | IPC chỉ additive: không xoá/đổi tên tool đang có | adapter, qa-runner-mcp | plan §2 nguyên tắc chung |
| F-030-BR-4 | Mọi lời gọi bị chặn bởi timeout và retry có giới hạn; không retry vô hạn | adapter | plan §2 P1 F-030 |
| F-030-BR-5 | `SecretMasker` chạy trước mọi lời gọi LLM trên văn bản snapshot | adapter → LLM path | KB-006 / ADR-006 |

## Testing Strategy

Cổng: `python -m pytest services/agent-orchestrator/tests/browser/test_mcp_binding_adapter.py -q` — integration với fixture server cục bộ trên 127.0.0.1 và stub JSON-RPC cùng hợp đồng `@playwright/mcp`. Negative control: tắt fixture server → AC-5 phải fail; trang DOM lớn → AC-3 phải fail nếu lọt HTML; subprocess bị kill → AC-4 phải fail nếu adapter không restart. 0 `pytest.skip`: thiếu browser là lý do thay fixture server, không phải lý do skip — một test bị skip làm cổng đỏ. Đề xuất của BA; QA wave 1 chốt.
