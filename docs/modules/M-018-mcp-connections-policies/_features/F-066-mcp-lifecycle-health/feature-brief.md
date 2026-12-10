---
id: F-066
name: Lifecycle & Health Integration
slug: mcp-lifecycle-health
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
  - services/agent-orchestrator/app/mcp/runtime.py
  - services/agent-orchestrator/app/extensions/mcp/registry.py
  - services/agent-orchestrator/app/extensions/mcp/process.py
  - services/agent-orchestrator/app/extensions/loader.py
  - services/agent-orchestrator/tests/test/test_mcp_lifecycle.py
---
# Feature: Lifecycle & Health Integration

## Description

F-066 nối bản ghi kết nối (F-064) và luật sử dụng tool (F-065) vào **vòng đời tiến trình** đã có: `McpRegistry.start(specs, *, enabled=...)` là cửa spawn duy nhất (`app/extensions/mcp/registry.py:141`), `process.py` giữ trần restart 3, backoff lũy thừa và `kill_tree` (`app/extensions/mcp/process.py:34,89`), `McpLifecycle` giữ hai server bundled (`app/mcp/lifecycle.py:38`). Feature này thêm ba thứ mà registry hiện chưa có: (a) **cổng điều kiện** — chỉ spawn khi opt-in *và* `when` của policy thoả, ngược lại 0 tiến trình; (b) **hệ quả của trần restart** — chạm trần thì kết nối bị `disable` bền (ghi qua settings store) và ghi audit, để lần boot sau không thử lại; (c) **phơi trạng thái** qua block `mcp` của `/healthz` (`app/api/server.py:292-303`) mà không thêm WS event (giữ `WS_EVENT_NAMES` 8 tên, `app/api/events.py:31-40`).

## Business Intent

Một MCP server hỏng phải **dừng gây hại**: không để crash-loop đốt CPU vô hạn, không để tiến trình mồ côi sống sau khi người dùng bấm stop hay tắt app, và phải nói được cho người dùng biết nó đang ở trạng thái nào. Đồng thời việc "chỉ chạy khi thật cần" phải kiểm chứng được bằng số tiến trình thực tế, không bằng log — đây là ranh giới an toàn giữa "khai báo" và "đang chạy mã trên máy".

## Flow Summary

Main: boot → đọc danh sách spec đã chuẩn hoá + tập `enabled` + policy `when` → với mỗi kết nối thoả **cả hai** điều kiện: spawn, probe, nạp tool, ghi `state="running"`; không thoả: 0 tiến trình, `state="declared"` + `reason` (`opt_in_required`/`condition_unmet`). Alternate: server chết không phải do stop → `_restart_or_fail` backoff lũy thừa, mỗi lần một row audit `restart`; tới trần (`restart.max_restarts`, clamp ≤ 3) → `_fail`: bỏ tool, `state="failed"`, ghi audit `failed/restart_cap`, và ghi `enabled=false` qua `SettingsStore`. Error: spawn lỗi (`spawn_failed`) nêu `error` class chứ không nêu argv/env; stop quá `grace_s` → kill cây (`kill_tree`), không ném lỗi.

## Acceptance Criteria

- F-066-AC-1 (Must): Given mot ket noi khai bao nhung `enabled=false`, hoac `enabled=true` ma `when` cua policy khong thoa, when service boot, then **0 tien trinh con** duoc tao cho ket noi do (kiem bang PID that, khong bang log) va `/healthz` bao `state="declared"` kem `reason` `opt_in_required`/`condition_unmet`; khi ca hai dieu kien thoa thi dung 1 tien trinh. [nguồn: "F-066: điều kiện không thoả -> 0 tiến trình"]
- F-066-AC-2 (Must): Given mot server crash lien tuc, when so lan restart cham tran (`restart.max_restarts`, clamp toi da 3), then ket noi bi dan sang `disable`: `state="failed"`, `enabled=false` ben vung qua restart service, dung 1 row `plugin_audit` `failed`/`restart_cap`, khong con tool nao cua no, va lan boot ke tiep spawn 0 tien trinh; o lan restart thu `tran-1` server van `running` va `enabled=true`. [nguồn: "crash-loop chạm trần -> disable + audit"]
- F-066-AC-3 (Must): Given mot server dang chay co tien trinh con (grandchild), when goi stop (route hoac shutdown), then ca PID cha va PID con deu khong con song trong `grace_s=3.0`, khong co tien trinh mo coi, va start lai ngay sau do thanh cong (khong bi ket slot). [nguồn: "stop kill cả cây tiến trình"; `app/extensions/mcp/process.py:89`; ADR-012 §Method]
- F-066-AC-4 (Must): Given mot ket noi `enabled=true` dang `failed`, when goi `GET /healthz`, then HTTP van 200, block `mcp` co them muc cho tung ket noi custom (`id`, `state`, `restarts`, `reason`) ben canh hai server bundled, va `status` chuyen `"degraded"` chi khi co it nhat mot ket noi dang bat ma `failed` — khong co ket noi nao thi `status` nhu truoc. [nguồn: "mcp": `app.state.mcp.status()` (`app/api/server.py:301`); ADR-012 §Consequences — healthz additive]
- F-066-AC-5 (Must): Given mot manifest khai `restart.max_restarts=9` va `backoff_ms=100`, when server crash lien tuc, then so lan restart thuc te khong vuot 3 (clamp), moi lan mot row audit `restart` voi so thu tu tang dan, va backoff nam trong 500–30000 ms voi lan sau ≥ lan truoc (luy thua, khong bang phang). [nguồn: "trần restart 3 + backoff" (ADR-012 §Decision); `app/extensions/mcp/process.py:34,39,47`; `app/extensions/mcp/registry.py:326-346`]
- F-066-AC-6 (Must): Given moi chuyen trang thai cua M-018 (bat/tat, running/failed, restart), when theo doi WS, then `WS_EVENT_NAMES` van dung 8 ten va khong co ten moi; thay doi do operator gay ra chi phat `settings.changed`, con chuyen trang thai do health khong phat event nao. [nguồn: "WS_EVENT_NAMES stays 8" (work order §Decided inputs); `app/api/events.py:30-40`]
- F-066-AC-7 (Must): Given hai server bundled (`qa-runner-mcp`, `qa-workspace-mcp`) co trong `QA_RUNNER_MCP_BIN`/`QA_WORKSPACE_MCP_BIN`, when boot cung luc voi 2 ket noi custom da bat, then ca bon deu chay, bundled **khong** doi hoi opt-in, khong bi tinh vao tran 2 cua custom, va moi server chi spawn dung 1 lan (khong double-spawn do hai duong khoi dong). [nguồn: "hai server bundled không thuộc opt-in" (`app/mcp/lifecycle.py:1-6,51`); `app/extensions/mcp/registry.py:28-29`]

## In Scope

- Cổng spawn theo điều kiện (`enabled` ∧ `when`), báo `reason` cho từng kết nối không spawn.
- Hệ quả trần restart: `disable` bền qua settings store + row audit `failed/restart_cap`; đếm restart và backoff dùng `clamp_restarts`/`clamp_backoff`/`kill_tree` sẵn có.
- Mở rộng additive block `mcp` của `/healthz` (không đổi mã HTTP, không đổi shape cũ) và đọc trạng thái đó ở tab `tools` (F-064-AC-7).
- Ghép hai đường khởi động (bundled `McpLifecycle` + custom `McpRegistry`) sao cho không double-spawn.

## Out of Scope

- Đăng ký/validate manifest và route danh sách kết nối (F-064); rule `allow`/`deny`/`when`/`max_calls`/`simulate` (F-065).
- Viết lại `McpRegistry`, `process.py`, `McpLifecycle`; thay crate `qa-supervisor` hay gọi nó từ Python (ADR-012: chỉ `process.py` đổi nếu M-005 expose helper).
- WS event mới, đổi tên/ số lượng `WS_EVENT_NAMES`; metrics/Prometheus; auto-heal ngoài restart backoff; giám sát tài nguyên (CPU/RAM) của tiến trình con.
- Sửa `apps/desktop-ui/tests/app_shell.test.ts`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator (người dùng cục bộ, Q-04) | read/write | start/stop/disable qua route TM-1; thấy lý do trong `/healthz` |
| `McpRegistry` / `McpLifecycle` | internal | cửa spawn duy nhất; không có caller nào khác được spawn |
| F-064 (reader) | read | đọc `state`/`restarts`/`reason` để hiển thị |
| F-065 (reader) | read | cần `when` đã thoả trước khi tool được tính |

## Entities

| Entity | Fields | Constraint |
|---|---|---|
| ConnectionState | id, state, reason, restarts, last_error | `state ∈ {declared, starting, running, failed, stopped}`; `reason` đóng: `opt_in_required`, `condition_unmet`, `spawn_failed`, `restart_cap`, `not_started` |
| RestartPolicy (đọc) | max_restarts, backoff_ms | clamp `max_restarts ≤ 3`, `backoff_ms` 500–30000 (`app/extensions/mcp/process.py:34-54`) |
| AuditRow (plugin_audit, đọc/ghi) | event, target, decision, level | `event ∈ {restart, failed}`; `decision="failed"` khi `restart_cap` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F066-1 | Spawn chỉ khi `enabled=true` **và** `when` của policy thoả; ngược lại 0 tiến trình, có `reason` | spawn gate | seed §D F-066; ADR-012 |
| BR-F066-2 | Chạm trần restart ⇒ `disable` bền + 1 row audit `failed/restart_cap`; lần boot sau không thử lại | crash-loop | seed §D F-066; `app/extensions/mcp/registry.py:362-384` |
| BR-F066-3 | Trần restart 3, backoff lũy thừa có clamp; stop/shutdown kill cả cây tiến trình, không orphan | process | ADR-012 §Decision/§Method |
| BR-F066-4 | `/healthz` mở rộng additive: vẫn HTTP 200, giữ block `mcps` của bundled; không thêm WS event (`WS_EVENT_NAMES` = 8) | health/contract | `app/api/server.py:292-303`; `app/api/events.py:30-40` |
| BR-F066-5 | Trạng thái do health không được ghi vào settings store (chỉ `disable` khi chạm trần mới ghi) | state split | ADR-015 §2 (derived) |

## Testing Strategy

- File mới: `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py`; tái dùng `tests/test/test_ext_mcp_registry.py` (các oracle PID thật đã có) và test `/healthz` hiện hành.
- Bắt buộc: opt-in tắt ⇒ 0 PID; `when` sai ⇒ 0 PID; `when` đúng ⇒ 1 PID; crash-loop 4 lần ⇒ 3 restart + `failed` + `enabled=false` + boot sau 0 PID; `max_restarts=9` bị clamp 3; stop ⇒ cha + con mất PID trong 3 s, start lại OK; `/healthz` 200 + `status` degraded đúng điều kiện; `event_names` == 8; 4 tiến trình (2 bundled + 2 custom) đều chạy, không double-spawn.
- **Đối chứng âm (mỗi nhóm):** (a) điều kiện sai vẫn spawn (hoặc `when` sai mà vẫn có tool); (b) chạm trần mà vẫn restart hoặc vẫn `enabled=true` sau boot; (c) grandchild còn sống sau stop / slot bị kẹt; (d) `/healthz` trả 500 hoặc `status` sai khi không có kết nối lỗi; (e) backoff ngoài 500–30000 hoặc bằng nhau; (f) WS event thứ 9 xuất hiện; (g) bundled bị bắt opt-in hoặc bị đếm vào trần 2, hoặc bị spawn hai lần.
- Cổng (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_mcp_lifecycle.py tests/test/test_ext_mcp_registry.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`.
