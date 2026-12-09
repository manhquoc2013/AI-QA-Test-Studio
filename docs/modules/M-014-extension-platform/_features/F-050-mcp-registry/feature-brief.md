---
id: F-050
name: MCP Registry
slug: mcp-registry
module-id: M-014
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:46Z
last-updated: 2026-12-09T12:53:35Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/extensions/manifest.py
  - services/agent-orchestrator/app/extensions/loader.py
  - services/agent-orchestrator/app/extensions/mcp/__init__.py
  - services/agent-orchestrator/app/extensions/mcp/registry.py
  - services/agent-orchestrator/app/extensions/mcp/process.py
  - services/agent-orchestrator/app/extensions/mcp/client.py
  - services/agent-orchestrator/app/extensions/mcp_registry.py
  - services/agent-orchestrator/app/extensions/builtin/mcp/local-fixture.json
  - services/agent-orchestrator/tests/test/test_ext_manifest.py
  - services/agent-orchestrator/tests/test/test_ext_loader.py
  - services/agent-orchestrator/tests/test/test_ext_mcp_registry.py
---
# Feature: MCP Registry

## Description

F-050 là registry khai báo cho các MCP server của extension platform: manifest ở `.qa/extensions/<level>/mcp/` mô tả `server_id`, lệnh khởi động (`command`, `args`), biến môi trường được phép truyền và probe health; registry nạp theo thứ tự builtin < workspace < project, cùng `server_id` thì cấp cao hơn thắng. Registry khởi động các server đã khai **đồng thời** (không chờ tuần tự từng server), kiểm tra sức khoẻ định kỳ, và tự khởi động lại server chết với số lần thử có hạn và backoff — hết hạn mức thì server chuyển `failed` và bị loại khỏi danh sách công cụ (fail closed) trong khi các server còn lại vẫn phục vụ. Khi registry dừng, toàn bộ cây tiến trình con bị kết thúc — không sót tiến trình mồ côi. F-050 chỉ quản vòng đời tiến trình và trạng thái. F-051 chỉ cưỡng chế quyền fs/network cho mã extension chạy **in-process** (rule, skill); nó không với tới tiến trình con, nên một MCP server được spawn là mã cục bộ do operator tin cậy, chạy bằng quyền OS của operator, và chỉ được khởi động khi operator bật opt-in qua `.qa/extensions/enabled-mcp.json` (ADR-012; residual R8 của threat model).

## Business Intent

Skill và rule chỉ có nghĩa khi công cụ chúng cần thực sự sống. Một registry chạy tuần tự làm mỗi lần mở dự án cộng dồn độ trễ theo số server, và một server chết mà không ai khởi động lại thì lượt chạy test thất bại giữa đường với lý do khó hiểu. F-050 biến "có công cụ để dùng" thành trạng thái đo được: khởi động song song, health nhìn thấy được, restart tự động có trần, và dừng thì sạch — để lỗi hạ tầng hiện ra như một trạng thái, không phải như một lần crash.

## Flow Summary

Đọc manifest `mcp` ba cấp → validate schema (thiếu `server_id`/`command` ⇒ `rejected` + audit cho mọi cấp) → resolve theo `server_id`, cấp cao ghi đè cấp thấp (audit) → khởi động các server hợp lệ song song: spawn tiến trình với env đã lọc, đăng ký với supervisor → probe health theo chu kỳ; 2 lần liên tiếp thất bại ⇒ đánh dấu `unhealthy` → khởi động lại với backoff, đếm số lần; vượt trần ⇒ `failed`, gỡ công cụ khỏi danh sách trả cho caller, server khác không bị ảnh hưởng → registry expose `list_servers()` (id, status, số lần restart, health cuối) → khi stop/đóng ứng dụng, gửi tín hiệu dừng và thu hồi toàn bộ tiến trình con.

## Acceptance Criteria

- AC-F050-1 (Must): Given manifest khai 2 MCP server hợp lệ ở cấp project, when registry start, then cả 2 tiến trình được spawn và cùng ở trạng thái `healthy` trong cửa sổ probe đầu tiên, `list_servers()` trả 2/2 `healthy`, và hai khoảng sống của chúng chồng lấn nhau (cả hai còn sống tại cùng một thời điểm) chứng minh khởi động song song chứ không tuần tự. (nguồn: "MCP registry runs 2 servers concurrently with health/restart")
- AC-F050-2 (Must): Given một server đang healthy bị giết từ bên ngoài, when qua 2 chu kỳ probe liên tiếp, then server đó chuyển `unhealthy`/`restarting` trong `list_servers()`, registry không ném lỗi, và server còn lại vẫn `healthy` với công cụ vẫn liệt kê được. (nguồn: "MCP registry runs 2 servers concurrently with health/restart")
- AC-F050-3 (Must): Given một server chết lặp lại, when số lần khởi động lại vượt trần đã khai, then registry dừng thử, đánh dấu server `failed`, gỡ công cụ của nó khỏi danh sách trả caller (fail closed), tổng số lần spawn không vượt trần, và mỗi lần restart/failed có đúng một audit row. (nguồn: "MCP registry runs 2 servers concurrently with health/restart")
- AC-F050-4 (Must, unhappy — shutdown/orphan): Given registry đang chạy 2 server, when stop registry (hoặc đóng app), then cả hai tiến trình con đã thoát (không còn PID sống), `list_servers()` trả rỗng hoặc trạng thái `stopped`, và lần start kế tiếp khởi động sạch không đụng tiến trình cũ. (nguồn: `docs/MODULE_PLAN.md` §3 dòng 79 + §12 "không tiến trình con mồ côi"; "không sót tiến trình con khi Stop/đóng app")
- AC-F050-5 (Must, boundary — duplicate id): Given `server_id=S` khai ở cả workspace và project, when resolve rồi start, then chỉ đúng một tiến trình cho `S` được spawn (bản project), bản workspace ghi nhận `shadowed` + một audit row, và registry không spawn trùng; nếu hai server khác id cùng phơi một tên công cụ thì registry báo xung đột tên và chỉ cho gọi qua tên đã định danh theo `server_id`. [derived: điều kiện nghiệm thu chỉ nói "2 server concurrently with health/restart"; trùng id và trùng tên công cụ là hệ quả bắt buộc của thứ tự nạp cấp module]

## In Scope

- Manifest `mcp` ba cấp, schema (`server_id`, `command`, `args`, `env` allowlist, `health` probe, `max_restarts`, `backoff`), `rejected`.
- Resolve/ghi đè theo `server_id` + audit; spawn song song; supervisor vòng đời tiến trình.
- Health check định kỳ, trạng thái `starting`/`healthy`/`unhealthy`/`restarting`/`failed`/`stopped`.
- Restart có trần + backoff, gỡ công cụ khi `failed`; stop thu hồi cả cây tiến trình.
- `list_servers()` cho F-049 kiểm `requires.mcp`.

## Out of Scope

- Cưỡng chế quyền fs/network lên **tiến trình con** MCP: guard của F-051 chạy in-process nên không ràng buộc được process đã spawn — server con là mã cục bộ operator tin cậy, không sandbox, rủi ro tồn dư R8 (ADR-012). Bảng audit append-only và ghi audit thuộc F-051.
- Nội dung công cụ của từng MCP server (việc của M-005/M-006 và crate `qa-*`), giao thức MCP chi tiết.
- Giao diện quản lý server (thuộc M-007); cài đặt server từ registry từ xa.
- Thay đổi `crates/qa-supervisor` (M-005) — F-050 tiêu thụ hợp đồng supervisor hiện có.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Extension author | writer | Khai manifest `mcp` dưới `.qa/extensions/<level>/mcp/`; không tự đặt quyền fs/network ngoài khai báo. |
| MCP Registry (in-process) | writer | Spawn/stop tiến trình con, ghi audit qua F-051; không được nới trần restart. |
| Skill Registry (F-049) | reader | Đọc trạng thái server để kiểm `requires.mcp`. |
| Operator | reader / controller | Start/stop registry, xem `list_servers()` và lịch sử restart. |
| Supervisor (`qa-supervisor`, M-005) | dependency | Giữ hợp đồng vòng đời tiến trình; F-050 không thay đổi nó. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `McpServerManifest` | `server_id`, `command`, `args`, `env` (allowlist key), `health` (probe + interval), `max_restarts`, `backoff_ms`, `source` (cấp + path). |
| `McpServer` | Manifest đã resolve + `effective_level`, `pid`, `status`, `restart_count`, `last_health_at`. |
| `McpServerStatus` | Enum đóng `starting`/`healthy`/`unhealthy`/`restarting`/`failed`/`stopped`. |
| `McpRegistryState` | `servers: dict[server_id, McpServer]`, `list_servers()`, `tool_owner(tool_name)`. |
| `ToolNameConflict` | `tool_name`, `owner_ids[]`; chỉ để báo, không tự đổi tên ngoài quy ước `server_id.tool`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F050-1 | Khởi động song song là yêu cầu hợp đồng: N server không được cộng dồn thời gian khởi động tuần tự. | start | "MCP registry runs 2 servers concurrently" |
| BR-F050-2 | Restart có trần: vượt `max_restarts` ⇒ `failed` + gỡ công cụ (fail closed); không vòng lặp spawn vô hạn. | supervision | "with health/restart"; AC-F050-3 |
| BR-F050-3 | Stop luôn thu hồi cây tiến trình con; không tiến trình mồ côi sau Stop/đóng app. | shutdown | `docs/MODULE_PLAN.md` §3 dòng 79; §12 checklist vận hành |
| BR-F050-4 | Thứ tự nạp builtin < workspace < project áp cho `server_id`: cấp cao thắng, có audit, chỉ một tiến trình cho một id. | resolve | module-brief; AC-F048-1 |
| BR-F050-5 | Manifest sai schema bị loại ở biên nạp; `list_servers()` không bao giờ trả một server ở trạng thái mơ hồ — trạng thái chỉ thuộc enum đóng. | load | "a plugin with invalid schema is rejected BEFORE entering the pipeline (runtime never crashes)" |

## Testing Strategy

(populated by qa stage)
