---
id: F-080
name: Context Compression
slug: context-compression
module-id: M-023
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:08Z
last-updated: 2026-12-19T03:32:00Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/agents/context_compression.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_context_compression.py
  - services/agent-orchestrator/tests/test/test_compression_zero_leak.py
---
# Feature: Context Compression

## Description

F-080 là lớp nén context chạy trong pre-call hook của `AgentRuntime.run_step` (`services/agent-orchestrator/app/agents/runtime.py:652-763`), **sau `SecretMasker` và trước cổng budget/adapter** theo thứ tự bắt buộc **mask → compress → budget**. Một module nén mới đặt trong `app/agents/` áp dụng các phép biến đổi lossless kèm marker khôi phục cho phần prompt đã mask, chỉ bật khi settings key `context_compression.mode` = `lossless` (enum `off|lossless`, mặc định `off`, đăng ký qua `create_app(settings_keys=...)` trong `app/api/server.py`). Mỗi lượt ghi metrics `tokens_before`/`tokens_after`/`tokens_saved`; `mode=off` cho delta 0; placeholder `[REDACTED_*]` không bao giờ bị sửa và đầu ra phải qua leak-scan. Không ML/vector DB, không bảng/migration mới, không đổi M-017.

## Business Intent

LLM là nút chi phí lớn nhất của runtime agent (KB-113/Headroom): log/JSON lặp trong prompt (kết quả tool, log chạy, snapshot JSON) đẩy token lên cao mà phần lặp lại không thêm thông tin. Nén lossless giảm ≥20% token trên fixture log/JSON lặp ≥10k token trong khi vẫn khôi phục đúng văn bản đã mask gốc (round-trip = gốc), giữ nguyên placeholder che secret và không bao giờ làm fail một step (nén lỗi ⇒ gửi nguyên bản). Mặc định tắt (`mode=off`) để không thay đổi hành vi hiện có cho tới khi người dùng opt-in, và không đụng chính sách reasoning M-017.

## Flow Summary

Mỗi attempt của `AgentRuntime.run_step`: (1) `mask(system)`/`mask(user)` như hiện tại (lượt retry dựng `prompt_user = mask(masked_user + _retry_suffix(errors))`); (2) đọc `context_compression.mode` — `off`, key chưa set hoặc catalog app không khai báo key ⇒ bỏ qua, text giữ nguyên byte-for-byte (delta 0); `lossless` ⇒ gọi compressor trên system/user đã mask để thay vùng lặp bằng marker khôi phục, giữ nguyên mọi `[REDACTED_*]`; (3) tính `tokens_before`/`tokens_after`/`tokens_saved` bằng `estimate_tokens` và ghi metrics/trace của attempt; (4) cổng budget và `attempt_charge` dùng text sau nén; (5) adapter nhận text sau nén. Nếu compressor ném lỗi (hoặc kết quả không đạt kiểm tra an toàn placeholder/round-trip) ⇒ gửi nguyên bản đã mask, ghi trace `compression.failed`, `tokens_charged` = baseline. `mode=off` không tạo delta ở bất kỳ đâu.

## Acceptance Criteria

- F-080-AC-1 (Must): Given `context_compression.mode` = `off` (giá trị mặc định), hoặc key chưa được set, hoặc app không khai báo key này trong catalog, when `AgentRuntime.run_step` chạy một step bất kỳ (kể cả retry), then system/user gửi adapter giống hệt byte-for-byte text đã mask của luồng hiện tại, và metrics nén báo `tokens_before == tokens_after`, `tokens_saved = 0` (delta = 0). [nguồn: "context_compression.mode enum off|lossless default off"; "mode=off => zero delta"; "fixture log/JSON lặp ≥10k token: lossless giảm ≥20% token; `mode=off` delta = 0" — phụ lục §D F-080(1), §F]
- F-080-AC-2 (Must): Given `context_compression.mode=lossless` và fixture log/JSON lặp có tổng ≥10.000 token theo `estimate_tokens` (`tokens_before`), when pre-call hook nén prompt đã mask trước cổng budget, then `tokens_after ≤ 0,80 × tokens_before` (giảm ≥20%), `tokens_saved = tokens_before − tokens_after > 0`, và metrics của bước mang đủ ba số `tokens_before`/`tokens_after`/`tokens_saved`. [nguồn: "fixture log/JSON lặp ≥10k token: lossless giảm ≥20% token" — phụ lục §D F-080(1); "Metrics tokens_before/after/saved"]
- F-080-AC-3 (Must): Given `mode=lossless` và một prompt bất kỳ, when nén rồi khôi phục bằng marker của module nén, then văn bản khôi phục bằng đúng văn bản đã mask gốc từng byte (`restore(compress(masked)) == masked`) — biến đổi là lossless; marker khôi phục tự mô tả ranh giới vùng lặp; hai lần chạy trên cùng input cho kết quả giống hệt (tất định). [nguồn: "Lossless transforms + restore markers"; "round-trip = gốc" — phụ lục §D F-080(2)]
- F-080-AC-4 (Must): Given prompt đầu vào sau `SecretMasker` chứa các placeholder `[REDACTED_*]` (đủ 5 loại: API_KEY, JWT, PASSWORD, CONN_STR, PRIVATE_KEY), when nén ở `mode=lossless`, then mọi placeholder giữ nguyên byte-for-byte với số đếm trước = sau cho từng loại, và leak-scan trên đầu ra nén (cùng bộ secret gốc + pattern của `SecretMasker`) cho 0 secret raw — secret gốc không bao giờ xuất hiện trong prompt gửi LLM. [nguồn: "Never alter `[REDACTED_*]` placeholders; secret leak-scan required"; "sau nén không còn secret raw, đếm placeholder đúng" — phụ lục §D F-080(2); ADR-006/KB-006]
- F-080-AC-5 (Must): Given compressor ném exception ở bất kỳ bước nào (hoặc kết quả nén làm sai số đếm placeholder / round-trip không bằng gốc), when `mode=lossless` và pre-call hook chạy, then step không FAILED vì nén: adapter nhận nguyên bản đã mask, trace ghi event `compression.failed`, và `tokens_charged` của bước bằng baseline (charge tính trên văn bản đã mask chưa nén). [nguồn: "compressor lỗi → gửi nguyên bản, trace `compression.failed`, `tokens_charged` = baseline" — phụ lục §D F-080(3)]
- F-080-AC-6 (Must): Given một step có prompt lặp và `mode=lossless`, when `run_step` thực thi, then thứ tự quan sát được là **mask → compress → budget**: compressor chỉ nhận text đã mask (không bao giờ thấy secret raw), cổng budget và `attempt_charge` dùng `estimate_tokens` của text sau nén (charge ≤ charge baseline), adapter nhận đúng text sau nén; prompt vượt budget ở baseline nhưng đủ ngân sách sau nén thì step đi qua cổng budget; `mode=off` giữ nguyên hành vi M-017 (level/effort/charge/trail y hệt trước feature). [nguồn: "Order MUST be mask -> compress -> budget"; "pre-call hook in services/agent-orchestrator/app/agents/runtime.py:652-763 (currently mask both sides -> skill gate -> budget -> adapter)"; "No ML/vector DB; no changes to M-017"]
- F-080-AC-7 (Must): Given app dựng bằng `create_app(settings_keys=...)` có key `context_compression.mode`, when đọc `GET /settings/schema` và ghi qua `PUT /settings/context_compression.mode`, then key hiển thị type `enum`, enum `["off","lossless"]`, default `"off"`, không secret; giá trị ngoài enum bị từ chối 422 `enum_violation` với 0 row ghi; nhánh shipped (`SHIPPED_SETTING_KEYS`) đăng ký key này cùng toàn bộ key hiện có (không mất key M-016/M-017/M-018/M-019/M-020), `DEFAULT_SETTING_KEYS` vẫn `()`, và một `create_app()` mặc định vẫn boot với hành vi `mode=off`. [nguồn: "settings key `context_compression.mode` enum off|lossless default off, registered via create_app(settings_keys=...) in app/api/server.py"; phụ lục §F]

## In Scope

- Module nén lossless mới trong `services/agent-orchestrator/app/agents/` (transforms lossless + restore markers, stdlib, không gọi mạng/model).
- Tích hợp pre-call trong `services/agent-orchestrator/app/agents/runtime.py:652-763` theo thứ tự mask → compress → budget cho từng attempt (gồm cả retry suffix đã mask).
- Settings key `context_compression.mode` (enum `off|lossless`, default `off`, không secret) đăng ký qua tuple module-key và compose trong `SHIPPED_SETTING_KEYS` / `create_app(settings_keys=...)` tại `app/api/server.py`.
- Metrics/trace theo bước: `tokens_before`, `tokens_after`, `tokens_saved`; event `compression.failed` khi fallback.
- Fallback an toàn (gửi nguyên bản đã mask) + bất biến bảo toàn placeholder `[REDACTED_*]` + leak-scan.
- Test bắt buộc: `services/agent-orchestrator/tests/test/test_context_compression.py` và `test_compression_zero_leak.py`.
- Tái dùng seam: `mask`/`mask_value` (`app/security/secret_masker.py`), `estimate_tokens`/`attempt_charge` (`app/agents/runtime.py`), `SettingKey`/registry/store M-015 (`app/settings/registry.py`, `app/settings/store.py`); không copy mã từ `knowledges/` (D-10).

## Out of Scope

- Mọi nén lossy, tóm tắt bằng LLM, ML, vector DB hoặc dependency runtime mới (P7 chỉ lossless).
- F-081 Project Memory (SQLite+FTS5, bảng v7, API `/projects/{id}/memories`, recall) — hoãn P7.2, chờ F-074/M-021 land migration v7; F-081 giữ `proposed`.
- Bảng/migration mới hoặc đổi schema: không chạm `app/storage/migrations.py` (`SCHEMA_VERSION` giữ 6); không đổi `WS_EVENT_NAMES` (8).
- Đổi M-017 (reasoning/complexity/effort policy, trail reasoning): không sửa `app/agents/complexity.py`, `app/agents/reasoning_settings.py`.
- Sửa module khác: `app/cli`, `app/ingestion`, `app/extensions/skills`, `app/evidence/report.py`, `app/evidence/campaign_report.py`; không sửa `_state.md`, `docs/intel/**`.
- UI/desktop shell, route HTTP mới, CLI, đổi IPC Rust; copy mã từ `knowledges/` (D-10).
- Key settings khác ngoài `context_compression.mode`; mode lossy.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| `AgentRuntime` (nội bộ) | read/transform | Đọc `context_compression.mode` mỗi attempt; nén text đã mask trước budget; ghi metrics/trace nén; không ghi DB |
| Operator (HTTP + Bearer TM-1) | write | Ghi `context_compression.mode` qua `PUT /settings/context_compression.mode` của M-015 (revision/audit); đọc `/settings/schema` |
| Người dùng cục bộ (Q-04) | read | Mặc định `off`; chưa có control UI riêng trong P7.1; không RBAC |

Mọi route settings nằm sau `_require_settings_token` (TM-1); không thêm route mới.

## Entities

| Entity | Fields | Notes |
|---|---|---|
| `context_compression.mode` (setting key) | type `enum`, enum `{off, lossless}`, default `off`, không `secret`, `restart_required: false` | Chỉ một key; không có `lossy` trong P7 |
| `CompressionMetrics` / `CompressionTrace` (theo attempt; tên tạm, designer chốt) | `step_key`, `mode` (`off|lossless`), `tokens_before`, `tokens_after`, `tokens_saved`, event/outcome (gồm `compression.failed` khi fallback) | Ghi trên runtime/trail của step; không chứa prompt gốc hay secret thô; không persist DB |
| `RestoreMarker` (định dạng trong prompt nén; tên tạm) | Đánh dấu ranh giới vùng lặp + tham chiếu nội dung để khôi phục | Lossless; không cắt/sửa placeholder `[REDACTED_*]`; round-trip = text đã mask |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-080-1 | Thứ tự pre-call cố định **mask → compress → budget → adapter**; compressor chỉ nhận text đã mask; cổng budget/`attempt_charge` và adapter dùng text sau nén; `mode=off`/key vắng/catalog rỗng ⇒ delta 0. | F-080 | Product constraints; kế hoạch P7 §2/§4; ADR-020 (mask → nén → budget) |
| BR-080-2 | Lossless tuyệt đối: `restore(compress(masked)) == masked`, tất định; placeholder `[REDACTED_*]` bất biến (số đếm từng loại trước = sau, byte-for-byte); 0 secret raw trong đầu ra; leak-scan bắt buộc. | F-080 | Phụ lục §D F-080(2), §A.4; KB-006/ADR-006 |
| BR-080-3 | Fail-open an toàn: compressor lỗi (hoặc kết quả không qua kiểm tra placeholder/round-trip) ⇒ gửi nguyên bản đã mask, trace `compression.failed`, `tokens_charged` = baseline; nén không bao giờ làm fail step. | F-080 | Phụ lục §D F-080(3) |
| BR-080-4 | Opt-in mặc định tắt: `context_compression.mode` enum `off|lossless`, default `off`, đăng ký qua `create_app(settings_keys=...)`; chỉ lossless trong P7, không lossy. | F-080 | Phụ lục §F; kế hoạch P7 §6.5; Product constraints |
| BR-080-5 | Bất biến nền: không bảng/migration mới (`SCHEMA_VERSION` = 6), không ML/vector DB, không đổi M-017, không sửa `app/storage/migrations.py`/`app/cli`/`app/ingestion`/`app/extensions/skills`/`app/evidence/report.py`/`campaign_report.py`, không copy mã `knowledges/` (D-10). | F-080 | Product constraints; kế hoạch P7 §3/§4; D-10 |

## Testing Strategy

(populated by qa stage)
