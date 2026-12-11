---
module: M-018
stage: engineering-business-analyst
verdict: Pass
source: docs/MODULE_PLAN.md §1.2 (M-018/P6.2/F-064..F-066); work order §Seed criteria (ba nguyên văn của reports/s-8fe2ad1ed3fc-272443114a54/phu-luc-p6-dang-ky-module-feature.md §D — báo cáo không có trên đĩa); ADR-012/ADR-015/ADR-010/ADR-011/ADR-006 (Accepted); docs/intel/_intake/TRI-1796900252206-32dd.json; module-brief.md (read-only)
features: F-064, F-065, F-066
depends-on: M-015 (settings store + registry, đã land), M-014 (loader/manifest/McpRegistry/process, ADR-012), M-004 (masking), M-012/F-044 (secret ref + leak scan)
---
# Lean Spec — M-018 MCP Connections & Policies
Mục tiêu (module-brief dòng 23, nguyên văn): "Quản lý kết nối MCP custom (manifest 3 cấp, opt-in rõ ràng, start/stop/restart có kiểm soát crash-loop và kill cả cây tiến trình) và điều kiện sử dụng tool (rule when/then, deny-wins, lọc list_tools, max_calls, simulate) để agent chỉ dùng những tool đã được phép và giải thích được lý do bị chặn."
## Phạm vi & Non-goals
- **Trong phạm vi:** bản ghi vận hành kết nối + policy là **giá trị** của key có kiểu trên store M-015 (`app_settings`, không bảng mới); route `GET /mcp/connections`, `GET/PUT/DELETE /mcp/connections/{id}`, `GET/PUT /mcp/policy`, `POST /mcp/policy/simulate`, `GET /mcp/tools` sau cổng token TM-1; validate manifest qua `parse_manifest` → 422 kèm `reason_code`+`field`; opt-in của operator (file trong repo không phải đồng ý); một evaluator `when`/`then` cho `simulate` và runtime với `deny` thắng `allow`, `max_calls`, default-deny; cổng spawn (opt-in ∧ `when`), trần restart 3 + backoff, chạm trần ⇒ `disable` bền + audit, `stop` kill cả cây; `/healthz` additive; tab `tools` ("MCP") của `SettingsDialog` trên `apps/desktop-ui/src/ui` primitives.
- **Non-goals:** viết lại `McpRegistry`/`McpLifecycle`/`process.py`/`manifest.py` (chỉ mở rộng additive); bảng DB riêng, migration mới — schema ở **v6** (ADR-015 §1, bước migration duy nhất của P6); WS event mới (`WS_EVENT_NAMES` giữ **8** tên); rule engine của extension (`app/extensions/rules.py`, `kind="rule"`); tải manifest từ internet/marketplace; OAuth cho MCP server; policy theo tham số tool/biểu thức tổng quát; RBAC (Q-04); skill packages (M-019); sửa `apps/desktop-ui/tests/app_shell.test.ts`.
## Actors & Flows
- **Actors:** operator cục bộ (HTTP + Bearer TM-1); loader 3 cấp `builtin < workspace < project` + `parse_manifest` (M-014); `SettingsStore`/`RegistryCatalog` M-015 (đường ghi duy nhất, revision/ETag/audit); `McpRegistry` (`app/extensions/mcp/registry.py:141`) và `McpLifecycle` (`app/mcp/lifecycle.py:38`) — hai cửa spawn; agent runtime 5 role (`test_architect/analyzer/optimizer/runner_healer/orchestrator`); `/healthz` (`app/api/server.py:292`); `SecretMasker` (M-004/ADR-006); UI M-020/F-072 (đọc cùng route).
- **Main:** `PUT /mcp/connections/{id}` → validate id có trong loader report → `SettingsStore.write` → 200 `revision` + `settings.changed` sau commit; `PUT /mcp/policy` (rules `when`/`then`/`tools`/`max_calls`) → cùng đường ghi; boot: mỗi kết nối `enabled=true` ∧ `when` thoả → spawn qua `McpRegistry.start(enabled=...)` → probe → nạp tool; agent xin tool → evaluator lọc (`deny` > `allow` > `when` > budget) → danh sách + lý do; `POST /mcp/policy/simulate` chạy đúng evaluator đó, không spawn, không tiêu budget.
- **Alternate:** chưa có kết nối/policy → service vẫn boot, 0 tiến trình, `/healthz` 200 và `status` như trước; kết nối `enabled=false` vẫn hiện ở `state="declared"` + `reason="opt_in_required"`; manifest sai ở một cấp bị loader từ chối riêng lẻ, kết nối khác vẫn dùng được; policy rỗng ⇒ 0 tool với `reason="no_policy"`.
- **Error:** 422 `env_literal`(`env.<NAME>`)/`restart_out_of_range`/`schema_invalid`/`kind_mismatch`/`unsupported_format`/`unknown_field`/`invalid_rule` (0 row, 0 audit) · 409 revision cũ kèm `current_revision` · 404/`unknown_connection` · 401 thiếu token trước mọi câu lệnh · `spawn_failed` nêu class lỗi chứ không nêu argv/env · chạm trần restart ⇒ `state="failed"` + `enabled=false` + audit `failed/restart_cap`.
## Acceptance Index

| Feature | AC (ưu tiên) — taxonomy edge của nhánh lỗi | Đích kiểm | Đối chứng âm |
|---|---|---|---|
| F-064 MCP Connection Management | F-064-AC-1..AC-7 (Must) — key-schema+TM-1, manifest-422-field, env-literal, opt-in-no-spawn, capacity-duplicate, restart-count, ui-entry | `tests/test/test_mcp_connections.py` | literal lọt row/response/log; repo enable-file vẫn spawn; 422 mà vẫn ghi row; `restarts` lệch audit; UI thêm component ngoài `src/ui` |
| F-065 Usage Condition Policy | F-065-AC-1..AC-7 (Must) — policy-key-v6, deny-wins, when-unmet-absent, single-evaluator, max-calls-boundary, default-deny, mask-outbound | `tests/test/test_mcp_policy.py` | allow thắng deny; tool `when` sai vẫn hiện; simulate lệch runtime; lần gọi `max_calls+1` vẫn chạy; key thô trong request/log |
| F-066 Lifecycle & Health Integration | F-066-AC-1..AC-7 (Must) — condition-zero-proc, restart-cap-disable-audit, kill-tree, healthz-additive, backoff-clamp, no-new-ws-event, bundled-not-opt-in | `tests/test/test_mcp_lifecycle.py` (+ `test_ext_mcp_registry.py`) | điều kiện sai vẫn spawn; chạm trần vẫn `enabled=true` sau boot; grandchild sống sau stop; `/healthz` 500; event thứ 9; bundled bị đếm vào trần 2 |

Toàn văn tiêu chí nằm trong `_features/*/feature-brief.md` (nguồn duy nhất); bảng trên chỉ giữ id. **Cổng kiểm** (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`; UI `npm run typecheck --prefix apps/desktop-ui`.
## Cross-feature Business Rules

| ID | Rule (áp cho cả 3 feature) | Nguồn |
|---|---|---|
| BR-1 | Kết nối và policy là **giá trị** của key có kiểu trong `app_settings`; không bảng mới, không `migrations.py`, `PRAGMA user_version` = 6 sau mọi thao tác; ghi chỉ qua store M-015 (revision/ETag/audit). | ADR-015 §1/§2; `app/storage/migrations.py:36` |
| BR-2 | Không có secret thô ở bất kỳ đâu: `env` chỉ nhận ref `env://`/`keyring://`, literal bị từ chối **trước** write, không echo lại; `mask()` chạy trước mọi lời gọi LLM; 0 finding `scan_db`/`scan_paths`. | ADR-006; ADR-015 §4; KB-006; `app/security/secrets.py:165,192` |
| BR-3 | Spawn chỉ qua `McpRegistry.start(specs, *, enabled=...)`; `enabled` là quyết định của operator, file `.qa/extensions/enabled-mcp.json` không phải đồng ý; trần 2 tiến trình custom song song, id trùng bị từ chối. | ADR-012; `app/extensions/mcp/registry.py:4-7,28-29,141-183` |
| BR-4 | Một evaluator duy nhất cho `simulate` và runtime: `deny` thắng `allow`; `when` không thoả ⇒ tool **vắng**; không policy ⇒ 0 tool (default-deny); `max_calls` chặn theo `run_id`. | seed §D F-065; module-brief dòng 23 |
| BR-5 | Trần restart 3 + backoff lũy thừa (500–30000 ms); chạm trần ⇒ `disable` bền + đúng 1 row audit `failed/restart_cap`; `stop`/shutdown kill cả cây, không orphan. | ADR-012 §Decision/§Method; `app/extensions/mcp/process.py:34,89` |
| BR-6 | Hợp đồng bất biến: `WS_EVENT_NAMES` giữ 8 tên (không event mới, thay đổi do operator chỉ phát `settings.changed`); `/healthz` mở rộng additive, HTTP vẫn 200, block `mcps` của bundled giữ nguyên; schema v6. | work order §Decided inputs; `app/api/events.py:30-40`; `app/api/server.py:292-303` |
## Non-Functional Requirements

| ID | Quality characteristic | Target đo được | Nguồn |
|---|---|---|---|
| NFR-1 | Bảo mật zero-leak | 0 finding của `scan_db`/`scan_paths`/log capture sau 20 lần lưu kết nối + 10 manifest lỗi + 5 lần gọi tool | ADR-006; ADR-015 §4 |
| NFR-2 | Độ trễ control plane | `GET /mcp/connections` ≤ 200 ms (50 kết nối); `POST /mcp/policy/simulate` ≤ 100 ms (200 tool), không sinh tiến trình | derived (ADR-015 §5) |
| NFR-3 | Khả dụng khi boot | boot thành công 100% khi 0 kết nối/0 policy; `/healthz` trả ≤ 50 ms; không thoái hoá khi 1 kết nối `failed` | kế thừa M-016 NFR-5; ADR-012 §Consequences |
| NFR-4 | Cô lập crash-loop | ≤ 3 lần restart/kết nối, tổng backoff ≤ 30 s trước khi `disable`; không tiến trình mồ côi sau stop | ADR-012 §Method (Erlang/OTP intensity) |
| NFR-5 | Freshness cấu hình | đổi policy/bật-tắt có hiệu lực ở lần lấy danh sách tool kế tiếp, không cần restart service | `settings.changed` (ADR-015 §5) |
## Constraints & Data/Permission Boundaries
- **Người dùng:** Q-04 một người dùng cục bộ, không RBAC; mọi route `/mcp*` mount sau cùng `_require_settings_token` (`app/api/server.py:164,285-290`) — 401 trước mọi câu lệnh, kể cả id lạ.
- **Dữ liệu:** không FK/SQL constraint (ADR-015 §Consequences) — bù bằng validator + round-trip test; `id` kết nối phải có trong loader report; trạng thái runtime (`state`/`restarts`) **không** ghi vào store, chỉ `disable` khi chạm trần mới ghi (BR-5).
- **Hợp đồng chéo:** `create_app(settings_keys=MODEL_SETTING_KEYS + MCP_SETTING_KEYS)` để `GET /settings/schema` thấy key MCP (mẫu `app/models/model_keys.py:18`, `DEFAULT_SETTING_KEYS` giữ rỗng); `/healthz` và `WS_EVENT_NAMES` là bất biến (BR-6); audit dùng `plugin_audit` append-only (ADR-011).
- **Seam tái dùng (không viết lại):** `parse_manifest`/`ManifestInvalid.field` (`app/extensions/manifest.py:71,307`), `McpRegistry.start/stop/list_tools/_restart_or_fail/_fail` (`app/extensions/mcp/registry.py:141,208,237,326,362`), `clamp_restarts`/`clamp_backoff`/`child_env`/`kill_tree` (`app/extensions/mcp/process.py:34-89`), `McpLifecycle` (`app/mcp/lifecycle.py:38`), `SettingsStore`, `parse_secret_ref`/`scan_db`/`scan_paths`, `mask`/`mask_value`. Không copy mã từ `knowledges/` (D-10).
- **Ranh giới ghi của module:** `app/mcp/**` (module key + policy evaluator, mới) + router `/mcp` trong `app/api/` + wiring `app/api/server.py`/`app/main.py` + tab `tools` của `apps/desktop-ui/src/components/settings/SettingsDialog.tsx` trên `apps/desktop-ui/src/ui`; các seam M-014 chỉ được **mở rộng additive**, không đổi hành vi mặc định; không sửa `apps/desktop-ui/tests/app_shell.test.ts`, `_state.md`, `docs/intel/**`, M-002/M-009/M-012/M-015.
- **Nguồn còn thiếu:** [CẦN BỔ SUNG: toàn văn §D của `reports/s-8fe2ad1ed3fc-272443114a54/phu-luc-p6-dang-ky-module-feature.md` — báo cáo không có trên đĩa] — ba dòng seed trong work order được dùng nguyên văn làm nguồn cho F-064/F-065/F-066; `business-analyst` + product owner có thể bổ sung.
## Open Decisions

| ID | Quyết định | Đã chọn mặc định (ai có thể lật) |
|---|---|---|
| OD-1 | Hình dạng key (`mcp.connections`, `mcp.policy`) và tên route `/mcp/connections`, `/mcp/policy`, `/mcp/tools` | Một key list + một key object, route như trên; design có thể đổi tên nhưng phải giữ nguyên hợp đồng hành vi trong AC — `engineering-solution-designer` |
| OD-2 | Kết nối đã bật nhưng chưa có policy: default-deny hay default-allow | Default-deny (0 tool, `reason="no_policy"`); mở hết phải khai rule `allow: ["*"]` tường minh — product owner + `utility-security-auditor-design` |
| OD-3 | Sau khi chạm trần restart và bị `disable`, manifest đổi sha có tự bật lại không | Không tự bật: operator phải bật lại tay (`PUT /mcp/connections/{id}`), vì "disable" là hệ quả của crash-loop — product owner + `engineering-solution-designer` |
