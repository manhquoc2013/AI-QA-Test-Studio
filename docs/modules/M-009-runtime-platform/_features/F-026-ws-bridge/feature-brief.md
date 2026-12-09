---
id: F-026
name: WS/HTTP Bridge
slug: ws-bridge
module-id: M-009
status: implemented
classification: local
priority: medium
created: 2026-12-08T11:45:09Z
last-updated: 2026-12-09T01:47:45Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/api/__init__.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/api/events.py
  - services/agent-orchestrator/pyproject.toml
  - services/agent-orchestrator/tests/test/api/test_ws_bridge.py
  - services/agent-orchestrator/tests/test/api/test_f026_hardening.py
  - services/agent-orchestrator/tests/test/api/test_f026_oracle_gaps.py
---
# Feature: WS/HTTP Bridge

## Description

Một tiến trình FastAPI (`services/agent-orchestrator/app/api/server.py`) phục vụ đúng hai endpoint trên loopback: `GET /healthz` trả 200 + JSON `{status, service, schema_version}` để UI kiểm tra service còn sống, và `WS /ws` để mỗi cửa sổ desktop UI nhận lại mọi sự kiện mà `EventBus` phát ra. `EventBus` (`app/api/events.py`) giữ một tập tên sự kiện đóng gồm 7 tên khớp `WS_EVENT_NAMES` trong `apps/desktop-ui/src/types/sop.ts`; envelope gửi đi luôn là `{"event": <name>, "payload": {...}}`. Khi biến môi trường `QA_ORCH_TOKEN` được đặt, client phải trình token qua query `?token=` hoặc frame JSON đầu tiên `{"token": "..."}`; thiếu hoặc sai thì socket bị đóng với mã 1008 trước khi kịp subscribe. `create_app()` không tự bind; chỉ `run()` chọn host/port.

## Business Intent

Desktop UI cần một kênh đẩy sự kiện thời gian thực (`session.started`, `agent.status`, `sop.updated`, `test.progress`, `session.completed`, `session.error`…) thay vì polling cơ sở dữ liệu, để người dùng thấy tiến trình agent ngay khi nó xảy ra. Đồng thời, một tên sự kiện gõ sai hoặc một sự kiện phát vào socket đã chết phải bị chặn/ nuốt ngay tại chỗ phát, thay vì trở thành "sự kiện chết" phía UI hoặc làm sập orchestrator.

## Flow Summary

UI mở `ws://127.0.0.1:8765/ws` (kèm `?token=` nếu server có token) → server xác thực token (hoặc đóng 1008 và không đăng ký subscriber) → socket được đăng ký thành một `Subscription` với `EventBus` → orchestrator/agent runtime gọi `publish(name, payload)` → `EventBus` kiểm tra `name` thuộc 7 tên hợp lệ, đóng envelope và gửi tới mọi socket đã đăng ký qua `call_soon_threadsafe`, trả về số client đã nhận → khi socket hoặc event loop đóng, subscription bị bỏ; lần publish sau bỏ qua nó thay vì ném lỗi vào publisher.

## Acceptance Criteria

- AC-1 (Must): Given app dựng bằng `create_app()`, when gọi `GET /healthz`, then trả 200 với JSON có `status="ok"`, `service="agent-orchestrator"` và `schema_version` bằng `SCHEMA_VERSION` của migrations. (trace: `tests/api/test_ws_bridge.py::test_healthz_is_200_json`, `app/api/server.py:97`)
- AC-2 (Must): Given một socket đã kết nối, when `EventBus.publish(name, payload)` với `name` hợp lệ, then client nhận đúng một envelope `{"event": name, "payload": payload}` và `publish` trả về số client nhận được ≥ 1. (trace: `tests/api/test_ws_bridge.py::test_websocket_receives_a_published_event`)
- AC-3 (Must): Given cả 7 tên sự kiện, when lần lượt publish rồi đọc frame, then mọi tên round-trip nguyên vẹn và tập tên của `EventBus` bằng đúng tuple `WS_EVENT_NAMES` trong `apps/desktop-ui/src/types/sop.ts`. (trace: `tests/api/test_ws_bridge.py::test_all_seven_event_names_round_trip`, `::test_event_names_match_the_desktop_contract`)
- AC-4 (Must, unhappy — invalid input): Given một tên không nằm trong 7 tên hợp lệ, when `publish` được gọi, then ném `ValueError`/`UnknownEventError` và không subscriber nào nhận frame. (trace: `tests/api/test_ws_bridge.py::test_unknown_event_name_is_refused`)
- AC-5 (Must, unhappy — unauthorized): Given `QA_ORCH_TOKEN` (hoặc tham số `token=`) đã đặt, when client kết nối mà không gửi token / gửi token sai, then socket bị đóng với mã 1008 và `subscriber_count` vẫn là 0; when client gửi đúng token qua `?token=` hoặc frame `{"token": ...}` đầu tiên, then nhận được sự kiện như AC-2. (trace: `tests/api/test_ws_bridge.py::test_missing_token_closes_with_1008`, `::test_wrong_token_message_closes_with_1008`, `::test_query_param_token_is_accepted_and_delivers`, `::test_token_from_environment_is_honoured`)
- AC-6 (Must, boundary): Given không truyền đường dẫn DB, when hỏi `default_db_path()`, then kết quả là một đường dẫn **file** (`~/.ai-qa-test-studio/studio.db`), không bao giờ là `:memory:`, và `QA_DB_PATH` ghi đè được giá trị này. (trace: `tests/api/test_ws_bridge.py::test_default_db_path_is_a_file_not_memory`, `app/api/server.py:43`)

## In Scope

- `GET /healthz` (liveness) và `WS /ws` (một socket mỗi cửa sổ UI).
- `EventBus`: `subscribe`/`unsubscribe`/`publish`/`subscriber_count`, envelope `{event, payload}`, publish đồng bộ và thread-safe (gọi từ thread orchestrator vào event loop của server).
- Tập tên sự kiện đóng 7 tên khớp `WS_EVENT_NAMES` của desktop UI.
- Gate token tuỳ chọn qua `QA_ORCH_TOKEN` (query param hoặc frame đầu tiên), timeout frame đầu `DEFAULT_AUTH_TIMEOUT = 5.0s`, đóng 1008 khi sai.
- Cấu hình mặc định: bind `127.0.0.1`, port `8765` (ghi đè `QA_ORCH_PORT`), DB file mặc định `~/.ai-qa-test-studio/studio.db` (ghi đè `QA_DB_PATH`).

## Out of Scope

- Bind ra LAN/internet, TLS, reverse proxy, CORS — service chỉ dành cho cùng máy với UI.
- Xác thực nhiều người dùng, phân quyền theo vai trò, refresh token — chỉ một token tĩnh dùng chung.
- Giao thức reconnect/backfill (client phải tự kết nối lại; server không giữ lịch sử sự kiện để phát bù).
- Nội dung nghiệp vụ của từng sự kiện (schema payload của `sop.updated`, `test.progress`…) — thuộc F-028 và các module agent.
- Endpoint REST cho project/case (chỉ `/healthz` và `/ws` được giao ở P0).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Cửa sổ desktop UI (`WS /ws` client) | client | Chỉ đọc: nhận envelope sự kiện. Khi server đặt `QA_ORCH_TOKEN`, phải trình token qua `?token=` hoặc frame `{"token": ...}`; sai → close 1008. |
| Orchestrator / agent runtime (in-process) | system | Quyền phát: chỉ được `publish` với 1 trong 7 tên hợp lệ; gọi từ thread khác được. |
| Người vận hành (dev/ops khởi động service) | operator | Đặt `QA_ORCH_TOKEN`, `QA_ORCH_PORT`, `QA_DB_PATH`; chọn host/port qua `run()`. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `WsEnvelope` | `{"event": <1 trong 7 tên>, "payload": object}` — đơn vị duy nhất gửi qua socket. |
| `Subscription` | Cặp `(event loop, asyncio.Queue)` của một socket; bị bỏ khi socket/loop đóng. |
| `EventBus` | Tập 7 tên hợp lệ + danh sách subscription; `publish` trả số client đã nhận, `subscriber_count` đọc được. |
| `HealthResponse` | `{status: "ok", service: "agent-orchestrator", schema_version: int}`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Tên sự kiện là tập đóng 7 tên, khớp từng chữ với `WS_EVENT_NAMES` (`apps/desktop-ui/src/types/sop.ts`); tên khác bị từ chối tại `publish`. | EventBus.publish | `app/api/events.py:1-6`, `tests/api/test_ws_bridge.py` |
| BR-2 | `publish` không bao giờ ném lỗi vì client đã chết: loop đã đóng thì bỏ subscription và tiếp tục phát cho client còn lại. | EventBus.publish | `app/api/events.py:96-108` |
| BR-3 | Service chỉ bind loopback `127.0.0.1` (port mặc định 8765, ghi đè `QA_ORCH_PORT`); `create_app()` không tự bind. | server.run | `app/api/server.py:33-38, 169-175` |
| BR-4 | Khi `QA_ORCH_TOKEN` được đặt, chưa xác thực thì socket không được subscribe; client có `DEFAULT_AUTH_TIMEOUT` (5s) để gửi frame đầu, quá hạn cũng bị đóng. | WS /ws | `app/api/server.py:10-41` |
| BR-5 | `:memory:` không phải mặc định: DB mặc định là file để project/checkpoint sống qua lần khởi động lại. | `default_db_path()` | `app/api/server.py:43-51`, `app/main.py:1-8` |

## Testing Strategy

(populated by qa stage)
