---
id: F-093
name: Agent Profile Registry
slug: agent-profile-registry
module-id: M-028
status: proposed
classification: local
priority: high
created: 2026-12-19T02:56:11Z
last-updated: 2026-12-21T04:06:25Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/profiles.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/llm/adapter.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/settings/store.py
  - services/agent-orchestrator/app/api/settings_router.py
  - services/agent-orchestrator/app/api/agents_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_agent_profiles.py
  - services/agent-orchestrator/tests/test/test_agent_profiles_api.py
---
# Feature: Agent Profile Registry

## Description

F-093 đưa cấu hình hành vi của từng role agent ra khỏi hằng số hard-code trong mã (hiện `temperature=0.0` cố định ở `app/llm/adapter.py:283-290`, prompt cố định ở `test_architect.py:30`/`browser_coder.py:57`) thành một **settings key có kiểu** `agents.profiles` (object, default `{}`, non-secret): map role → profile gồm `prompt_id`, `prompt_version`, `temperature`, `max_tokens_cap`, `effort_min`, `effort_max`, `skill_allowlist`, `mcp_policy_role`, `budget_tokens`. Profile được validate chặt tại biên ghi (domain đóng, từ chối field lạ và secret literal), ghi whole-map có `if_revision` qua `SettingsStore` M-015 nên tự thừa hưởng ladder scope global < workspace < project và audit row; phơi ra bằng `GET/PUT /agents/profiles` sau token gate. `AgentRuntime`/adapter áp profile hiệu lực của role cho step LLM kế tiếp; khi chưa có row nào thì effective profile trùng đúng hành vi hiện tại (payload byte-identical).

## Business Intent

Mọi tinh chỉnh chất lượng/chi phí của agent (nhiệt độ, trần token, ngân sách, skill được phép, policy MCP, prompt version) đang phải sửa mã và deploy lại; không thể tinh chỉnh theo từng project hay từng vai trò mà không rủi ro trôi hành vi. Mục đích của F-093 là biến các nút đó thành cấu hình có kiểu, có audit và theo scope, opt-in hoàn toàn (không cấu hình = hành vi cũ), đồng thời không mở thêm đường lưu secret hay thực thi mã từ dữ liệu cấu hình.

## Flow Summary

**Main:** operator gửi `PUT /agents/profiles` (map role → profile đầy đủ + `if_revision`, `scope`/`scope_id`) sau token gate → validator typed kiểm role/field/domain/secret-literal/prompt id → `SettingsStore.put` ghi 1 row `app_settings` + 1 row `app_settings_audit` trong cùng transaction → lần đọc hiệu lực tại project đi ladder M-015 (lớp sâu nhất thắng toàn map; role thiếu ⇒ default) → step LLM kế tiếp của role đọc effective profile (role gắn qua catalog/LLMFactory — OD-5) và truyền `temperature`, `max_tokens_cap`, `skill_allowlist`, `budget_tokens`, `mcp_policy_role` vào runtime/adapter; `GET /agents/profiles` trả effective map + revision + etag.

**Alternate:** fresh install hoặc chưa có row `agents.profiles` ⇒ mọi role nhận default (`temperature=0.0`, các cap/allowlist/effort/budget = `null`, `mcp_policy_role` = role catalog, prompt = default F-095) và payload gửi LLM y hệt hiện tại; runtime test cũ không gắn role ⇒ bỏ qua profile, hành vi baseline; `scope` vắng ⇒ global/`scope_id=""` như F-059.

**Error:** sai kiểu, ngoài miền (`temperature ∉ [0,2]`, `max_tokens_cap`/`budget_tokens` ngoài miền, `effort_min > effort_max`), role lạ/role tất định, field lạ (kể cả `command`/`script`/`exec`), `prompt_id`/`prompt_version` lạ, secret literal ⇒ 422 typed, 0 row `app_settings` + 0 row audit; `if_revision` lệch ⇒ 409 `stale_revision`; thiếu/sai token ⇒ 401 trước khi đọc/ghi; step vượt `budget_tokens` ⇒ typed `budget_exceeded`, 0 request ra ngoài.

## Acceptance Criteria

- AC-1 (Must): Given app dựng bằng `create_app(settings_keys=SHIPPED_SETTING_KEYS)` và chưa có row `agents.profiles` nào trong `app_settings`, when đọc `GET /settings/schema` và `GET /agents/profiles` (có token), then (a) registry khai báo `agents.profiles` type `object`, default `{}`, non-secret; `SHIPPED_SETTING_KEYS` giữ toàn bộ key hiện có + key M-028, `DEFAULT_SETTING_KEYS` vẫn `()` và `create_app()` không truyền key vẫn boot; (b) effective profile của mỗi role gọi LLM bằng default `temperature=0.0`, `max_tokens_cap=null`, `effort_min=null`, `effort_max=null`, `skill_allowlist=null`, `mcp_policy_role` = role catalog, `budget_tokens=null`, `prompt_id`/`prompt_version` = default F-095 (OD-4); (c) bước LLM kế tiếp gửi payload y hệt baseline hiện tại (`temperature: 0.0`, binding 4 field, 5 role key). [nguồn: module-brief §Purpose "profile theo vai trò trong settings có kiểu (prompt_id/version, temperature, max_tokens_cap, effort_min/max, skill_allowlist, mcp_policy_role, budget_tokens) với override theo scope + audit"; phu-luc-P8 §D F-093(1) "fresh install không settings row → effective profile y hệt hằng số hiện tại"; §A.2 "không có settings row P8 ⇒ hành vi, prompt, payload (temperature 0.0, 4 field binding, 5 role key) y hệt hiện tại."; §F "`agents.profiles` | object | `{}` | map role → profile; thiếu role ⇒ default tương thích"]
- AC-2 (Must): Given payload map role → profile gửi qua `PUT /settings/agents.profiles`/`PUT /agents/profiles` hoặc `POST /settings/validate`, when validator kiểm từng profile, then map chỉ nhận role `uses_llm=true` của catalog (`test_architect`, `optimizer`); role khác hoặc lạ → 422 `unknown_role`; field lạ kể cả `command`/`script`/`exec` → 422 `unknown_field`; `temperature` là số (không bool) trong `[0.0, 2.0]`; `max_tokens_cap` int `1..32768` hoặc `null`; `effort_min`, `effort_max` thuộc enum đóng `{minimal, low, medium, high}` hoặc `null`, nếu cả hai có thì `effort_min ≤ effort_max` theo thứ tự level; `skill_allowlist` là list string không rỗng/không trùng hoặc `null`; `mcp_policy_role` thuộc role catalog hoặc alias legacy `browser_coder`; `budget_tokens` int `≥ 1` hoặc `null`; `prompt_id`/`prompt_version` phải tồn tại trong registry F-095 (AC-14); mọi sai kiểu/miền → 422 typed (`invalid_type`/`out_of_range`/`unknown_role`/`unknown_field`/`unknown_prompt`/`unknown_prompt_version`), 0 row `app_settings` và 0 row `app_settings_audit`. [nguồn: phu-luc-P8 §D F-093(2) "giá trị ngoài miền (temperature ∉ [0,2], effort không thuộc enum) → 422 typed, không ghi"; §D F-093(3) "key lạ bị từ chối"; module-brief §Purpose "profile theo vai trò trong settings có kiểu ..."; services/agent-orchestrator/app/agents/complexity.py:20 (LEVELS đóng minimal..high)] [derived: chi tiết kiểu/miền từng field và việc giới hạn role gọi LLM — xem OD-3, OD-4]
- AC-3 (Must): Given profile chứa chuỗi giống credential thô ở bất kỳ field chuỗi/list nào (API key, JWT, password, connection string, private key — các mẫu `SecretMasker` nhận diện), when validate/ghi, then bị từ chối 422 typed `secret_literal`, 0 row `app_settings` + 0 row audit, response/lỗi/log không echo giá trị thô; schema profile không có field secret nào (`api_key`, `secret_ref`… bị từ chối như field lạ); `GET /agents/profiles`, audit row và checkpoint không chứa secret thô (leak-scan 0 hit). [nguồn: phu-luc-P8 §D F-093(3) "profile chứa literal secret → `secret_literal`"; module-brief §Purpose "Không lưu secret trong profile"; AGENTS.md "`SecretMasker` chạy trước mọi lời gọi LLM (KB-006 / ADR-006 — zero-leak outbound)"; services/agent-orchestrator/app/api/settings_router.py:49-53]
- AC-4 (Must): Given app có `SHIPPED_SETTING_KEYS` và token hợp lệ, when (a) `PUT /agents/profiles` ghi whole-map ở project scope (`scope="project"`, `scope_id=<project>`) đổi `temperature=0.3`, `max_tokens_cap=1024` cho `test_architect` với `if_revision` đúng, then 200 trả `profiles` hiệu lực + `revision` tăng 1 + `etag`, tạo đúng 1 row `app_settings` và đúng 1 row `app_settings_audit` (actor `local:operator`, `old_value_json`/`new_value_json`), lớp project thắng global/workspace theo ladder M-015 (whole-map, không trộn lớp); (b) `if_revision` lệch → 409 `stale_revision`, 0 row/0 audit; (c) thiếu/sai token → 401 trước khi đọc/ghi body; (d) `GET /agents/profiles` trả effective map + revision + etag + role liên quan và không có route ghi lẻ theo role. [nguồn: phu-luc-P8 §D F-093(2) "`PUT` project-scope đổi temperature=0.3 / max_tokens_cap cho `test_architect` → step sau dùng đúng, audit ghi 1 row"; §F "`PUT /agents/profiles` (một map/whole-map như `models.bindings`)"; module-brief §Purpose "override theo scope + audit"; services/agent-orchestrator/app/settings/store.py:154-210; services/agent-orchestrator/app/models/bindings.py:1-6]
- AC-5 (Must): Given project-scope profile của `test_architect` đặt `temperature=0.3`, `max_tokens_cap=1024`, `skill_allowlist=["S-EVIDENCE-FIRST"]`, `budget_tokens=5000`, `mcp_policy_role="test_architect"`, when một step LLM kế tiếp của role `test_architect` chạy (role lấy từ catalog — OD-5), then request tới LLM client có `temperature=0.3` (thay cho hard-code 0.0); `max_tokens` gửi đi = `min(trần baseline F-063, 1024)`; chỉ skill trong `skill_allowlist` được đưa vào prompt (skill ngoài danh sách bị loại, 0 body của nó trong prompt); tổng token step không vượt `budget_tokens` (vượt ⇒ typed `budget_exceeded`, 0 request ra ngoài); MCP call của step được policy đánh giá theo `mcp_policy_role` hiệu lực; profile cho `optimizer` áp lên step của `BrowserCoderAgent`, không áp chéo role; role không có profile hoặc runtime không gắn role ⇒ hành vi baseline (`temperature 0.0`, không cap thêm). [nguồn: module-brief §Purpose "profile theo vai trò trong settings có kiểu (prompt_id/version, temperature, max_tokens_cap, effort_min/max, skill_allowlist, mcp_policy_role, budget_tokens)"; phu-luc-P8 §D F-093(2) "step sau dùng đúng"; §C F-093 seam "`app/agents/runtime.py:606-810`"; services/agent-orchestrator/app/llm/adapter.py:283-290 `"temperature": 0.0`; services/agent-orchestrator/app/browser/browser_coder.py:229 `mcp_role="browser_coder"`]
- AC-6 (Must): Given M-028 được triển khai, when kiểm tra mã nguồn và hành vi, then không có `eval`/`exec`/`compile`/`import` động/subprocess/shell nào đọc giá trị từ profile (profile là dữ liệu trơ); đọc/ghi profile không phát sinh network/HTTP call và không thêm dependency runtime (`pyproject` dependencies không đổi); không thêm migration/bảng/cột — `app/storage/migrations.py` và `SCHEMA_VERSION` không bị M-028 sửa; 5 key `models.bindings` (`test_architect`, `analyzer`, `optimizer`, `runner_healer`, `orchestrator`) + kiểu binding 4 field + shape `{bindings, revision, etag, missing_roles}` không đổi; `WS_EVENT_NAMES` giữ 8 tên. [nguồn: module-brief §Purpose "không cho chạy mã, không đổi key models.bindings"; phu-luc-P8 §A.1 "bước migration duy nhất của P8 ... F-096 (M-029) land trước, module khác không chạm `migrations.py`"; §A.6 "Không thêm phụ thuộc runtime"; §A.2; services/agent-orchestrator/app/models/bindings.py:1-6]

## In Scope

- Settings key `agents.profiles` (object, default `{}`, non-secret) đăng ký trong `app/settings/registry.py` (tuple key M-028 ghép vào `SHIPPED_SETTING_KEYS`, không đụng `DEFAULT_SETTING_KEYS`) + validator typed đặt trước `SettingsStore.put`
- Module mới `app/agents/profiles.py`: kiểu profile, default theo role, validate (role/field/domain/secret-literal/prompt id), resolve effective profile theo ladder M-015 (project > workspace > global)
- Router mới `app/api/agents_router.py`: `GET /agents/profiles`, `PUT /agents/profiles` (whole-map + `if_revision` + `scope`/`scope_id`) sau `_require_settings_token`; một dòng `include_router` trong `app/api/server.py`
- Áp profile trong `app/agents/runtime.py` + `app/llm/adapter.py`: `temperature` (mặc định 0.0), `max_tokens_cap` (min với trần F-063), `skill_allowlist`, `budget_tokens`, `mcp_policy_role` cho step gắn role
- Đơn vị `effort_min`/`effort_max`: chỉ validate/lưu/phơi trong effective profile (clamp thuộc F-101/M-030)
- Giữ nguyên tuyệt đối hành vi mặc định, 5 key `models.bindings`, 0 DDL, 0 dependency mới

## Out of Scope

- Không lưu secret/credential trong profile, không field secret, không đọc/ghi secret store từ profile (M-016/M-014 sở hữu provider/credential)
- Không thực thi mã từ profile (0 eval/exec/compile/import/subprocess); không thêm route ghi lẻ theo role
- Không clamp/áp `effort_min`/`effort_max` vào quyết định effort (F-101/M-030 sở hữu); không ghi usage/cost (F-096/M-029); không migration v8 (F-096)
- Không đổi 5 key `models.bindings`, shape `GET /models/bindings`, `WS_EVENT_NAMES`; không đổi cách dựng `user` message; không thêm UI
- Không sửa module đã phát hành ngoài seam nêu; không copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator cục bộ (desktop session, có token TM-1) | read/write | `GET/PUT /agents/profiles` sau `_require_settings_token`; audit actor `local:operator` |
| `SettingsStore`/`RegistryCatalog` (M-015) | owner storage | Ladder scope, CAS revision/ETag, 1 audit row/write; refusal 0 row |
| `LLMFactory`/`AgentRuntime` (M-004/M-016) | read | Đọc effective profile theo role đã gắn; không ghi settings |
| `TestArchitect` (role `test_architect`), `BrowserCoderAgent` (role `optimizer`) | consume | Nhận `temperature`/`max_tokens_cap`/`skill_allowlist`/`budget_tokens`/`mcp_policy_role` hiệu lực của role mình |
| Caller chưa xác thực | none | 401 trước khi đọc/ghi body |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `agents.profiles` (settings row) | object default `{}`; key = role gọi LLM; value = profile; non-secret; lưu trên `app_settings`, mỗi write 1 row `app_settings_audit` |
| AgentProfile | `prompt_id: str|null`, `prompt_version: str|null`, `temperature: number [0,2]` default 0.0, `max_tokens_cap: int 1..32768|null`, `effort_min: enum|null`, `effort_max: enum|null`, `skill_allowlist: list[str]|null`, `mcp_policy_role: str|null` (default catalog role), `budget_tokens: int ≥1|null` |
| EffectiveProfile | Kết quả resolve theo ladder M-015 (lớp sâu nhất thắng toàn map) + default khi thiếu role, kèm nguồn/lớp + revision/etag để test |
| Profile refusal | Lỗi typed (`unknown_role`, `unknown_field`, `secret_literal`, `invalid_type`, `out_of_range`, `unknown_prompt`, `unknown_prompt_version`, `stale_revision`) — không tạo row |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | `agents.profiles` object default `{}` non-secret; PUT whole-map + `if_revision`; override theo ladder M-015 (lớp sâu nhất thắng toàn map); 1 audit row/write, refusal 0 row | settings/API | module-brief §Purpose "override theo scope + audit"; phu-luc-P8 §F; store.py:154-210 |
| BR-2 | Domain profile đóng (role `uses_llm=true`, field lạ bị từ chối, `temperature ∈ [0,2]`, `max_tokens_cap 1..32768|null`, `effort_min ≤ effort_max` trong enum `minimal..high`, `skill_allowlist` list string|null, `mcp_policy_role` ∈ catalog+alias, `budget_tokens ≥1|null`, `prompt_id/version` ∈ registry) | profile | module-brief §Purpose; phu-luc-P8 §D F-093(2)(3); complexity.py:20 |
| BR-3 | Không secret trong profile: credential literal → `secret_literal` 422; không có field secret; leak-scan 0 secret thô | profile/audit/checkpoint | module-brief §Purpose "Không lưu secret trong profile"; AGENTS.md/ADR-006; settings_router.py:49-53 |
| BR-4 | Không thực thi mã từ profile: giá trị là dữ liệu trơ, 0 eval/exec/compile/import/subprocess; runtime chỉ đọc giá trị đã validate | runtime/adapter | module-brief §Purpose "không cho chạy mã"; phu-luc-P8 §D F-093(3) |
| BR-10 | Back-compat: không row P8 ⇒ hành vi/prompt/payload (`temperature 0.0`, 4 field binding, 5 role key) y hệt hiện tại; M-028 không migration/dependency mới | cross-cutting | phu-luc-P8 §A.1-§A.2, §A.6, §F |

## Testing Strategy

Test bắt buộc (phu-luc-P8 §G): `services/agent-orchestrator/tests/test/test_agent_profiles.py` (validate domain/secret/effective profile + runtime áp `temperature`/`max_tokens_cap`/`skill_allowlist`/`budget_tokens` qua `ScriptedLLM`/client loopback) và `services/agent-orchestrator/tests/test/test_agent_profiles_api.py` (settings key, `GET/PUT /agents/profiles`, 401, 409 stale, audit 1 row, 0 row khi refusal). Lệnh (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_agent_profiles.py tests/test/test_agent_profiles_api.py -q`; lint `python -m ruff check app tests` (cwd `services/agent-orchestrator`); bất biến `python scripts/check_layers.py` (cwd `.`); gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Golden snapshot "mặc định = hành vi cũ": không settings row → payload gửi LLM (`temperature: 0.0`, binding 4 field, 5 role key) byte-identical; leak-scan secret literal trong response/audit/checkpoint; spy chứng minh 0 subprocess/eval và 0 network khi đọc/ghi profile. Không gọi model thật, không gọi mạng. (QA wave 1 có thể mở rộng chi tiết.)
