---
id: F-126
name: "Usage & Cost Ledger by Routing Tier"
slug: usage-tier-cost-ledger
module-id: M-029
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:13Z"
last-updated: "2026-12-22T11:05:00Z"
locked-fields: []
version: 3
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/llm/usage.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/app/models/pricing_catalog.py
  - services/agent-orchestrator/app/api/usage_router.py
  - services/agent-orchestrator/tests/test/test_usage_tier_ledger.py
---

# Feature: Usage & Cost Ledger by Routing Tier

## Description

F-126 mở rộng ledger `llm_usage` của M-029 (F-096) để mỗi row mang thêm **tier routing** của lượt gọi (cạnh `role`/`model`/`provider_id` đã có) và bổ sung hàm tổng hợp tín hiệu chấm điểm theo cặp `(role, model)` trong `app/llm/usage.py` (`role_model_stats`): `cost_per_token`, `error_rate`, kèm `calls`, `failed_calls`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd` và phân tách/truy vấn theo tier (`tiers`). Cost vẫn tính lúc đọc từ catalog giá F-097 (OD-2, `Decimal` chính xác, `null` khi thiếu giá); tier là nhãn phân loại ngắn do router truyền vào (`str`), chuẩn hoá qua `normalize_tier` với mặc định `DEFAULT_TIER = "unassigned"` cho caller cũ, và là dữ liệu không chứa prompt/response/secret.

## Business Intent

Engine gợi ý cấu hình model (M-034/F-113) cần chấm điểm từng cặp `(role, model)` theo `cost_per_token` và `error_rate` lấy từ ledger — nhưng ledger hiện chỉ ghi `role`/`model`/token/`status`, chưa có tier routing và chưa có bảng tổng hợp theo cặp. F-126 biến ledger M-029 thành nguồn tín hiệu chuẩn, chính xác và không đoán giá cho việc xếp hạng/gợi ý đổi model theo tầng, mà không đổi hành vi hiện có khi không có tier.

## Flow Summary

- **Main:** một lượt gọi LLM có `CallContext(role, tier)` (router M-034/F-112 / role catalog M-028/F-125 truyền tier dạng `str`, ví dụ `"2"`; caller cũ không truyền ⇒ `None` → `unassigned`) → `LedgeredClient` ghi 1 row `llm_usage` kèm `tier` khi bảng đã có cột `tier` (16 cột), else 15 cột hiện có → engine chấm điểm M-034/F-113 gọi `role_model_stats(conn, *, project_id, run_id, role, tier, catalog)` trong `app/llm/usage.py` → nhận list entry từng `(role, model)` có `cost_usd`, `cost_per_token`, `error_rate`, `tiers` → ghép `quality` (M-030) để xếp hạng/gợi ý.
- **Alternate:** caller không truyền tier, row cũ hoặc DB head hiện tại (v10, `llm_usage` 15 cột chưa có `tier`) ⇒ mọi đọc coi tier là `"unassigned"`, ghi row vẫn 15 cột hiện có (0 mất row); nhóm có tổng token = 0 ⇒ `cost_per_token = null`; filter không khớp row nào ⇒ danh sách rỗng `[]`; row 0 token đóng góp cost 0 kể cả model không có giá.
- **Error:** tier không phải chuỗi/rỗng/không khớp `^[a-z0-9][a-z0-9_-]{0,31}$` ⇒ lưu `"unassigned"` (không ném lỗi); nhóm có row mang token mà model không có giá ⇒ cả `cost_usd` và `cost_per_token` của nhóm là `null` (không đoán, không bỏ qua âm thầm); filter lạ ⇒ `[]`, không 500; lỗi ghi ledger ⇒ chỉ log, không đổi kết quả call; DB thiếu cột `tier` ⇒ không ném lỗi, không mất row.

## Acceptance Criteria

- **AC-19 (Must):** Given một lượt gọi LLM trong step runtime qua `LedgeredClient` với `CallContext` có `role` và `tier`, when ghi row `llm_usage`, then `CallContext` và `UsageRow` có thêm field `tier: str | None = None` ở cuối (không phá constructor vị trí/từ khóa cũ; `LedgeredClient._record` copy `tier` từ context), row lưu cột `tier` = `normalize_tier(row.tier)` (chỉ nhận `str`, trim + lowercase, fullmatch `^[a-z0-9][a-z0-9_-]{0,31}$`, tối đa 32 ký tự; `None`/rỗng/`int`/`bool`/không khớp ⇒ `DEFAULT_TIER = "unassigned"`, idempotent), `role` giữ nguyên quy tắc hiện có (role canonical hoặc `"unassigned"`), vẫn đúng 1 row mỗi provider call (kể cả retry/fallback), và lỗi ghi ledger vẫn chỉ log không đổi kết quả call. M-034/F-112 phải truyền tier dạng `str` (ví dụ `str(tier)` từ số 0–4 của F-125). [nguồn: phu-luc-P9 §2 `M-029/F-126` "`app/llm/usage.py`: gắn tier/role vào ledger; tổng hợp `cost_per_token`, `error_rate` theo (role, model) cho chấm điểm"; report §5 "**Thu thập tín hiệu:** mỗi lượt gọi ghi vào usage ledger (M-029): token, cost, parse error, verdict (M-030) — dữ liệu này **đã có sẵn**."; `app/llm/usage.py:43-118,148-186`]

- **AC-20 (Must):** Given head schema hiện tại là `SCHEMA_VERSION = 10` (`migrations.py:39`) và bước v10 (`_V10_DDL`, `migrations.py:656-675`, chủ sở hữu duy nhất M-002/F-106) chỉ tạo `test_suites`/`suite_cases`, chưa có cột `tier` trên `llm_usage`, when F-126 cần cột `tier`, then DDL F-126 khai báo cho M-002/F-106 ở bước additive kế tiếp (ví dụ v10→v11) là `ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'` và `CREATE INDEX idx_llm_usage_role_model_created ON llm_usage(role, model, created_at)`; F-126 không sửa `migrations.py`; trên DB đã có cột `tier` (bề mặt 16 cột) row ghi đủ 16 cột; trên DB chưa có cột `tier` (head hiện tại v10, 15 cột) ledger vẫn ghi row với 15 cột hiện có, không ném lỗi, không mất row, và mọi hàm đọc coi tier của các row đó là `"unassigned"`; chạy lại `migrate()` trên DB đã ở head vẫn no-op. [nguồn: phu-luc-P9 §4 "`app/storage/migrations.py` | `M-002/F-106` | **Chỉ một lane** được chạm; mọi bảng P9 (tối thiểu `test_suites`, `suite_cases`) phải gom vào **một bước v9→v10** trước khi F-106 land — BA/design của M-032/M-033/M-034/M-035 phải chốt nhu cầu bảng trước đó"; phu-luc-P9 §6.1 "Migration là v9→v10, không phải v9."; `app/storage/migrations.py:39,507-547,656-675`]

- **AC-21 (Must):** Given các row `llm_usage` (có hoặc không có cột `tier`) và catalog giá, when gọi `role_model_stats(conn, *, project_id=None, run_id=None, role=None, tier=None, catalog=PRICING_CATALOG)` (keyword-only, trả `list[RoleModelStats]` dict thường), then trả một entry cho mỗi cặp `(role, model)` quan sát được, sắp xếp tăng dần theo `(role, model)`, mỗi entry gồm `role`, `model` (nhãn rỗng/NULL ⇒ `"unassigned"`), `calls`, `failed_calls`, `error_rate`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `cost_per_token`, `tiers` (dict nhãn tier đã chuẩn hoá khi đọc → số call, key sắp xếp, gồm `"unassigned"`); các tổng khớp SUM/COUNT từng row cộng trong Python (không dùng SQLite `SUM`/`COUNT`/`GROUP BY` — SEC-M029-C2, an toàn INT64_MAX×2); ngữ nghĩa filter giống `summary()` (`project_id` join `execution_runs` và loại row `run_id` NULL; filter rỗng/absent bị bỏ qua; tham số bind SQL, khớp chính xác `role`/`run_id`; `tier` bind nguyên văn giá trị lưu — không chuẩn hoá — khi có cột, còn DB 15 cột thì `tier="unassigned"` giữ mọi row và giá trị `tier` khác ⇒ `[]`); không có row khớp filter ⇒ danh sách rỗng `[]`, không ném lỗi với filter lạ. [nguồn: phu-luc-P9 §2 `M-029/F-126` "tổng hợp `cost_per_token`, `error_rate` theo (role, model) cho chấm điểm"; report §4.5 "(3) tra usage/cost ledger (M-029) theo (role, model)" và "Chấm điểm mỗi cặp (role, model) theo 3 chỉ số có sẵn: `cost_per_token` (M-029 ledger), `error_rate` (parse fail/verdict fail), `quality` (verdict từ M-030) → xếp hạng → sinh **gợi ý**"; `app/llm/usage.py:264-379`]

- **AC-22 (Must):** Given các row của một cặp `(role, model)` có `tokens_in`/`tokens_out` và catalog giá, when tính `cost_usd` và `cost_per_token`, then `cost_usd` là tổng cost từng row bằng `Decimal` chính xác (`tokens_in/1e6*input + tokens_out/1e6*output`, xuất float JSON; cost không lưu cột, tính lúc đọc — OD-2) — ví dụ giá `2/8 USD/Mtok`, usage `1000/500` ⇒ `cost_usd = 0.006` sai số 0; `cost_per_token = cost_usd / (tokens_in + tokens_out)` (USD/token — OD-10; ví dụ trên ⇒ `0.000004`), `null` khi tổng token = 0; row 0 token đóng góp cost 0 kể cả khi model không có giá; nếu trong nhóm có bất kỳ row nào mang token mà model không có giá ⇒ cả `cost_usd` và `cost_per_token` của nhóm là `null` (không tự đoán, không bỏ qua âm thầm — cùng quy tắc F-097 AC-8). [nguồn: report §4.5 "`cost_per_token` (M-029 ledger)"; F-097 AC-8 "provider giá 2/8 USD/Mtok + usage 1000/500 → cost = 0.006 USD (sai số 0); thiếu giá → cost null"; OD-2]

- **AC-23 (Must):** Given các row cùng `(role, model)` ở nhiều tier khác nhau và filter `tier`, when gọi `role_model_stats`, then không lọc `tier` ⇒ `tiers` đếm số call theo từng nhãn tier đã chuẩn hoá khi đọc (`"unassigned"` cho row không có tier/DB 15 cột); lọc `tier=T` ⇒ chỉ row có giá trị lưu khớp nguyên văn T đóng góp vào mọi chỉ số của entry (`calls`/`failed_calls`/`error_rate`/token/cost/`tiers`); tier không khớp row nào ⇒ `[]`; `error_rate = failed_calls / calls` (float trong `[0,1]`, `0.0` khi 0 lỗi, tính trên `status='FAILED'` — OD-9); tier chỉ là nhãn phân loại: nhãn tier không hợp lệ bị ghi `"unassigned"` chứ không lưu nguyên văn, và leak-scan prompt/response/tool args/secret sentinel trong `llm_usage`, output tổng hợp và log = 0. [nguồn: report §4.5 "`error_rate` (parse fail/verdict fail)"; phu-luc-P9 §5 "SecretMasker trước mọi lời gọi LLM (router, evaluator cross-model, sinh case bù)"; F-096 AC-5 "leak-scan 0 prompt/response/secret"; report §5 bảng tầng 0–4]

- **AC-24 (Must):** Given caller/DB hiện có không truyền tier và các API đã ship của F-096..F-098, when F-126 ship, then `summary()` vẫn trả đúng 7 key với giá trị như trước (`tier` không làm đổi summary), `budget_status`/`spent_totals` và payload `GET /usage/summary`, `GET /usage/budget` không đổi (tập route `/usage` OpenAPI không đổi); `LedgeredClient` vẫn đúng 1 row mỗi provider call (retry/fallback) và lỗi ghi ledger chỉ log; 0 HTTP route/query param mới, 0 settings key mới (`USAGE_SETTING_KEYS` giữ nguyên), 0 dependency runtime mới, không đổi `WS_EVENT_NAMES` (8 tên)/verdict machine/`models.bindings`; `app.llm.usage.__all__` chỉ bổ sung `DEFAULT_TIER`, `RoleModelStats`, `normalize_tier`, `role_model_stats`; toàn bộ test M-029 hiện có vẫn xanh. [nguồn: phu-luc-P9 §5 "tương thích ngược khi không có settings P9"; phu-luc-P9 §4 "`app/llm/*` | `M-029/F-126` (usage.py) → `M-034` (router) → `M-016/F-120` (factory/binding/adapter) | Đúng thứ tự đợt 0 → 1 → 2"; F-096 AC-4/AC-6; F-097 AC-12]

## In Scope

- Gắn `tier` routing vào row `llm_usage` qua `CallContext.tier` / `UsageRow.tier` / `normalize_tier` / cột `tier` (nhãn ngắn, default `"unassigned"`), chịu được DB chưa có cột `tier` (15 cột, không mất row)
- Hàm tổng hợp `role_model_stats` theo `(role, model)` trong `app/llm/usage.py`: `cost_per_token`, `error_rate`, `calls`, `failed_calls`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `tiers`; filter `project_id`/`run_id`/`role`/`tier`
- Khai báo nhu cầu schema (`llm_usage.tier` + index `(role, model, created_at)`) cho M-002/F-106 ở bước additive kế tiếp, không tự sửa `migrations.py`
- Contract tiêu thụ in-process cho M-034/F-113 (tín hiệu cost/error_rate), không thêm HTTP route
- Test `services/agent-orchestrator/tests/test/test_usage_tier_ledger.py` + giữ xanh test M-029 hiện có

## Out of Scope

- Không định nghĩa vocabulary/enum tier 0–4 hay bảng role→tier (M-028/F-125); không quyết định tier theo complexity hay router (M-034/F-112)
- Không xếp hạng/ngưỡng/gợi ý đổi model, không tính `quality`/eval scorecard (M-034/F-113, M-030), không thêm cột parse-fail/verdict-fail vào ledger (OD-9)
- Không sửa `migrations.py` (M-002/F-106), không sửa `usage_router.py`/HTTP route, `runtime.py`, `factory.py`, `catalog.py`, file module khác; không UI (M-020)
- Không thêm settings key, dependency runtime, bảng/cột cost (OD-2); không lưu prompt/response/tool args/secret; không copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| `LedgeredClient` / `UsageLedger` (in-process runtime/factory) | write ledger | Ghi 1 row `llm_usage` mỗi provider call, tier qua `normalize_tier`; lỗi ghi chỉ log, không đổi kết quả call |
| Router M-034/F-112 + role catalog M-028/F-125 | supply tier | Truyền tier dạng `str` qua `CallContext`; F-126 không tự suy tier từ role |
| Engine chấm điểm M-034/F-113 | read signals (in-process) | Gọi `role_model_stats` để lấy `cost_per_token`, `error_rate`; ghép `quality` từ M-030 |
| M-002/F-106 (migrations owner) | schema next step | Chủ duy nhất `migrations.py`; land cột `llm_usage.tier` + index ở bước additive kế tiếp (OD-8) |
| Operator cục bộ (Bearer TM-1) | read `/usage/*` (không đổi) | `/usage/summary`, `/usage/budget` giữ nguyên payload, 401 trước khi đọc |
| Caller chưa xác thực | none | Không route mới; TM-1 bearer hiện có không đổi |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `llm_usage` (existing, 15 cột; cột `tier` chờ M-002/F-106) | 15 cột hiện có + `tier TEXT NOT NULL DEFAULT 'unassigned'` khi DDL handoff land (head hiện tại `SCHEMA_VERSION = 10` chưa có cột này); content-free (không prompt/response/secret/cost); index `idx_llm_usage_role_model_created ON llm_usage(role, model, created_at)` đi cùng DDL của M-002/F-106 |
| `CallContext` / `UsageRow` | Thêm field `tier: str | None = None` ở cuối; chuẩn hoá bằng `normalize_tier`: chỉ `str`, trim+lower fullmatch `^[a-z0-9][a-z0-9_-]{0,31}$`, sai/rỗng/non-str ⇒ `DEFAULT_TIER = "unassigned"` |
| `RoleModelStats` (TypedDict, tính, không lưu bảng) | Entry theo `(role, model)` từ `role_model_stats(conn, *, project_id, run_id, role, tier, catalog)`: `role`, `model`, `calls`, `failed_calls`, `error_rate`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `cost_per_token`, `tiers: dict[str, int]`; list sắp xếp tăng dần `(role, model)` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-9 | Ledger gắn tier/role: `CallContext.tier`/`UsageRow.tier: str | None = None` ở cuối (constructor cũ giữ nguyên); `normalize_tier` chỉ nhận `str`, trim+lower fullmatch `^[a-z0-9][a-z0-9_-]{0,31}$`, sai/rỗng/non-str ⇒ `DEFAULT_TIER = "unassigned"`; role canonical/`unassigned` giữ nguyên; đúng 1 row/provider call; DB thiếu cột `tier` (15 cột, head v10) ghi 15 cột hiện có, 0 mất row, đọc coi tier `"unassigned"`; DDL cột `tier` + index cho M-002/F-106 khai báo nhưng không tự sửa `migrations.py` | ledger write/read | phu-luc-P9 §2 F-126, §4, §5; F-096 BR-3; `app/llm/usage.py:43-118,148-186` |
| BR-10 | Tổng hợp theo `(role, model)` bằng `role_model_stats` trong `app/llm/usage.py`: một entry `RoleModelStats` mỗi cặp quan sát được, sắp xếp tăng dần `(role, model)`, gồm `role`, `model` (rỗng/NULL ⇒ `"unassigned"`), `calls`, `failed_calls`, `error_rate`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `cost_per_token`, `tiers` (nhãn đã chuẩn hoá khi đọc → calls, key sorted); filter keyword-only `project_id`/`run_id`/`role`/`tier` giống `summary()` (project join `execution_runs`, loại `run_id` NULL; rỗng/absent bỏ qua; SQL bind, khớp chính xác; `tier` bind nguyên văn khi có cột, DB 15 cột thì `tier="unassigned"` giữ mọi row, giá trị khác ⇒ `[]`); 0 row khớp ⇒ `[]`; cộng trong Python (không SQLite `SUM`/`COUNT`/`GROUP BY` — SEC-M029-C2) | aggregation | phu-luc-P9 §2; report §4.5; `app/llm/usage.py:264-379` |
| BR-11 | Ngữ nghĩa chỉ số: `error_rate = failed_calls / calls` float `[0,1]` (`0.0` khi 0 lỗi; tính trên `status='FAILED'` — OD-9); `cost_usd` = tổng `Decimal` `tokens_in/1e6*input + tokens_out/1e6*output` (xuất float JSON); nhóm có row mang token mà model thiếu giá ⇒ `cost_usd = cost_per_token = null`; row 0 token đóng góp cost 0; `cost_per_token = cost_usd / (tokens_in + tokens_out)` (`null` khi tổng token 0) — OD-10; ví dụ 2/8 USD/Mtok + 1000/500 ⇒ `cost_usd=0.006`, `cost_per_token=0.000004` sai số 0; cost tính lúc đọc (OD-2) | cost/error metrics | report §4.5; F-097 AC-8; OD-2 |
| BR-12 | Back-compat: `summary()` 7 key, `budget_status`/`spent_totals`, `/usage/summary`, `/usage/budget`, tập route `/usage`, `LedgeredClient` 1 row/call + fault log-only giữ nguyên; 0 route/query param/settings key (`USAGE_SETTING_KEYS`)/dependency mới; không đổi `WS_EVENT_NAMES` (8 tên)/verdict/`models.bindings`; `app.llm.usage.__all__` chỉ thêm `DEFAULT_TIER`, `RoleModelStats`, `normalize_tier`, `role_model_stats`; caller không truyền tier ⇒ hành vi diff 0; F-126 không sửa `migrations.py` | cross-cutting/back-compat | F-096 AC-4/AC-6; F-097 AC-12; phu-luc-P9 §5 |

## Testing Strategy

Test bắt buộc (QA wave 1 sở hữu oracle, có thể mở rộng): `services/agent-orchestrator/tests/test/test_usage_tier_ledger.py` — 21 oracle phủ AC-19..AC-24 (ghi row có/không tier + nhãn sai/33 ký tự/non-str ⇒ `"unassigned"`, 1 row/call, ledger fault log-only; `simulate_v10` 16 cột vs `force_v9_surface` 15 cột: không ném lỗi, 0 mất row, đọc tier `"unassigned"`; `role_model_stats` keyword-only, sắp xếp tăng dần `(role, model)`, parity SUM/COUNT, INT64_MAX×2, filter project/run/role/tier, 0 row ⇒ `[]`, không có `SUM(`/`COUNT(`/`GROUP BY`; cost `0.006`/`cost_per_token 0.000004` sai số 0, thiếu giá ⇒ `null`, 0 token ⇒ `cost_per_token null`; `error_rate` 0 lỗi/1 lỗi; leak-scan sentinel trong prompt/tier/log/output = 0; OpenAPI `/usage` route set không đổi). Trạng thái đã chạy (QA wave 1): 83 passed / 0 failed trên `test_usage_tier_ledger.py` + `test_usage_ledger.py` + `test_budget_guard.py` + `test_usage_migration_v8.py`; `ruff check app tests` exit 0. Lệnh (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q`; `python -m ruff check app tests`; (cwd `.`) `python scripts/check_layers.py`. Không gọi model/mạng thật.
