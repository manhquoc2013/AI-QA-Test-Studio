---
id: F-064
name: MCP Connection Management
slug: mcp-connection-management
module-id: M-018
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:49:02Z
last-updated: 2026-12-10T12:00:15Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/mcp/connection_keys.py
  - services/agent-orchestrator/app/api/mcp_connections_router.py
  - services/agent-orchestrator/app/mcp/runtime.py
  - services/agent-orchestrator/tests/test/test_mcp_connections.py
  - apps/desktop-ui/tests/mcp_connections.test.ts
---
# Feature: MCP Connection Management

## Description

F-064 là lớp đăng ký và quản lý **kết nối MCP custom** của M-018. Hai nguồn dữ liệu tách biệt: (a) **manifest** `kind="mcp"` (`transport: stdio`, `command`/`args`, `env` chỉ chứa ref, `health`, `restart`) do loader 3 cấp `builtin < workspace < project` phát hiện (`app/extensions/loader.py`), được validate bởi `parse_manifest` (`app/extensions/manifest.py:307`) với bộ reason-code đóng; (b) **bản ghi vận hành** của operator (bật/tắt, alias hiển thị) là giá trị của một key có kiểu trên settings store M-015 — không bảng DB riêng, không chạm `migrations.py`, schema ladder giữ nguyên v6 (`app/storage/migrations.py:36`). Spawn vẫn chỉ đi qua một cửa duy nhất `McpRegistry.start(specs, *, enabled=...)` (`app/extensions/mcp/registry.py:141`), trong đó `enabled` là quyết định của operator chứ không phải file nằm trong repo (`app/extensions/mcp/registry.py:4-7`). Ba route `/mcp/connections*` là adapter mỏng trên hai nguồn đó, mount sau cùng cổng token TM-1 như `/settings*` và `/models*` (`app/api/server.py:164,287-290`).

## Business Intent

Người dùng phải thêm được một MCP server nội bộ (script Python, binary của team, gateway nội bộ) và quyết định **bật hay tắt nó** mà không phải sửa file trong repo, không phải dán token thô vào cấu hình, và không phải tin rằng "đã commit file enable" là đã đồng ý chạy mã lạ trên máy mình. Danh sách kết nối hợp lệ và đang bật là đầu vào của F-065 (điều kiện sử dụng tool) và F-066 (vòng đời + health): sai ở đây thì toàn bộ chuỗi "đăng ký → giới hạn tool → chạy/giám sát" không kiểm chứng được.

## Flow Summary

Main: `GET /mcp/connections` đọc loader report (3 cấp, một winner mỗi `id`) + bản ghi vận hành → trả mỗi kết nối `{id, name, level, enabled, state, tools_count, restarts, last_error}`; `PUT /mcp/connections/{id}` với `{enabled, if_revision}` → validate id có trong loader report (`unknown_connection` nếu không) → `SettingsStore.write` → 200 kèm `revision`/`ETag`, `settings.changed` sau commit. Alternate: manifest sai ở một cấp bị loader từ chối riêng lẻ (kết nối khác vẫn hiện), kết nối `enabled=false` vẫn hiện trong danh sách nhưng `state="declared"` và 0 tiến trình. Error: 422 kèm `reason_code` + `field` (manifest/`env_literal`/`restart_out_of_range`/`schema_invalid`/`kind_mismatch`/`unsupported_format`), 409 revision cũ, 404/`unknown_connection`, 401 khi thiếu Bearer token — mọi nhánh từ chối ghi 0 row và 0 audit.

## Acceptance Criteria

- F-064-AC-1 (Must): Given service boot voi `settings_keys` gom registry M-016 va registry MCP cua M-018, when goi `GET /settings/schema`, then thay dung cac key MCP (type `list`/`object`, `secret=false`, scopes `global/workspace/project`) va boot khong loi; moi route `/mcp/connections*` tra 401 khi thieu Bearer token va 401 do chay truoc moi cau lenh. [nguồn: "Provider, binding, policy, ngưỡng reasoning đều là giá trị JSON có schema của key — không bảng riêng, nên các module sau không chạm `migrations.py`." (ADR-015 §2); `app/settings/registry.py:340`; `app/models/model_keys.py:18`; `app/api/server.py:164,287-290`]
- F-064-AC-2 (Must): Given mot manifest `kind="mcp"` sai, when dang ky no qua `PUT /mcp/connections/{id}`, then response la 422 chua dong thoi `reason_code` (mot trong `env_literal`, `restart_out_of_range`, `schema_invalid`, `kind_mismatch`, `unsupported_format`) va `field` chi dung vi tri loi (`env.<NAME>`, `restart.max_restarts`, `restart.backoff_ms`, ten field sai, `kind`), va 0 row + 0 audit duoc ghi. [nguồn: "F-064: manifest sai -> 422 kèm field"; `app/extensions/manifest.py:71-81,269-293`]
- F-064-AC-3 (Must): Given mot manifest co `env` mang gia tri literal (khong phai `env://`/`keyring://`), when dang ky hoac luu, then bi tu choi 422 `env_literal` va gia tri literal **khong** xuat hien trong response, log, row `app_settings`, row `app_settings_audit` hay `plugin_audit`; sau 10 lan thu voi key gia lap, `scan_db` va `scan_paths` tra 0 finding. [nguồn: "không ghi secret thô"; ADR-006; `app/security/secrets.py:165,192`; `app/extensions/manifest.py:269-278`]
- F-064-AC-4 (Must): Given mot repo co san `.qa/extensions/enabled-mcp.json` liet ke id `MCP-X`, when service boot lan dau tren may sach (chua co ban ghi van hanh), then 0 tien trinh duoc spawn cho `MCP-X` va ban ghi bao `reason="opt_in_required"`; chi sau khi operator `PUT /mcp/connections/MCP-X` voi `enabled=true` va restart, tien trinh moi duoc spawn. [nguồn: "opt-in tắt -> boot sau không spawn"; ADR-012; `app/extensions/mcp/registry.py:4-7,141-183`]
- F-064-AC-5 (Must): Given danh sach spec da chuan hoa, when `start` voi mot `id` trung va mot `id` thu ba duoc bat, then `id` trung bi tu choi `duplicate_id`, `id` vuot tran bi tu choi `over_capacity` (tran 2 tien trinh song song), va khong co tien trinh nao duoc spawn cho hai truong hop do. [nguồn: "ADR-012 §Decision — at most two servers, both spawned before either is probed." (`app/extensions/mcp/registry.py:28-29`); dong 160-174]
- F-064-AC-6 (Must): Given mot ket noi da restart n lan, when doc `GET /mcp/connections/{id}`, then `restarts` bang dung so row `plugin_audit` event `restart` cua id do, va mot server khoe qua 10 chu ky probe van giu `restarts=0` voi 0 row `restart`. [nguồn: "restart count khớp"; `app/extensions/mcp/registry.py:326-346,415-444`]
- F-064-AC-7 (Must): Given tab `tools` (nhan "MCP") cua `SettingsDialog`, when mo tab, then thay danh sach ket noi (ten, cap manifest, `state`, so tool, `restarts`, ly do loi) va nut start/stop moi dong, dung cac primitive da co trong `apps/desktop-ui/src/ui/index.ts` (`Table`, `Switch`, `Badge`, `StateView`, `Button`) — khong them component design-system moi. [nguồn: "Chưa có MCP server nào. Danh sách, điều kiện sử dụng và nút start/stop sẽ mở ở M-018." (`apps/desktop-ui/src/components/settings/SettingsDialog.tsx:346-347`); tab id `tools` dong 16, 342]

## In Scope

- Bản ghi vận hành kết nối (bật/tắt, alias) dạng giá trị key có kiểu trong settings store M-015 ở ba scope; CRUD qua `SettingsStore`.
- Validate manifest MCP qua `parse_manifest` (không viết lại validator), map `ManifestInvalid` → 422 kèm `reason_code`/`field`.
- Route `GET /mcp/connections`, `GET/PUT/DELETE /mcp/connections/{id}` mount sau cổng token TM-1; `PUT` idempotent theo `if_revision`.
- Gắn bản ghi vận hành vào loader report 3 cấp để danh sách hiển thị cả kết nối bị từ chối và lý do.
- Thay placeholder trong tab `tools` của `SettingsDialog.tsx` bằng danh sách + start/stop trên primitive hiện có.

## Out of Scope

- Điều kiện sử dụng tool, `deny`/`allow`/`when`/`max_calls`/`simulate` (F-065).
- Giám sát health, restart backoff, hành vi chạm trần restart, kill cây, `/healthz` (F-066); F-064 chỉ đọc `state`/`restarts` do F-066 công bố.
- Viết lại `McpRegistry`/`McpLifecycle`/`process.py`/`manifest.py`; tạo crate Rust mới; sửa `apps/desktop-ui/tests/app_shell.test.ts`.
- Bảng DB riêng cho kết nối, migration mới (schema ở v6), marketplace/catalog tải manifest từ internet, OAuth cho MCP server.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator (người dùng cục bộ, Q-04) | write | qua HTTP, Bearer token TM-1 như `/settings*` |
| F-065 / F-066 (reader) | read | chỉ đọc kết nối `enabled=true` để lọc tool và spawn |
| M-020/F-072 (UI) | read/write | gọi cùng route, không có đường ghi riêng |
| extension manifest (3 cấp) | read | chỉ khai báo; không cấp quyền bật |

## Entities

| Entity | Fields | Constraint |
|---|---|---|
| McpConnectionRecord | id, name, level, enabled, revision, last_state | `id` khớp `^[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*$` (`app/extensions/manifest.py:58`); `id` phải có trong loader report; `level` ∈ `builtin/workspace/project` |
| McpManifest (đọc, không sửa) | id, kind="mcp", transport="stdio", command, args, env, health, restart | `env` chỉ chứa `env://`/`keyring://`; `restart.max_restarts` 0–3; `restart.backoff_ms` 500–30000; `extra="forbid"` (`app/extensions/manifest.py:191-208,281-293`) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F064-1 | Bản ghi vận hành kết nối là giá trị key có kiểu trong `app_settings`; không bảng mới, không `migrations.py`, không ghi ngoài `SettingsStore` | storage | ADR-015 §2; `app/settings/registry.py:340` |
| BR-F064-2 | Không có secret thô ở bất kỳ đâu: `env` chỉ nhận ref, literal bị từ chối trước write và không được echo lại | write + response + log | ADR-006; ADR-015 §4 |
| BR-F064-3 | `enabled` là quyết định của operator trên máy này; file enable trong repo không phải là đồng ý | spawn | ADR-012; `app/extensions/mcp/registry.py:4-7` |
| BR-F064-4 | Trần 2 tiến trình MCP custom song song; `id` trùng bị từ chối chứ không merge | spawn | `app/extensions/mcp/registry.py:28-29,160-174` |
| BR-F064-5 | Mọi route `/mcp*` mount sau cùng cổng token TM-1; 401 trước mọi câu lệnh, kể cả 404 id lạ | API | `app/api/server.py:164,287-290` |

## Testing Strategy

- File mới: `services/agent-orchestrator/tests/test/test_mcp_connections.py` (dùng lại `tests/test/test_ext_mcp_registry.py` cho các bất biến registry đã có; `tests/test/test_settings_api.py` cho ETag/audit).
- Bắt buộc: bảng manifest sai (`env` literal, `env` rỗng, `max_restarts` -1/0/3/4, `backoff_ms` 499/500/30000/30001, field lạ, `kind` sai, `.yaml`), repo enable-file ⇒ 0 spawn, `enabled=false` ⇒ 0 spawn, `enabled=true` + restart ⇒ 1 spawn, `duplicate_id`, `over_capacity` (3 id bật), 401 không token, 409 revision cũ.
- **Đối chứng âm (mỗi nhóm):** (a) manifest sai ⇒ 422 nhưng vẫn ghi row; (b) literal lọt vào response/row/audit; (c) repo enable-file vẫn spawn; (d) `restarts` lệch số row `restart`; (e) 404/409 trả 200 hoặc ghi một phần; (f) UI thêm component ngoài `apps/desktop-ui/src/ui`.
- Cổng (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_mcp_connections.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`. UI: `npm run typecheck --prefix apps/desktop-ui`; không sửa `apps/desktop-ui/tests/app_shell.test.ts`.
