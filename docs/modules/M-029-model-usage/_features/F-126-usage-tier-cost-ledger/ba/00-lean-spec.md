---
module-id: M-029
module-name: "Model Usage & Cost Control"
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-23T00:00:00Z
rework-round: 1
replan-round: 1
depends-on: [M-002]
features: [F-126]
sources: [module-brief.md §Features in scope, docs/intel/_intake/TRI-1797929801218-4563.json, docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md §2/§4/§6.1, reports/AI-QA-Test-Studio-6748236e4895/ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.5/§5, _features/F-126-usage-tier-cost-ledger/feature-brief.md, design/00-design-plan.md S1-S6 (replan round 1), dev/05-dev-w1-f-126-usage-tier-cost-ledger.md, qa/07-qa-report-w1.md, services/agent-orchestrator/app/llm/usage.py:44-185,264-379, app/storage/migrations.py:39,514-531,659-687, app/api/usage_router.py, app/models/pricing_catalog.py]
---
## Phạm vi & Non-goals
- **Replan round 1 (2026-12-23):** xác nhận không đổi phạm vi/AC/BR/NFR — khớp design plan đã sửa (round 1) và code đã land `d2e8c45dc` (`usage.py:44-185,264-379`; head `SCHEMA_VERSION = 10` `migrations.py:39,659-687` vẫn chưa có `llm_usage.tier`, OD-8 giữ nguyên).
- **F-126 Usage & Cost Ledger by Routing Tier (medium):** gắn `tier` routing vào ledger `llm_usage` (cạnh `role` đã có) và tổng hợp tín hiệu chấm điểm theo `(role, model)` qua `role_model_stats`: `cost_per_token`, `error_rate` (+ `calls`/`failed_calls`/token/`cost_usd`/`tiers`) trong `app/llm/usage.py` cho M-034/F-113; đúng 1 row mỗi provider call như F-096; cost tính lúc đọc từ catalog F-097 (OD-2).
- **Non-goals:** không định nghĩa vocabulary/tier mapping role→tier (M-028/F-125), không quyết định tier theo complexity (M-034/F-112), không xếp hạng/ngưỡng/gợi ý đổi model (M-034/F-113), không `quality`/eval scorecard (M-030), không cột parse-fail/verdict-fail (OD-9), không HTTP route/settings/UI mới, không dependency runtime mới, không sửa `migrations.py` (M-002/F-106), không lưu prompt/response/secret/cost column, không copy mã `knowledges/` (D-10).

## Actors & Flows
- **Actors:** `LedgeredClient`/`UsageLedger`/runtime-factory (ghi row in-process); router M-034/F-112 + role catalog M-028/F-125 (truyền `tier` dạng `str`, default `unassigned`); engine chấm điểm M-034/F-113 (đọc `role_model_stats` in-process); catalog giá F-097 (`PRICING_CATALOG`); M-002/F-106 (chủ `migrations.py`, bước additive kế tiếp); operator cục bộ (dùng `/usage/*` hiện có, không đổi).
- **Main:** call LLM có `CallContext(role, tier)` → `LedgeredClient` ghi 1 row `llm_usage` (16 cột khi có cột `tier`, else 15) → consumer gọi `role_model_stats(conn, *, project_id, run_id, role, tier, catalog)` → entry từng `(role, model)` có `cost_usd`/`cost_per_token`/`error_rate`/`tiers` → M-034/F-113 ghép `quality` (M-030) để chấm điểm.
- **Alternate:** caller không truyền tier / row cũ / DB head v10 (15 cột, chưa có `tier`) ⇒ tier coi là `"unassigned"`, row vẫn ghi 15 cột hiện có (0 mất row); nhóm tổng token 0 ⇒ `cost_per_token=null`; không có row khớp filter ⇒ `[]`.
- **Error:** tier không phải `str`/rỗng/không khớp `^[a-z0-9][a-z0-9_-]{0,31}$` ⇒ `normalize_tier` trả `DEFAULT_TIER="unassigned"` (không ném lỗi); nhóm có row mang token mà model thiếu giá ⇒ `cost_usd=null`, `cost_per_token=null`; filter lạ ⇒ `[]`, không 500; lỗi ghi ledger ⇒ chỉ log, không đổi kết quả call; DB thiếu cột `tier` ⇒ không ném lỗi, không mất row.

## Acceptance Index
| Feature | Priority | AC-ids (taxonomy edge của unhappy-path) |
|---|---|---|
| F-126 Usage & Cost Ledger by Routing Tier | medium | AC-19 (tier absent/invalid/non-str/33 ký tự; pre-column absent), AC-20 (head v10 15 cột chưa có `tier`; rerun migrate no-op), AC-21 (0 row khớp; filter lạ; project loại `run_id` NULL; INT64_MAX×2), AC-22 (unpriced token row → null; tổng token 0 boundary; row 0 token unpriced), AC-23 (tier filter không khớp; secret/prompt leak-scan; 0 lỗi ⇒ error_rate 0.0), AC-24 (caller không tier diff 0; ledger fault; test M-029 cũ) |

## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-9 | Ledger gắn tier/role: `CallContext.tier`/`UsageRow.tier: str | None = None` ở cuối; `normalize_tier` chỉ nhận `str`, trim+lower fullmatch `^[a-z0-9][a-z0-9_-]{0,31}$`, sai/rỗng/non-str ⇒ `DEFAULT_TIER="unassigned"`; role canonical/`unassigned` giữ nguyên; đúng 1 row/provider call; DB thiếu cột `tier` (15 cột, head v10) ghi 15 cột, 0 mất row, đọc coi tier `"unassigned"`; DDL cột `tier` + index khai báo cho M-002/F-106 (không tự sửa `migrations.py`) | row lưu đúng tier, nhãn sai ⇒ `unassigned`; DB 15 cột vẫn ghi được row | P9 §2 F-126, §4, §5; F-096 BR-3; usage.py:44-185 |
| BR-10 | Tổng hợp `(role, model)` bằng `role_model_stats(conn, *, project_id, run_id, role, tier, catalog)` trong `app/llm/usage.py`: một entry `RoleModelStats` mỗi cặp quan sát được, sắp xếp tăng dần `(role, model)`, gồm `role`, `model` (rỗng/NULL ⇒ `"unassigned"`), `calls`, `failed_calls`, `error_rate`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `cost_per_token`, `tiers` (nhãn chuẩn hoá khi đọc → calls, key sorted); filter giống `summary()` (project join `execution_runs`, loại `run_id` NULL; rỗng/absent bỏ qua; SQL bind; `tier` bind nguyên văn khi có cột, DB 15 cột thì `tier="unassigned"` giữ mọi row, khác ⇒ `[]`); 0 row khớp ⇒ `[]`; cộng trong Python (không SQLite `SUM`/`COUNT`/`GROUP BY` — SEC-M029-C2) | parity exact SUM/COUNT per-row; sorted; `[]` khi rỗng | P9 §2; report §4.5; usage.py:264-379 |
| BR-11 | Ngữ nghĩa chỉ số: `error_rate = failed_calls / calls` float `[0,1]` (`0.0` khi 0 lỗi; `status='FAILED'` — OD-9); `cost_usd` = tổng `Decimal` `tokens_in/1e6*input + tokens_out/1e6*output` (float JSON); nhóm có row mang token mà model thiếu giá ⇒ `cost_usd = cost_per_token = null`; row 0 token đóng góp cost 0; `cost_per_token = cost_usd / (tokens_in + tokens_out)` (`null` khi tổng token 0) — OD-10 | 2/8 USD/Mtok + 1000/500 ⇒ `cost_usd=0.006`, `cost_per_token=0.000004` sai số 0; thiếu giá ⇒ null | report §4.5; F-097 AC-8; OD-2 |
| BR-12 | Back-compat: `summary()` 7 key, `budget_status`/`spent_totals`, `/usage/summary`, `/usage/budget`, tập route `/usage`, `LedgeredClient` 1 row/call + fault log-only giữ nguyên; 0 route/query/settings (`USAGE_SETTING_KEYS`)/dependency mới; không đổi `WS_EVENT_NAMES` (8 tên)/verdict/`models.bindings`; `__all__` chỉ thêm `DEFAULT_TIER`, `RoleModelStats`, `normalize_tier`, `role_model_stats`; caller không tier diff 0; F-126 không sửa `migrations.py` | 7 key y hệt; test M-029 cũ xanh; 0 dependency mới | F-096 AC-4/AC-6; F-097 AC-12; P9 §5 |
| NFR-1 | Bảo mật/quyền riêng: tier chỉ là nhãn (`^[a-z0-9][a-z0-9_-]{0,31}$`, ≤32 ký tự), không bao giờ là prompt/response/secret; leak-scan sentinel 0 trong `llm_usage`/output/log (kể cả WAL/SHM); không route mới nên TM-1 bearer giữ nguyên | leak-scan 0; 0 route mới | P9 §5; F-096 AC-5; usage_router.py |
| NFR-2 | Hiệu năng & khả kiểm: một pass over `llm_usage` (1 SELECT + `PRAGMA table_info`), cộng Python int64-clamp, `Decimal` chính xác, 0 network/subprocess, output tất định sorted; index `idx_llm_usage_role_model_created` khi cột `tier` land; mọi giá trị truy vết được về row ledger | parity SUM/COUNT exact; deterministic output | P9 §4; report §4.5; migrations.py:514-531 |

## Ràng buộc & Ranh giới dữ liệu/Quyền
- **Seam F-126 (chỉ file này + test):** `services/agent-orchestrator/app/llm/usage.py` (`DEFAULT_TIER`/`normalize_tier`, `tier` cuối `CallContext`/`UsageRow`, `_has_tier_column` probe + insert 16/15 cột, `RoleModelStats`/`role_model_stats`, `__all__` +4); consumer in-process M-034/F-113; không có HTTP route mới.
- **Chuyển giao schema (không tự sửa):** `migrations.py` thuộc duy nhất M-002/F-106; head hiện tại `SCHEMA_VERSION = 10` (`migrations.py:39`), bước v10 (`_V10_DDL`, `migrations.py:659-687`) chỉ tạo `test_suites`/`suite_cases`, **chưa** có `llm_usage.tier` (OD-8); DDL F-126 cần đưa vào bước additive kế tiếp của F-106 (ví dụ v10→v11): `ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'`; `CREATE INDEX idx_llm_usage_role_model_created ON llm_usage(role, model, created_at)`.
- **Dữ liệu/Quyền:** `llm_usage` vẫn content-free (không prompt/response/tool args/error text/secret/cột cost); cost tính lúc đọc (OD-2); `/usage/*` sau `_require_settings_token` (401 trước khi đọc) không đổi; không sửa `migrations.py`, `usage_router.py`, `runtime.py`, `factory.py`, `catalog.py`, file M-028/M-030/M-034, `docs/intel/**`; không copy mã `knowledges/` (D-10).

## Open Decisions
- **OD-8** — Cột `llm_usage.tier` + index: F-106 đã land v10 chỉ với `test_suites`/`suite_cases`; mặc định F-126 khai báo DDL need trên cho bước additive kế tiếp của M-002/F-106 và chịu được bề mặt 15 cột (ghi 15 cột, đọc tier `"unassigned"`) khi chưa có cột; nếu F-106 không bao giờ thêm cột, `role_model_stats` vẫn chạy theo `(role, model)` với mọi row `"unassigned"`. Owner: product owner + M-002/F-106 designer.
- **OD-9** — `error_rate` nguồn: report §4.5 ghi "parse fail/verdict fail" nhưng ledger v8 chỉ có `status` OK/FAILED; mặc định `FAILED/calls` trên ledger, tín hiệu parse/verdict (M-030) để M-034/F-113 ghép khi chấm điểm. Owner: product owner + M-034 designer.
- **OD-10** — `cost_per_token` mặc định là USD/token trộn `cost_usd/(tokens_in+tokens_out)`; phương án khác (per 1M token, tách input/output) để designer/M-034 chốt. Owner: solution designer + M-034 designer.
- **OD-11** — Vocabulary tier (0–4 theo report §5) thuộc M-028/F-125 (role→tier) + M-034/F-112 (bump theo complexity); mặc định F-126 nhận tier dạng `str` nhãn ngắn (`"2"`/`"tier-2"`; non-str ⇒ `"unassigned"`) nên M-034/F-112 phải truyền `str(tier)`, không enum 0–4 trong `usage.py`; `tiers` chuẩn hoá nhãn khi đọc còn filter `tier` khớp nguyên văn giá trị lưu. Owner: M-028/F-125 + M-034 designer.
