---
id: F-126
name: "Usage & Cost Ledger by Routing Tier"
slug: usage-tier-cost-ledger
module-id: M-029
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:13Z"
last-updated: "2026-12-22T09:40:00Z"
locked-fields: []
version: 2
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

F-126 mở rộng ledger `llm_usage` của M-029 (F-096) để mỗi row mang thêm **tier routing** của lượt gọi (cạnh `role`/`model`/`provider_id` đã có) và bổ sung hàm tổng hợp tín hiệu chấm điểm theo cặp `(role, model)` trong `app/llm/usage.py`: `cost_per_token`, `error_rate`, kèm `calls`, `failed_calls`, `tokens_in`, `tokens_out`, `cost_usd` và phân tách/truy vấn theo tier. Cost vẫn tính lúc đọc từ catalog giá F-097 (OD-2, `Decimal` chính xác, `null` khi thiếu giá); tier là nhãn phân loại ngắn do router truyền vào, mặc định `"unassigned"` cho caller cũ, và là dữ liệu không chứa prompt/response/secret.

## Business Intent

Engine gợi ý cấu hình model (M-034/F-113) cần chấm điểm từng cặp `(role, model)` theo `cost_per_token` và `error_rate` lấy từ ledger — nhưng ledger hiện chỉ ghi `role`/`model`/token/`status`, chưa có tier routing và chưa có bảng tổng hợp theo cặp. F-126 biến ledger M-029 thành nguồn tín hiệu chuẩn, chính xác và không đoán giá cho việc xếp hạng/gợi ý đổi model theo tầng, mà không đổi hành vi hiện có khi không có tier.

## Flow Summary

- **Main:** một lượt gọi LLM có `CallContext(role, tier)` (router M-034/F-112 / role catalog M-028/F-125 truyền tier; caller cũ không truyền ⇒ `unassigned`) → `LedgeredClient` ghi 1 row `llm_usage` kèm `tier` (v10) → engine chấm điểm M-034/F-113 gọi hàm tổng hợp trong `app/llm/usage.py` với filter `project_id`/`run_id`/`role`/`tier` → nhận entry từng `(role, model)` có `cost_usd`, `cost_per_token`, `error_rate`, `tiers` → ghép `quality` (M-030) để xếp hạng/gợi ý.
- **Alternate:** caller không truyền tier, row cũ hoặc DB v9 chưa có cột `tier` ⇒ mọi đọc coi tier là `"unassigned"`, ghi row vẫn 15 cột hiện có (0 mất row); nhóm có tổng token = 0 ⇒ `cost_per_token = null`; filter không khớp row nào ⇒ danh sách rỗng `[]`; row 0 token đóng góp cost 0 kể cả model không có giá.
- **Error:** tier không phải chuỗi/rỗng/không khớp `^[a-z0-9][a-z0-9_-]{0,31}$` ⇒ lưu `"unassigned"` (không ném lỗi); nhóm có row mang token mà model không có giá ⇒ cả `cost_usd` và `cost_per_token` của nhóm là `null` (không đoán, không bỏ qua âm thầm); filter lạ ⇒ `[]`, không 500; lỗi ghi ledger ⇒ chỉ log, không đổi kết quả call; DB thiếu cột `tier` ⇒ không ném lỗi, không mất row.

## Acceptance Criteria

- **AC-19 (Must):** Given một lượt gọi LLM trong step runtime qua `LedgeredClient` với `CallContext` có `role` và `tier` (router M-034/F-112 truyền vào; caller cũ không truyền thì `tier=None`), when ghi row `llm_usage`, then `CallContext` và `UsageRow` có thêm field `tier` optional (default `None`, không phá caller cũ), row lưu cột `tier` = nhãn tier đã chuẩn hoá (trim + lowercase, khớp `^[a-z0-9][a-z0-9_-]{0,31}$`; `None`/rỗng/không phải chuỗi/không khớp ⇒ `"unassigned"`), `role` giữ nguyên quy tắc hiện có (role canonical hoặc `"unassigned"`), vẫn đúng 1 row mỗi provider call (kể cả retry/fallback), và lỗi ghi ledger vẫn chỉ log không đổi kết quả call. [nguồn: phu-luc-P9 §2 `M-029/F-126` "`app/llm/usage.py`: gắn tier/role vào ledger; tổng hợp `cost_per_token`, `error_rate` theo (role, model) cho chấm điểm"; report §5 "**Thu thập tín hiệu:** mỗi lượt gọi ghi vào usage ledger (M-029): token, cost, parse error, verdict (M-030) — dữ liệu này **đã có sẵn**."; `app/llm/usage.py:67-131`]

- **AC-20 (Must):** Given DB schema hiện tại `SCHEMA_VERSION = 9` và `migrations.py` thuộc duy nhất M-002/F-106 (một bước v9→v10), when F-126 cần cột `tier`, then DDL F-126 khai báo cho bước v10 của F-106 là `ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'` và `CREATE INDEX idx_llm_usage_role_model_created ON llm_usage(role, model, created_at)`; F-126 không sửa `migrations.py`; trên DB đã có cột `tier` (v10) row ghi đủ 16 cột; trên DB chưa có cột `tier` (v9) ledger vẫn ghi row với 15 cột hiện có, không ném lỗi, không mất row, và mọi hàm đọc coi tier của các row đó là `"unassigned"`; chạy lại `migrate()` vẫn no-op. [nguồn: phu-luc-P9 §4 "`app/storage/migrations.py` | `M-002/F-106` | **Chỉ một lane** được chạm; mọi bảng P9 (tối thiểu `test_suites`, `suite_cases`) phải gom vào **một bước v9→v10** trước khi F-106 land — BA/design của M-032/M-033/M-034/M-035 phải chốt nhu cầu bảng trước đó"; phu-luc-P9 §6.1 "Migration là v9→v10, không phải v9."; `app/storage/migrations.py:36,507-547`]

- **AC-21 (Must):** Given các row `llm_usage` (có hoặc không có cột `tier`) và catalog giá, when gọi hàm tổng hợp trong `app/llm/usage.py` (tên hàm do solution designer chốt; tham số filter `project_id`/`run_id`/`role`/`tier` optional + `catalog`), then trả một entry cho mỗi cặp `(role, model)` quan sát được, sắp xếp tăng dần theo `(role, model)`, mỗi entry gồm `role`, `model`, `calls`, `failed_calls`, `error_rate`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `cost_per_token`, `tiers` (đếm số call theo từng nhãn tier, gồm `"unassigned"`); các tổng khớp SUM/COUNT từng row (cộng trong Python, không dùng SQLite `SUM` — SEC-M029-C2); ngữ nghĩa filter giống `summary()` (`project_id` join `execution_runs` và loại row `run_id` NULL; filter rỗng/absent bị bỏ qua; tham số bind SQL, khớp chính xác `role`/`tier`/`run_id`); không có row khớp filter ⇒ danh sách rỗng `[]`. [nguồn: phu-luc-P9 §2 `M-029/F-126` "tổng hợp `cost_per_token`, `error_rate` theo (role, model) cho chấm điểm"; report §4.5 "(3) tra usage/cost ledger (M-029) theo (role, model)" và "Chấm điểm mỗi cặp (role, model) theo 3 chỉ số có sẵn: `cost_per_token` (M-029 ledger), `error_rate` (parse fail/verdict fail), `quality` (verdict từ M-030) → xếp hạng → sinh **gợi ý**"; `app/llm/usage.py:136-209`]

- **AC-22 (Must):** Given các row của một cặp `(role, model)` có `tokens_in`/`tokens_out` và catalog giá, when tính `cost_usd` và `cost_per_token`, then `cost_usd` là tổng cost từng row bằng `Decimal` chính xác (`tokens_in/1e6*input + tokens_out/1e6*output`, xuất float JSON) — ví dụ giá `2/8 USD/Mtok`, usage `1000/500` ⇒ `cost_usd = 0.006` sai số 0; `cost_per_token = cost_usd / (tokens_in + tokens_out)` (USD/token — OD-10; ví dụ trên ⇒ `0.000004`), `null` khi tổng token = 0; row 0 token đóng góp cost 0 kể cả khi model không có giá; nếu trong nhóm có bất kỳ row nào mang token mà model không có giá ⇒ cả `cost_usd` và `cost_per_token` của nhóm là `null` (không tự đoán, không bỏ qua âm thầm — cùng quy tắc F-097 AC-8); cost vẫn tính lúc đọc, không thêm cột cost (OD-2). [nguồn: report §4.5 "`cost_per_token` (M-029 ledger)"; F-097 AC-8 "provider giá 2/8 USD/Mtok + usage 1000/500 → cost = 0.006 USD (sai số 0); thiếu giá → cost null"; OD-2]

- **AC-23 (Must):** Given các row cùng `(role, model)` ở nhiều tier khác nhau và filter `tier`, when gọi tổng hợp, then không lọc `tier` ⇒ `tiers` đếm số call theo từng nhãn tier (`"unassigned"` cho row không có tier/DB v9); lọc `tier=T` ⇒ chỉ row có tier = T đóng góp vào mọi chỉ số của entry (`calls`/`failed_calls`/`error_rate`/token/cost/`tiers`); tier không khớp row nào ⇒ `[]`; `error_rate = failed_calls / calls` (float trong `[0,1]`, `0.0` khi 0 lỗi, tính trên `status='FAILED'` — OD-9); tier chỉ là nhãn phân loại: nhãn tier không hợp lệ bị ghi `"unassigned"` chứ không lưu nguyên văn, và leak-scan prompt/response/tool args/secret sentinel trong `llm_usage`, output tổng hợp và log = 0. [nguồn: report §4.5 "`error_rate` (parse fail/verdict fail)"; phu-luc-P9 §5 "SecretMasker trước mọi lời gọi LLM (router, evaluator cross-model, sinh case bù)"; F-096 AC-5 "leak-scan 0 prompt/response/secret"; report §5 bảng tầng 0–4]

- **AC-24 (Must):** Given caller/DB hiện có không truyền tier và các API đã ship của F-096..F-098, when F-126 ship, then `summary()` vẫn trả đúng 7 key với giá trị như trước (`tier` không làm đổi summary), `budget_status`/`spent_totals` và payload `GET /usage/summary`, `GET /usage/budget` không đổi; `LedgeredClient` vẫn đúng 1 row mỗi provider call (retry/fallback) và lỗi ghi ledger chỉ log; 0 HTTP route/query param mới, 0 settings key mới, 0 dependency runtime mới, không đổi `WS_EVENT_NAMES`/verdict machine/`models.bindings`; toàn bộ test M-029 hiện có vẫn xanh. [nguồn: phu-luc-P9 §5 "tương thích ngược khi không có settings P9"; phu-luc-P9 §4 "`app/llm/*` | `M-029/F-126` (usage.py) → `M-034` (router) → `M-016/F-120` (factory/binding/adapter) | Đúng thứ tự đợt 0 → 1 → 2"; F-096 AC-4/AC-6; F-097 AC-12]

## In Scope

- Gắn `tier` routing vào row `llm_usage` qua `CallContext.tier` / `UsageRow.tier` / cột `tier` (chuẩn hoá nhãn ngắn, default `"unassigned"`), chịu được DB chưa có cột `tier` (không mất row)
- Hàm tổng hợp tín hiệu theo `(role, model)` trong `app/llm/usage.py`: `cost_per_token`, `error_rate`, `calls`, `failed_calls`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `tiers`; filter `project_id`/`run_id`/`role`/`tier`
- Khai báo nhu cầu schema cho bước v9→v10 của M-002/F-106 (`llm_usage.tier` + index `(role, model, created_at)`), không tự sửa `migrations.py`
- Contract tiêu thụ in-process cho M-034/F-113 (tín hiệu cost/error_rate), không thêm HTTP route
- Test `services/agent-orchestrator/tests/test/test_usage_tier_ledger.py` + giữ xanh test M-029 hiện có

## Out of Scope

- Không định nghĩa vocabulary/enum tier 0–4 hay bảng role→tier (M-028/F-125); không quyết định tier theo complexity hay router (M-034/F-112)
- Không xếp hạng/ngưỡng/gợi ý đổi model, không tính `quality`/eval scorecard (M-034/F-113, M-030), không thêm cột parse-fail/verdict-fail vào ledger (OD-9)
- Không sửa `migrations.py` (M-002/F-106), không sửa `usage_router.py`/HTTP route, `runtime.py`, `catalog.py`, file module khác; không UI (M-020)
- Không thêm settings key, dependency runtime, bảng/cột cost (OD-2); không lưu prompt/response/tool args/secret; không copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| `LedgeredClient` / `UsageLedger` (in-process runtime/factory) | write ledger | Ghi 1 row `llm_usage` mỗi provider call kèm tier đã chuẩn hoá; lỗi ghi chỉ log, không đổi kết quả call |
| Router M-034/F-112 + role catalog M-028/F-125 | supply tier | Truyền tier qua `CallContext`; F-126 không tự suy tier từ role |
| Engine chấm điểm M-034/F-113 | read signals (in-process) | Gọi hàm tổng hợp `(role, model)` để lấy `cost_per_token`, `error_rate`; ghép `quality` từ M-030 |
| M-002/F-106 (migrations owner) | schema v10 | Chủ duy nhất `migrations.py`; land cột `llm_usage.tier` + index trong bước v9→v10 |
| Operator cục bộ (Bearer TM-1) | read `/usage/*` (không đổi) | `/usage/summary`, `/usage/budget` giữ nguyên payload, 401 trước khi đọc |
| Caller chưa xác thực | none | Không route mới; TM-1 bearer hiện có không đổi |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `llm_usage` (existing, v10 thêm cột `tier`) | 15 cột hiện có + `tier TEXT NOT NULL DEFAULT 'unassigned'`; content-free (không prompt/response/secret/cost); v10 thêm index `idx_llm_usage_role_model_created ON llm_usage(role, model, created_at)` do M-002/F-106 land |
| `CallContext` / `UsageRow` | Thêm field `tier: str | None = None`; chuẩn hoá trim+lower khớp `^[a-z0-9][a-z0-9_-]{0,31}$`, sai/rỗng/None ⇒ `"unassigned"` |
| `RoleModelStats` (tính, không lưu bảng) | Entry theo `(role, model)`: `role`, `model`, `calls`, `failed_calls`, `error_rate`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `cost_per_token`, `tiers: {tier_label: calls}`; sắp xếp tăng dần `(role, model)` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-9 | Ledger gắn tier/role: `CallContext.tier`/`UsageRow.tier` optional default `None`; `llm_usage.tier TEXT NOT NULL DEFAULT 'unassigned'` chuẩn hoá trim+lower khớp `^[a-z0-9][a-z0-9_-]{0,31}$`, sai/rỗng ⇒ `"unassigned"`; role canonical/`unassigned` giữ nguyên; đúng 1 row/provider call; DB thiếu cột `tier` (v9) ghi 15 cột hiện có, 0 mất row, đọc coi tier `"unassigned"` | ledger write/read | phu-luc-P9 §2 F-126, §5; F-096 BR-3; `app/llm/usage.py:67-131` |
| BR-10 | Tổng hợp theo `(role, model)` trong `app/llm/usage.py`: một entry mỗi cặp quan sát được, sắp xếp tăng dần `(role, model)`, gồm `role`, `model`, `calls`, `failed_calls`, `error_rate`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `cost_per_token`, `tiers`; filter `project_id`/`run_id`/`role`/`tier` giống `summary()` (project join `execution_runs`, loại `run_id` NULL; rỗng/absent bỏ qua; SQL bind, khớp chính xác); 0 row khớp ⇒ `[]`; cộng trong Python (không SQLite `SUM` — SEC-M029-C2) | aggregation | phu-luc-P9 §2; report §4.5; `app/llm/usage.py:136-209` |
| BR-11 | Ngữ nghĩa chỉ số: `error_rate = failed_calls / calls` float `[0,1]` (`0.0` khi 0 lỗi; tính trên `status='FAILED'` — OD-9); `cost_usd` = tổng `Decimal` `tokens_in/1e6*input + tokens_out/1e6*output` (xuất float JSON); nhóm có row mang token mà model thiếu giá ⇒ `cost_usd = cost_per_token = null`; row 0 token đóng góp cost 0; `cost_per_token = cost_usd / (tokens_in + tokens_out)` (`null` khi tổng token 0) — OD-10; ví dụ 2/8 USD/Mtok + 1000/500 ⇒ `cost_usd=0.006`, `cost_per_token=0.000004` sai số 0 | cost/error metrics | report §4.5; F-097 AC-8; OD-2 |
| BR-12 | Back-compat: `summary()` 7 key, `budget_status`/`spent_totals`, `/usage/summary`, `/usage/budget`, `LedgeredClient` 1 row/call + fault log-only giữ nguyên; 0 route/query param/settings key/dependency mới; không đổi `WS_EVENT_NAMES`/verdict/`models.bindings`; caller không truyền tier ⇒ hành vi diff 0; F-126 không sửa `migrations.py` | cross-cutting/back-compat | F-096 AC-4/AC-6; F-097 AC-12; phu-luc-P9 §5 |

## Testing Strategy

Test bắt buộc (QA wave 1 sở hữu oracle, có thể mở rộng): `services/agent-orchestrator/tests/test/test_usage_tier_ledger.py` — ghi row có/không tier + nhãn sai ⇒ `"unassigned"`, 1 row/call, ledger fault log-only; DB 16 cột (v10 giả lập) vs DB 15 cột (v9: không ném lỗi, 0 mất row, đọc tier `"unassigned"`); tổng hợp `(role, model)` sắp xếp tăng dần, parity SUM/COUNT, filter project/run/role/tier, 0 row ⇒ `[]`; cost `0.006`/`cost_per_token 0.000004` sai số 0, thiếu giá ⇒ `null`, 0 token ⇒ `cost_per_token null`; `error_rate` 0 lỗi/1 lỗi; leak-scan sentinel trong prompt/tier/log/output = 0. Giữ xanh `test_usage_ledger.py`, `test_usage_migration_v8.py`, `test_pricing_catalog.py`, `test_budget_guard.py`, `test_provider_circuit.py`. Lệnh (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py -q`; `python -m ruff check app tests`; (cwd `.`) `python scripts/check_layers.py`. Không gọi model/mạng thật.
