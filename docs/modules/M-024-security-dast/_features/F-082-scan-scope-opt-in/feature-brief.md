---
id: F-082
name: Scan Scope & Opt-in
slug: scan-scope-opt-in
module-id: M-024
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:17Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/api/
  - services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py
---
# Feature: Scan Scope & Opt-in

## Description

F-082 là cửa vào của toàn bộ module DAST: khai báo scan scope theo project (một `origin` dạng `scheme://host[:port]` + cờ `opt_in`) và bật/tắt các settings key của module (`security.scan.enabled`, `security.scan.active_enabled`, `security.scan.fail_on`, `security.scan.include`, `security.scan.exclude`), mặc định tắt (`false`/`off`/rỗng). Dữ liệu ghi vào bảng v7 `scan_scopes` (`id`, `project_id`, `origin`, `opt_in`, `created_at`, `updated_at`) do F-074 tạo trong bước migration `v6→v7` duy nhất — M-024 không thêm migration, không chạm `migrations.py`, không đổi `SCHEMA_VERSION = 7`. Khi `security.scan.enabled=false` (hoặc key chưa được cài), không scan run nào được tạo, engine không đọc dữ liệu, 0 finding và 0 outbound; chỉ scope có `opt_in=1` mới được đưa vào phạm vi quét.

## Business Intent

Mục tiêu là để người dùng chủ động chấp thuận (opt-in) từng origin web được kiểm thử bảo mật thụ động, tránh quét nhầm hoặc quét ngoài phạm vi cho phép. Include/exclude là rào chắn kỹ thuật để loại trừ path nhạy cảm (đăng nhập, thanh toán, admin) trước khi engine chạy; mặc định tắt hoàn toàn bảo đảm hành vi hiện có của các module trước P7 không đổi cho tới khi người dùng bật và khai báo scope.

## Flow Summary

Operator (HTTP loopback + Bearer token TM-1) hoặc service nội bộ đọc settings module từ M-015 (`global|workspace|project`): `security.scan.enabled`, `security.scan.active_enabled`, `security.scan.fail_on`, `security.scan.include`, `security.scan.exclude`. Operator tạo/cập nhật scan scope qua API `/security/scopes`: origin được chuẩn hoá (chỉ `http`/`https`, host lowercase, bỏ port mặc định, từ chối path/query/fragment/userinfo), lưu một row `scan_scopes` theo `(project_id, origin)` với `opt_in` 0/1 (mặc định 0). Khi bắt đầu một scan thụ động, hệ thống kiểm tra lần lượt: settings `security.scan.enabled` → scope tồn tại và `opt_in=1` → mới tạo row `scan_runs` (`mode='passive'`, `status`, `budget`, `created_at`). Mọi ứng viên URL (từ `api_ops`/network) chỉ được đưa vào engine khi khớp origin của một scope `opt_in=1` thuộc project, khớp `security.scan.include` và không khớp `security.scan.exclude` (exclude thắng include). Thiếu bất kỳ điều kiện opt-in nào ⇒ từ chối typed 403, 0 row `scan_runs`, 0 finding, 0 outbound.

## Acceptance Criteria

- AC-1 (Must): Given app dựng bằng `create_app(settings_keys=SHIPPED_SETTING_KEYS)` có các key của module, when đọc `GET /settings/schema` và ghi qua `PUT /settings/<key>`, then registry khai báo `security.scan.enabled` (bool, default `false`, không secret), `security.scan.active_enabled` (bool, default `false`, không secret), `security.scan.fail_on` (enum `off|low|medium|high|critical`, default `off`), `security.scan.include` (list, default `[]`), `security.scan.exclude` (list, default `[]`); giá trị sai kiểu/ngoài enum bị từ chối 422 (`invalid_type`/`enum_violation`) với 0 row ghi; `SHIPPED_SETTING_KEYS` giữ toàn bộ key hiện có (không mất key module khác), `DEFAULT_SETTING_KEYS` vẫn `()`, và `create_app()` không truyền key vẫn boot với hành vi scan tắt hoàn toàn. [nguồn: module-brief "mặc định security.scan.enabled=false, security.scan.active_enabled=false."; kế hoạch P7 §1.3 "mọi khả năng mới **opt-in mặc định tắt** (`targets.enabled`, `vision.enabled`, `security.scan.enabled`, `memory.enabled`)"; task brief "`app/settings/registry.py` (TARGET_SETTING_KEYS / SHIPPED_SETTING_KEYS pattern)" và "opt-in default off `security.scan.enabled`, `security.scan.active_enabled`". Tên/default của `security.scan.fail_on`, `security.scan.include`, `security.scan.exclude` là giả định vì phụ lục P7 không có trong worktree — xem OD-2.]

- AC-2 (Must): Given `security.scan.enabled=false` (giá trị mặc định) hoặc key chưa set hoặc app không khai báo key, when gọi bất kỳ endpoint scan nào (`POST /security/scans` mode `passive` hoặc `active`), then trả lỗi typed `SCAN_DISABLED` (HTTP 403), 0 row được ghi vào `scan_runs` và `security_findings`, engine không được gọi, và 0 outbound HTTP/subprocess được phát ra (negative control: guard socket/subprocess fail nếu có). [nguồn: module-brief "mặc định security.scan.enabled=false, security.scan.active_enabled=false."; triage done_oracle "mặc định security.scan.enabled=false, security.scan.active_enabled=false"; task brief "opt-in default false → no scan/zero outbound".]

- AC-3 (Must): Given một project tồn tại và token TM-1 hợp lệ (không token → 401 trước khi đọc body), when `POST /security/scopes` với `{project_id, origin, opt_in?}`, then origin được chuẩn hoá (chỉ `http`/`https`, host lowercase, bỏ port mặc định :80/:443, không chấp nhận path/query/fragment/userinfo) và ghi đúng 1 row `scan_scopes` (`id`, `project_id` FK CASCADE, `origin`, `opt_in` 0 hoặc 1 mặc định 0, `created_at`, `updated_at`); gọi lại cùng `(project_id, origin)` cập nhật row cũ (`opt_in`, `updated_at`) chứ không tạo row trùng; origin sai scheme/định dạng → 422 `INVALID_ARGS` với 0 row ghi; project lạ → 404 `NOT_FOUND`; `GET /security/scopes?project_id=` trả danh sách scope của đúng project đó (không lộ project khác). [nguồn: module-brief "scan scopes include/exclude + opt-in"; task brief "Entities (scan_scopes/scan_runs/security_findings as already defined in v7 — no schema change)"; `migrations.py:458-464` DDL `scan_scopes`. Đường dẫn route `/security/scopes` là giả định kỹ thuật — xem OD-1.]

- AC-4 (Must): Given scope `origin=https://app.example.test` đã `opt_in=1` và cấu hình include/exclude cho project, when engine nhận danh sách ứng viên `{url}` từ `api_ops`/network, then chỉ ứng viên có origin khớp scope (scheme + host + port chuẩn hoá), path khớp `security.scan.include` (rỗng = mọi path) và KHÔNG khớp `security.scan.exclude` mới được kiểm tra; khi một path khớp cả include lẫn exclude thì exclude thắng (0 finding cho path đó); ứng viên khác origin hoặc ngoài include/exclude bị bỏ qua với 0 finding, 0 row `security_findings`; pattern không phải chuỗi → 422 `INVALID_ARGS`. [nguồn: module-brief "scan scopes include/exclude + opt-in"; task brief "include/exclude scope enforcement".]

- AC-5 (Must): Given `security.scan.enabled=true` và một project có scope, when `POST /security/scans` (mode passive) với `scope_id`, then scope không tồn tại/không thuộc project → 404 `NOT_FOUND`; scope có `opt_in=0` → 403 `SCOPE_NOT_OPTED_IN` với 0 row `scan_runs`/`security_findings`; scope `opt_in=1` → tạo đúng 1 row `scan_runs` (`id`, `project_id`, `scope_id`, `mode='passive'`, `status` thuộc tập đóng `running|completed|completed_truncated|failed|blocked`, `budget` nguyên không âm, `created_at`, `finished_at`), và xoá project xoá cascade scope → run → finding theo FK v7. [nguồn: module-brief "scan scopes include/exclude + opt-in"; `migrations.py:465-473` DDL `scan_runs`; task brief "include/exclude scope enforcement". Tập `status` đóng là giả định — xem OD-2.]

- AC-6 (Must): Given mã nguồn module sau khi triển khai, when kiểm tra schema và file migration, then `SCHEMA_VERSION` vẫn `7`, `_LADDER` (`app/storage/migrations.py`) không có entry mới (chỉ entry `7` của F-074), M-024 không sửa `migrations.py`, ba bảng `scan_scopes`/`scan_runs`/`security_findings` giữ đúng cột/CHECK/FK như v7 (include/exclude và fail_on nằm ở settings M-015 vì bảng không có cột riêng), không đổi `ipc.schema.json`, Rust/IPC hay `V2_KINDS`. [nguồn: task brief "v7 tables scan_scopes / scan_runs / security_findings — no new migration allowed"; kế hoạch P7 §1.3 "một bước migration `v6→v7` duy nhất ... do F-074 land trước ... không đổi IPC Rust (`ipc.schema.json`) và `V2_KINDS`"; `migrations.py:36,413-498`.]

## In Scope

- Settings key của module (`security.scan.enabled`, `security.scan.active_enabled`, `security.scan.fail_on`, `security.scan.include`, `security.scan.exclude`) khai báo qua tuple `SECURITY_SETTING_KEYS` (đặt trong package module mới) và ghép vào `SHIPPED_SETTING_KEYS` tại `app/api/server.py`; tái dùng `RegistryCatalog`/`SettingsStore` M-015 (`app/settings/registry.py`, `app/settings/store.py`) — không sửa logic M-015.
- API scope dưới token TM-1 (`_require_settings_token`): tạo/cập nhật và liệt kê `scan_scopes` theo project; chuẩn hoá/validate origin; lỗi typed đóng (`INVALID_ARGS` 422, `NOT_FOUND` 404, `SCOPE_NOT_OPTED_IN` 403, `SCAN_DISABLED` 403).
- Cổng opt-in khi bắt đầu scan: kiểm `security.scan.enabled` → scope `opt_in=1` → tạo `scan_runs` mode `passive`; `security.scan.active_enabled` chỉ được đọc ở F-085.
- Bộ lọc phạm vi dùng chung: khớp origin của scope `opt_in=1` + `security.scan.include`/`security.scan.exclude` (exclude thắng include), áp cho mọi ứng viên `api_ops`/network trước khi engine xử lý.
- Test bắt buộc (đề xuất tên, QA wave 1 chốt): `services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py`.
- Seam đọc (read-only): `app/storage/migrations.py` (v7 DDL), `app/settings/registry.py` (`SettingKey`, `RegistryCatalog`, `TARGET_SETTING_KEYS` làm mẫu), `app/api/server.py` (`SHIPPED_SETTING_KEYS`, `create_app(settings_keys=...)`), `app/api/targets_router.py` (mẫu router + error body), `app/campaigns/verdict.py` (từ vựng verdict đóng).

## Out of Scope

- Tạo migration hoặc đổi schema: không chạm `app/storage/migrations.py` (`SCHEMA_VERSION` giữ 7); không thêm bảng/cột; không đổi bảng v1..v7 của module khác.
- Engine phát hiện finding, ma trận severity × confidence, dedupe (F-083); cổng verdict `fail_on` + evidence `scan_report` (F-084); adapter active (F-085 — chỉ đọc cờ `security.scan.active_enabled` ở F-085).
- UI/desktop shell, CLI mới, đổi IPC Rust (`ipc.schema.json`) hay `V2_KINDS`; route ngoài nhóm `/security/*`.
- Proxy MITM, embedded scanner, thêm dependency runtime, copy mã từ `knowledges/` (D-10).
- Sửa `_state.md`, `docs/intel/**`, artifact của module khác (M-021/M-023/M-025..M-031).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator (HTTP loopback + Bearer TM-1) | write | Tạo/cập nhật `scan_scopes` và ghi settings `security.scan.*` qua `/settings/*` của M-015 (audit/CAS); token thiếu/sai → 401 trước khi đọc body |
| Service nội bộ (`SecurityScanService` mới) | execute | Đọc settings theo ladder M-015 (`global|workspace|project`), kiểm opt-in, tạo `scan_runs`; không tự bật cờ thay người dùng |
| Người dùng cục bộ (Q-04) | read | Mặc định mọi key tắt; xem scope của project mình; không RBAC nhiều người |
| Anonymous network caller | none | Mọi route nằm sau `_require_settings_token`: 401 trước khi đọc body |
| Engine/network | none (mặc định) | Khi cờ tắt: 0 outbound, 0 subprocess |

## Entities

- `scan_scopes` (đã có trong v7, F-074 tạo DDL — không đổi): `id` PK, `project_id` FK `projects(id) ON DELETE CASCADE`, `origin` TEXT NOT NULL, `opt_in` INTEGER NOT NULL DEFAULT 0 CHECK `opt_in IN (0,1)`, `created_at`, `updated_at`.
- `scan_runs` (đã có trong v7 — không đổi): `id` PK, `project_id` FK CASCADE, `scope_id` FK `scan_scopes(id) ON DELETE CASCADE`, `mode` CHECK `mode IN ('passive','active')`, `status` TEXT NOT NULL, `budget` INTEGER NOT NULL DEFAULT 0, `created_at` TEXT DEFAULT `''`, `finished_at` TEXT NULL.
- Settings key (M-015 typed, không phải bảng): `security.scan.enabled` bool `false`; `security.scan.active_enabled` bool `false`; `security.scan.fail_on` enum `off|low|medium|high|critical` default `off`; `security.scan.include` list default `[]`; `security.scan.exclude` list default `[]`.
- Đối tượng trong bộ nhớ: `ScanScope` (`id`, `project_id`, `origin`, `opt_in`, timestamps); `ScopeFilter` (origin đã chuẩn hoá, include/exclude path glob).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-082-1 | Mọi cờ của module mặc định tắt: `security.scan.enabled=false`, `security.scan.active_enabled=false`, `security.scan.fail_on=off`, include/exclude rỗng; key vắng ⇒ scan tắt, 0 scan run, 0 finding, 0 outbound | AC-1, AC-2 | module-brief; kế hoạch P7 §1.3; task brief |
| BR-082-2 | `security.scan.enabled` phải `true` TRƯỚC khi tạo bất kỳ `scan_runs` row; thiếu ⇒ `SCAN_DISABLED` (403), fail-closed, không fallback | AC-2, AC-5 | module-brief; task brief |
| BR-082-3 | Scope = origin `http|https` chuẩn hoá + `opt_in` 0/1 lưu trong `scan_scopes`; upsert theo `(project_id, origin)`; chỉ `opt_in=1` được quét, còn lại ⇒ `SCOPE_NOT_OPTED_IN` (403) | AC-3, AC-5 | module-brief; `migrations.py:458-464` |
| BR-082-4 | Include/exclude áp trên path của ứng viên: phải khớp include (rỗng = tất cả) và không khớp exclude; exclude thắng include khi trùng; ứng viên ngoài phạm vi không được kiểm tra | AC-4 | module-brief "scan scopes include/exclude"; task brief "include/exclude scope enforcement" |
| BR-082-5 | Bất biến schema: `SCHEMA_VERSION = 7`, không thêm migration, không sửa `migrations.py`, không đổi `ipc.schema.json`/Rust/`V2_KINDS`; dữ liệu scope/run/finding cascade theo project | AC-6 | task brief; kế hoạch P7 §1.3; `migrations.py:36,413-498` |
| BR-082-6 | Lỗi typed đóng, body `{"detail":{"code","message","details"}}`, không lộ secret/raw config; settings ghi qua M-015 (audit, 422 `invalid_type`/`enum_violation`, 0 row) | AC-1, AC-3 | `app/settings/registry.py`; `app/api/targets_router.py`; task brief |

## Testing Strategy

**Acceptance oracle (wave 1):** `services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py`
maps AC-1..AC-6 one-to-one (`test_f082_ac1..ac6`); every check drives the real ASGI app
through `TestClient` plus the SQLite rows it writes (two oracles per critical claim: HTTP
status/code and persisted row).

- AC-1: settings schema/defaults/types (`SHIPPED_SETTING_KEYS` + `SECURITY_SETTING_KEYS`,
  `DEFAULT_SETTING_KEYS == ()`, wrong type/enum 422 with zero `app_settings` rows,
  bare `create_app()` boots scan-off).
- AC-2 negative control: default off / unset / explicit false ⇒ `403 SCAN_DISABLED` for
  passive and active, zero `scan_runs`/`security_findings`, zero socket/subprocess calls.
- AC-3: 401 before body; `normalize_origin` lowercases host and drops default ports;
  upsert on `(project_id, origin)` leaves one row; project isolation; invalid origin
  ⇒ `422 INVALID_ARGS`; unknown project ⇒ `404 NOT_FOUND`.
- AC-4: `ScopeFilter` include/exclude, exclude wins over include, foreign origin/out-of-scope
  ⇒ 0 findings; non-string pattern accepted by M-015 PUT then refused `INVALID_ARGS` (422)
  at scan start.
- AC-5: unknown/cross-project scope 404; `opt_in=0` ⇒ `403 SCOPE_NOT_OPTED_IN` with zero
  rows; `opt_in=1` ⇒ one `scan_runs` row in the closed status set; project delete cascades
  scope → run → finding.
- AC-6 static invariants: `SCHEMA_VERSION == 7`, ladder keys `1..7`, exact v7 table columns,
  check constraints and cascade FKs; `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`/`MOBILE_TARGET_KINDS`
  unchanged.

Exact-file command (from `services/agent-orchestrator`):
`python -m pytest tests/test/test_scan_scope_opt_in.py -q`. Expected red until developer
wave ships `app.security_scan` and the `/security/*` routes; see `qa/07-qa-report-w1.md`.
