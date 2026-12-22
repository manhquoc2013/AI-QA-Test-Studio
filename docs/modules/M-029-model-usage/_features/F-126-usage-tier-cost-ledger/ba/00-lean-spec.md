---
module-id: M-029
module-name: "Model Usage & Cost Control"
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-22T09:40:00Z
depends-on: [M-002]
features: [F-126]
sources: [module-brief.md §Features in scope, docs/intel/_intake/TRI-1797929801218-4563.json, docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md §2/§4, reports/AI-QA-Test-Studio-6748236e4895/ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.5/§5, _features/F-126-usage-tier-cost-ledger/feature-brief.md, services/agent-orchestrator/app/llm/usage.py:67-209, app/storage/migrations.py:36,507-547, app/api/usage_router.py, app/models/pricing_catalog.py]
---
## Phạm vi & Non-goals
- **F-126 Usage & Cost Ledger by Routing Tier (medium):** gắn `tier` routing vào ledger `llm_usage` (cạnh `role` đã có) và tổng hợp tín hiệu chấm điểm theo `(role, model)`: `cost_per_token`, `error_rate` (+ `calls`/`failed_calls`/token/`cost_usd`/tier breakdown) trong `app/llm/usage.py` cho M-034/F-113; đúng 1 row mỗi provider call như F-096; cost tính lúc đọc từ catalog F-097 (OD-2).
- **Non-goals:** không định nghĩa vocabulary/tier mapping role→tier (M-028/F-125), không quyết định tier theo complexity (M-034/F-112), không xếp hạng/ngưỡng/gợi ý đổi model (M-034/F-113), không `quality`/eval scorecard (M-030), không cột parse-fail/verdict-fail (OD-9), không HTTP route/settings/UI mới, không dependency runtime mới, không sửa `migrations.py` (M-002/F-106), không lưu prompt/response/secret/cost column, không copy mã `knowledges/` (D-10).

## Actors & Flows
- **Actors:** `LedgeredClient`/`UsageLedger`/runtime-factory (ghi row in-process); router M-034/F-112 + role catalog M-028/F-125 (truyền `tier`, default `unassigned`); engine chấm điểm M-034/F-113 (đọc tổng hợp in-process); catalog giá F-097 (`PRICING_CATALOG`); M-002/F-106 (chủ `migrations.py`, một bước v9→v10); operator cục bộ (dùng `/usage/*` hiện có, không đổi).
- **Main:** call LLM có `CallContext(role, tier)` → `LedgeredClient` ghi 1 row `llm_usage` (16 cột trên v10) → consumer gọi hàm tổng hợp với filter `project_id`/`run_id`/`role`/`tier` → entry từng `(role, model)` có `cost_usd`/`cost_per_token`/`error_rate`/`tiers` → M-034/F-113 ghép `quality` (M-030) để chấm điểm.
- **Alternate:** caller không truyền tier / row cũ / DB v9 chưa có cột `tier` ⇒ tier coi là `"unassigned"`, row vẫn ghi 15 cột hiện có (0 mất row); nhóm tổng token 0 ⇒ `cost_per_token=null`; không có row khớp filter ⇒ `[]`.
- **Error:** tier không phải chuỗi/rỗng/không khớp `^[a-z0-9][a-z0-9_-]{0,31}$` ⇒ lưu `"unassigned"` (không ném lỗi); nhóm có row mang token mà model thiếu giá ⇒ `cost_usd=null`, `cost_per_token=null`; filter lạ ⇒ `[]`, không 500; lỗi ghi ledger ⇒ chỉ log, không đổi kết quả call; DB thiếu cột `tier` ⇒ không ném lỗi, không mất row.

## Acceptance Index
| Feature | Priority | AC-ids (taxonomy edge của unhappy-path) |
|---|---|---|
| F-126 Usage & Cost Ledger by Routing Tier | medium | AC-19 (tier absent/invalid/non-string; pre-v10 column absent), AC-20 (DB v9 legacy; rerun no-op), AC-21 (0 row khớp; filter lạ; project loại `run_id` NULL; overflow int64), AC-22 (unpriced token row → null; tổng token 0 boundary; row 0 token unpriced), AC-23 (tier filter không khớp; secret/prompt leak-scan; 0 lỗi ⇒ error_rate 0.0), AC-24 (caller không tier diff 0; ledger fault; test M-029 cũ) |

## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-9 | Ledger gắn tier/role: `CallContext.tier`/`UsageRow.tier` optional (default `None`); `llm_usage.tier TEXT NOT NULL DEFAULT 'unassigned'` chuẩn hoá trim+lower khớp `^[a-z0-9][a-z0-9_-]{0,31}$`, sai/rỗng ⇒ `"unassigned"`; role canonical/`unassigned` giữ nguyên; đúng 1 row/provider call; DB thiếu cột `tier` (v9) ghi 15 cột, 0 mất row, đọc coi tier `"unassigned"` | row lưu đúng tier, nhãn sai ⇒ `unassigned`; v9 vẫn ghi được row | P9 §2 F-126, §5; F-096 BR-3; usage.py:67-131 |
| BR-10 | Tổng hợp `(role, model)` trong `app/llm/usage.py`: một entry mỗi cặp quan sát được, sắp xếp tăng dần `(role, model)`, gồm `role`, `model`, `calls`, `failed_calls`, `error_rate`, `tokens_in`, `tokens_out`, `tokens_estimated_calls`, `cost_usd`, `cost_per_token`, `tiers`; filter `project_id`/`run_id`/`role`/`tier` giống `summary()` (project join `execution_runs`, loại `run_id` NULL; rỗng/absent bỏ qua; SQL bind, khớp chính xác); 0 row khớp ⇒ `[]`; cộng trong Python (không SQLite `SUM` — SEC-M029-C2) | parity exact SUM/COUNT per-row; sorted; `[]` khi rỗng | P9 §2; report §4.5; usage.py:136-209 |
| BR-11 | Ngữ nghĩa chỉ số: `error_rate = failed_calls / calls` float `[0,1]` (`0.0` khi 0 lỗi; tính trên `status='FAILED'` — OD-9); `cost_usd` = tổng `Decimal` `tokens_in/1e6*input + tokens_out/1e6*output` (float JSON); nhóm có row mang token mà model thiếu giá ⇒ `cost_usd = cost_per_token = null`; row 0 token đóng góp cost 0; `cost_per_token = cost_usd / (tokens_in + tokens_out)` (`null` khi tổng token 0) — OD-10 | 2/8 USD/Mtok + 1000/500 ⇒ `cost_usd=0.006`, `cost_per_token=0.000004` sai số 0; thiếu giá ⇒ null | report §4.5; F-097 AC-8; OD-2 |
| BR-12 | Back-compat: `summary()` 7 key, `budget_status`/`spent_totals`, `/usage/summary`, `/usage/budget`, `LedgeredClient` 1 row/call + fault log-only giữ nguyên; 0 route/query/settings/dependency mới; không đổi `WS_EVENT_NAMES`/verdict/`models.bindings`; caller không tier diff 0; F-126 không sửa `migrations.py` | 7 key y hệt; test M-029 cũ xanh; 0 dependency mới | F-096 AC-4/AC-6; F-097 AC-12; P9 §5 |
| NFR-1 | Bảo mật/quyền riêng: tier chỉ là nhãn (`^[a-z0-9][a-z0-9_-]{0,31}$`), không bao giờ là prompt/response/secret; leak-scan sentinel 0 trong `llm_usage`/output/log; không route mới nên TM-1 bearer giữ nguyên | leak-scan 0; 0 route mới | P9 §5; F-096 AC-5; usage_router.py |
| NFR-2 | Hiệu năng & khả kiểm: một pass over `llm_usage`, cộng Python int64-clamp, `Decimal` chính xác, 0 network/subprocess, output tất định sorted; index `idx_llm_usage_role_model_created` khi v10 có; mọi giá trị truy vết được về row ledger | parity SUM/COUNT exact; deterministic output | P9 §4; report §4.5; migrations.py:507-547 |

## Ràng buộc & Ranh giới dữ liệu/Quyền
- **Seam F-126 (chỉ file này + test):** `services/agent-orchestrator/app/llm/usage.py` (`tier` trên `CallContext`/`UsageRow`/insert + hàm tổng hợp mới); consumer in-process M-034/F-113; không có HTTP route mới.
- **Chuyển giao schema (không tự sửa):** `migrations.py` (head `SCHEMA_VERSION = 9`, `migrations.py:36`) thuộc duy nhất M-002/F-106 (một bước v9→v10, OD-8); DDL F-126 cần đưa vào bước đó: `ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'`; `CREATE INDEX idx_llm_usage_role_model_created ON llm_usage(role, model, created_at)`.
- **Dữ liệu/Quyền:** `llm_usage` vẫn content-free (không prompt/response/tool args/error text/secret/cột cost); cost tính lúc đọc (OD-2); `/usage/*` sau `_require_settings_token` (401 trước khi đọc) không đổi; không sửa `migrations.py`, `usage_router.py`, `runtime.py`, `catalog.py`, file M-028/M-030/M-034, `docs/intel/**`; không copy mã `knowledges/` (D-10).

## Open Decisions
- **OD-8** — Cột `llm_usage.tier` do M-002/F-106 land trong bước v9→v10 duy nhất; mặc định F-126 khai báo DDL need ở trên và chịu được DB v9 (ghi 15 cột, đọc tier `"unassigned"`) cho tới khi v10 land; trước release F-106 phải land cột + index. Owner: product owner + M-002/F-106 designer.
- **OD-9** — `error_rate` nguồn: report §4.5 ghi "parse fail/verdict fail" nhưng ledger v8 chỉ có `status` OK/FAILED; mặc định `FAILED/calls` trên ledger, tín hiệu parse/verdict (M-030) để M-034/F-113 ghép khi chấm điểm. Owner: product owner + M-034 designer.
- **OD-10** — `cost_per_token` mặc định là USD/token trộn `cost_usd/(tokens_in+tokens_out)`; phương án khác (per 1M token, tách input/output) để designer/M-034 chốt. Owner: solution designer + M-034 designer.
- **OD-11** — Vocabulary tier (0–4 theo report §5) thuộc M-028/F-125 (role→tier) + M-034/F-112 (bump theo complexity); mặc định F-126 lưu/trả tier nguyên nhãn ngắn (không enum 0–4 trong `usage.py`). Owner: M-028/F-125 + M-034 designer.
