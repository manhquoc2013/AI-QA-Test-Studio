---
id: F-065
name: Usage Condition Policy
slug: mcp-usage-policy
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
  - services/agent-orchestrator/app/mcp/policy.py
  - services/agent-orchestrator/app/mcp/gateway.py
  - services/agent-orchestrator/app/mcp/globs.py
  - services/agent-orchestrator/app/api/mcp_policy_router.py
  - services/agent-orchestrator/tests/test/test_mcp_policy.py
---
# Feature: Usage Condition Policy

## Description

F-065 là **bộ lọc điều kiện sử dụng tool** trên các MCP server đã đăng ký ở F-064: một policy gồm các rule `when`/`then` (áp cho `allow` hoặc `deny` trên một tập glob tên tool, tuỳ chọn kèm `max_calls`), được lưu là giá trị của một key có kiểu trên settings store M-015 — không bảng riêng, schema ladder giữ nguyên v6 (`app/storage/migrations.py:36`). Một **evaluator duy nhất** quyết định mỗi tool có hiện ra với agent hay không và có được gọi hay không; nó phục vụ cả đường runtime (danh sách tool đưa cho agent) và đường `simulate` (xem trước kết quả), nên lý do bị chặn luôn giải thích được. `deny` thắng `allow`; điều kiện `when` không thoả thì tool **vắng** chứ không phải "hiện nhưng gọi lỗi". Kết quả tool đi vào request LLM phải qua `SecretMasker` trước khi ra khỏi tiến trình (ADR-006).

## Business Intent

Một MCP server có thể phơi ra hàng chục tool, trong đó chỉ vài tool an toàn cho từng vai trò agent (`test_architect`, `analyzer`, `optimizer`, `runner_healer`, `orchestrator`). Người dùng cần nói được "vai trò X chỉ được dùng tool Y, tối đa N lần, và chỉ khi điều kiện Z đúng" — và cần **thấy trước** hệ quả của luật đó trước khi chạy thật, cùng một cách hiểu với runtime. Nếu `simulate` và runtime lệch nhau, người dùng mất niềm tin vào chính bộ luật an toàn của mình.

## Flow Summary

Main: `PUT /mcp/policy` với `{rules: [...], if_revision}` → validate (field đóng, `then ∈ {allow, deny}`, glob hợp lệ, `max_calls ≥ 1`, id rule duy nhất) → `SettingsStore.write` → 200 + `revision`, `settings.changed` sau commit. Runtime: agent xin danh sách tool → evaluator chạy từng tool `connection:tool` với context `{role, run_id}` → tool chỉ có trong danh sách khi có rule `allow` khớp, không rule `deny` nào khớp, `when` thoả và budget còn; gọi vượt `max_calls` bị từ chối kèm `reason="max_calls"`. Alternate: `POST /mcp/policy/simulate` với cùng context trả `{tool, decision, reason, rule_id}` cho từng tool mà **không** spawn, không tiêu budget, không ghi gì. Error: 422 `unknown_field`/`invalid_glob`/`invalid_rule_id`/`duplicate_rule_id`/`invalid_max_calls`, 409 revision cũ, 401 thiếu token — 0 row, 0 audit.

## Acceptance Criteria

- F-065-AC-1 (Must): Given registry MCP da khai key policy, when `PUT /mcp/policy` voi mot rule hop le roi restart service, then policy doc lai dung byte-json da ghi, `PRAGMA user_version` van la 6, `migrations.py` khong doi, va moi lan ghi phat `settings.changed` sau commit kem 1 row audit; payload co field la hoac `then` ngoai {allow, deny} bi tu choi 422 (`unknown_field`, `invalid_rule`). [nguồn: "Provider, binding, policy, ngưỡng reasoning đều là giá trị JSON có schema của key — không bảng riêng, nên các module sau không chạm `migrations.py`." (ADR-015 §2); "Một migration v6 duy nhất cho cả P6" (ADR-015 §1)]
- F-065-AC-2 (Must): Given mot tool khop ca mot rule `allow` va mot rule `deny` (hoac `deny` rong hon), when evaluator chay va khi agent xin tool, then tool **khong** co trong danh sach, quyet dinh la `deny` kem `rule_id` cua rule `deny`, va khong co loi goi nao toi server. [nguồn: "F-065: deny thắng allow"]
- F-065-AC-3 (Must): Given mot rule `allow` co `when: {role: [runner_healer]}` cho tool `qa-runner:run`, when context la `role=test_architect`, then tool vang hoan toan khoi danh sach runtime va khoi `simulate` (khong phai hien ra roi bao loi), va khi `role=runner_healer` thi tool co mat. [nguồn: "điều kiện `when` không thoả -> tool vắng"]
- F-065-AC-4 (Must): Given mot corpus fixture (policy, context, tool) gom ca allow/deny/when/budget, when so sanh quyet dinh cua `POST /mcp/policy/simulate` voi quyet dinh cua duong runtime (`GET /mcp/tools` va cong chan goi), then moi dong trung khop ca `decision` lan `reason` lan `rule_id` — cung mot evaluator, khong hai ban cai. [nguồn: "`simulate` và runtime dùng cùng evaluator"]
- F-065-AC-5 (Must): Given mot rule `allow` co `max_calls: 3` trong cung `run_id`, when goi tool lan 1/2/3/4, then ba lan dau duoc phep, lan thu 4 bi tu choi kem `reason="max_calls"` va `rule_id`, tool van co trong danh sach; `simulate` khong lam giam budget va mot `run_id` moi khoi phuc budget. [nguồn: "rule when/then, deny-wins, lọc list_tools, max_calls, simulate" (module-brief.md dòng 23)]
- F-065-AC-6 (Must): Given mot ket noi da bat nhung chua co policy nao khop, when agent xin danh sach tool, then danh sach rong va `simulate` tra `reason="no_policy"`; de mo het phai khai mot rule `allow` tuong minh voi glob `"*"` — khong co che do "mac dinh cho phep". [derived: module-brief "agent chỉ dùng những tool đã được phép" — default-deny là cách đọc duy nhất giữ được câu đó; product owner có thể lật sang default-allow]
- F-065-AC-7 (Must): Given mot tool tra ve payload chua chuoi trong giong API key/JWT/password, when payload do vao request LLM, then payload da qua `mask()` va chuoi goc khong xuat hien trong request, log hay evidence; test tren ca duong `simulate` lan duong goi that. [nguồn: "SecretMasker chạy trước mọi lời gọi LLM" (AGENTS.md, KB-006/ADR-006); `app/security/secret_masker.py:121,130`]

## In Scope

- Policy record (rules `when`/`then`/`tools`/`max_calls`) dạng giá trị key có kiểu ở ba scope; CRUD qua `SettingsStore` (validate → row + audit → `settings.changed`).
- Một evaluator dùng chung cho runtime và `simulate`; glob trên `connection:tool`; `deny` thắng `allow`; `when` không thoả ⇒ tool vắng; budget `max_calls` theo `run_id`.
- Route `GET/PUT /mcp/policy`, `POST /mcp/policy/simulate`, `GET /mcp/tools` sau cổng token TM-1; response `simulate` nêu `decision`/`reason`/`rule_id` cho từng tool.
- Cổng mask `mask()` ở biên payload tool → request LLM.

## Out of Scope

- Đăng ký/bật/tắt kết nối (F-064), spawn/health/restart/kill (F-066).
- Bộ luật rule gate của extension (`app/extensions/rules.py`, `pattern`/`paths` của manifest `kind="rule"`) — khác cơ chế, không dùng chung.
- Ngôn ngữ điều kiện tổng quát (biểu thức, regex trên tham số tool), policy theo từng tham số, quota toàn cục theo ngày, RBAC (Q-04).
- Bảng DB riêng cho policy, migration mới; sửa `apps/desktop-ui/tests/app_shell.test.ts`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator (người dùng cục bộ, Q-04) | write | `PUT /mcp/policy` qua Bearer TM-1; chỉ operator sửa luật |
| agent runtime (5 role) | read/use | chỉ thấy tool đã được allow và gọi trong budget; không sửa policy |
| F-066 (reader) | read | đọc rule `when` của kết nối để quyết định có spawn |
| M-020/F-072 (UI) | read/write | cùng route, không có đường ghi riêng |

## Entities

| Entity | Fields | Constraint |
|---|---|---|
| ToolPolicy | version, rules[] | mỗi `id` rule duy nhất trong danh sách; `then ∈ {allow, deny}` |
| PolicyRule | id, when{role?, connection?}, then, tools[], max_calls? | `when` bỏ trống = luôn áp; `tools` là glob trên `connection:tool`; `max_calls ≥ 1` khi có |
| ToolDecision | connection, tool, decision, reason, rule_id | `decision ∈ {allow, deny}`; `reason` đóng: `denied_by_rule`, `when_unmet`, `no_policy`, `max_calls`, `not_declared` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F065-1 | Policy là giá trị key có kiểu trong `app_settings`; không bảng mới, không `migrations.py`, schema ở v6 | storage | ADR-015 §1/§2 |
| BR-F065-2 | `deny` thắng `allow` khi cùng khớp một tool | evaluator | seed §D F-065 |
| BR-F065-3 | Một evaluator duy nhất phục vụ `simulate` và runtime; không nhánh nào tự cài lại luật | evaluator | seed §D F-065 |
| BR-F065-4 | `when` không thoả ⇒ tool vắng khỏi danh sách (không phải hiện rồi lỗi khi gọi) | evaluator | seed §D F-065 |
| BR-F065-5 | Không có policy ⇒ 0 tool (default-deny); mở hết phải bằng rule `allow` glob `"*"` tường minh | evaluator | module-brief (derived) |
| BR-F065-6 | Payload tool đi vào request LLM phải qua `mask()` trước khi rời tiến trình | outbound | ADR-006; KB-006 |

## Testing Strategy

- File mới: `services/agent-orchestrator/tests/test/test_mcp_policy.py`.
- Bắt buộc: ma trận allow/deny cùng khớp (deny thắng), `when` role đúng/sai, glob `*`/tiền tố/không khớp, `max_calls` biên 0/1/3/4 và ranh giới `run_id`, `simulate` không side-effect, `simulate` == runtime trên cùng fixture, policy rỗng ⇒ 0 tool, field lạ/`then` sai ⇒ 422, 409 stale, `PRAGMA user_version` == 6 sau toàn bộ chuỗi thao tác.
- **Đối chứng âm (mỗi nhóm):** (a) allow thắng deny; (b) tool `when` sai vẫn hiện; (c) `simulate` và runtime lệch nhau ở ≥ 1 dòng; (d) lần gọi thứ `max_calls+1` vẫn chạy; (e) `simulate` tiêu budget hoặc spawn tiến trình; (f) policy rỗng mà tool vẫn hiện; (g) key thô trong request/log; (h) một bước migration mới xuất hiện.
- Cổng (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_mcp_policy.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py`.
