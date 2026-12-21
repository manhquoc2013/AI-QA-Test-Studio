---
id: F-097
name: "Model Pricing Catalog & Budget Guard"
slug: pricing-budget-guard
module-id: M-029
status: proposed
classification: local
priority: medium
created: "2026-12-19T02:56:23Z"
last-updated: "2026-12-21T06:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/models/model_catalog.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/api/usage_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_pricing_catalog.py
  - services/agent-orchestrator/tests/test/test_budget_guard.py
---
# Feature: Model Pricing Catalog & Budget Guard

## Description

F-097 bổ sung catalog giá token và capability cho model (`tools`/`vision`/`reasoning`/`context_window`) để tính chi phí từ ledger `llm_usage` và áp trần ngân sách mỗi run. Catalog là bảng read-only khớp model id chính xác (không tự đoán giá, không gọi mạng); cost = `tokens_in/1e6*input_usd_per_mtok + tokens_out/1e6*output_usd_per_mtok` tính lúc đọc, null khi thiếu giá. Hai settings key có kiểu trên M-015 — `usage.budget.max_tokens_per_run` (int, mặc định `null`) và `usage.budget.max_cost_usd_per_run` (number, mặc định `null`) — với `null` nghĩa là không giới hạn; khi đặt trần, runtime kiểm pre-call (ước lượng call + đã tiêu trong run) và vượt thì ném typed `BudgetExceeded` trước khi gửi request tới provider (0 request). API `GET /usage/budget` trả limits/spent/remaining sau token gate.

## Business Intent

Không có giá token trong catalog và không có trần ngân sách theo run, không thể biết một chiến dịch tốn bao nhiêu hay chặn một vòng lặp agent đốt token vô hạn trước khi gửi request; `_tokens_used` hiện chỉ sống trong bộ nhớ một runtime. Mục đích của F-097 là định giá chi phí đúng theo ledger, cho phép giới hạn token/chi phí opt-in theo scope (không cấu hình = hành vi y hệt hiện tại), giữ nguyên nguyên tắc không tự đoán giá và không gửi request khi đã vượt trần.

## Flow Summary

- **Main:** operator (hoặc mã mặc định) đọc catalog giá/capability theo model id → step runtime ước lượng token call (prompt estimate + `max_tokens` ceiling) và đã tiêu trong run (SUM row `llm_usage` theo `run_id`) → quy đổi cost estimate bằng giá catalog nếu có → so trần hiệu lực `usage.budget.*` từ ladder M-015 → trong trần thì gọi provider; `GET /usage/summary` tính cost từ tokens thực/ước lượng × giá; `GET /usage/budget?run_id=` trả limits/spent/remaining.
- **Alternate:** không settings row P8 hoặc cả hai trần `null` ⇒ không guard, hành vi và số call y hệt baseline (golden diff 0); model không có trong catalog ⇒ price null, cost null, cost guard bỏ qua (không chặn, không đoán); không có run context ⇒ spent lấy từ bộ đếm in-memory của runtime (OD-7); `GET /usage/budget` không có `run_id` ⇒ chỉ trả limits, spent/remaining null; trần cost đặt nhưng model chưa có giá ⇒ không chặn.
- **Error:** vượt trần token/cost ⇒ typed `BudgetExceeded` (reason `budget_exceeded`, `limit_kind` = `tokens`/`cost`, `limit`, `spent`, `estimated`), step FAILED, 0 request tới provider, 0 row `llm_usage`; settings value sai kiểu/miền (số âm, không phải int/number, NaN/inf, bool) ⇒ 422 typed, 0 row `app_settings` + 0 row audit; thiếu/sai token ⇒ 401 trước khi đọc; app instance không kèm key ⇒ 503 `not_registered`, không 500; entry catalog có giá âm/sai kiểu ⇒ bị từ chối khi load catalog (không âm thầm bỏ qua) [derived: nguồn chỉ nói "không tự đoán giá"]; row `llm_usage` có token nhưng thiếu giá ⇒ `cost_usd` null, không báo lỗi.

## Acceptance Criteria

- **AC-7 (Must):** Given catalog giá/capability của M-029, when tra một model id, then catalog là dữ liệu read-only trong mã (`app/models/`, bổ sung cạnh `model_catalog.py`) keyed theo model id chính xác, mỗi entry có `input_usd_per_mtok` ≥ 0, `output_usd_per_mtok` ≥ 0 và capability flag `tools`, `vision`, `reasoning`, `context_window`; khớp chính xác model id (không fuzzy/prefix/không phân biệt hoa-thường); model lạ ⇒ price null, capability null (không tự đoán); tra catalog phát sinh 0 network call, 0 subprocess, 0 `eval`/`exec`; danh sách model khả dụng vẫn lấy từ endpoint `/models` của provider (`model_catalog.py`), catalog giá chỉ là annotation bổ sung; entry giá âm/sai kiểu bị từ chối khi load. [nguồn: phu-luc-P8 §C F-097 "Catalog giá token + capability (`tools`/`vision`/`reasoning`/`context_window`), `provider` giá 2/8 USD/Mtok + usage 1000/500 → cost = 0.006 USD (sai số 0); thiếu giá → cost null"; bo-sung-P8 §2.2 "Model catalog chưa có giá token hay capability flag (tools/vision/reasoning/context window) phục vụ chọn model theo chi phí."; §C F-097 ghi chú "Không tự đoán giá"]

- **AC-8 (Must):** Given các row `llm_usage` có `tokens_in`/`tokens_out` và catalog giá, when tính cost cho row/summary, then với giá `2/8 USD/Mtok` và usage `1000/500` ⇒ cost = `0.006 USD` sai số 0 (decimal chính xác, không dấu phẩy động tích lũy); row có token mà model không có giá (hoặc thiếu một trong hai giá) ⇒ row cost null và `cost_usd` của `GET /usage/summary` là null khi có bất kỳ row đóng góp nào thiếu giá (không tự đoán, không bỏ qua âm thầm); row 0 token đóng góp 0; `GET /usage/summary` `cost_usd` bằng tổng cost các row khớp filter; cost không lưu cột mới trong `llm_usage` (tính lúc đọc — OD-2). [nguồn: phu-luc-P8 §D F-097(1) "provider giá 2/8 USD/Mtok + usage 1000/500 → cost = 0.006 USD (sai số 0); thiếu giá → cost null"; §C F-097 "cost vào ledger (null nếu thiếu giá)"; §E không có cột cost]

- **AC-9 (Must):** Given `usage.budget.max_tokens_per_run = N` (int ≥ 0) có hiệu lực qua ladder M-015, when runtime chuẩn bị gọi LLM trong một run, then trước khi gửi request runtime tính `spent + estimated` (spent = SUM `tokens_in + tokens_out` các row `llm_usage` của `run_id`, hoặc `_tokens_used` in-memory khi không có run context — OD-7; estimated = ước lượng prompt + `max_tokens` ceiling theo công thức hiện có, sau `max_tokens_cap` F-093 nếu có); nếu `spent + estimated > N` ⇒ ném typed `BudgetExceeded` (reason `budget_exceeded`, `limit_kind='tokens'`, `limit=N`, `spent`, `estimated`), step FAILED, 0 request tới provider, 0 row `llm_usage` mới; nếu `<= N` ⇒ call diễn ra bình thường; trần `0` chặn mọi call; call ngay sau khi đã tiêu đúng bằng N vẫn bị chặn nếu estimate > 0. [nguồn: phu-luc-P8 §D F-097(2) "vượt `usage.budget.max_tokens_per_run` → `BudgetExceeded` typed, 0 request gửi provider"; §C F-097 "trần `usage.budget.max_tokens_per_run`, `usage.budget.max_cost_usd_per_run`; vượt → typed `BudgetExceeded`, 0 request"; §F "`usage.budget.max_tokens_per_run` | int | `null`"]

- **AC-10 (Must):** Given `usage.budget.max_cost_usd_per_run = C` (number ≥ 0) có hiệu lực và catalog giá, when runtime chuẩn bị gọi LLM trong một run, then estimate cost = estimated tokens × giá catalog của model (decimal chính xác), spent cost = tổng cost các row đã có giá của run; nếu `spent cost + estimate cost > C` ⇒ typed `BudgetExceeded` (`limit_kind='cost'`, `limit=C`, `spent`, `estimated`), 0 request, 0 row; nếu model không có giá ⇒ cost guard không đánh giá được và không chặn (call proceeds, cost null — không tự đoán giá); guard token và cost đều chạy pre-call sau SecretMasker + skill gate và trước adapter (thứ tự mask → skill → budget → adapter), nên request vượt trần không bao giờ rời máy. [nguồn: phu-luc-P8 §C F-097 "trần `usage.budget.max_tokens_per_run`, `usage.budget.max_cost_usd_per_run` … vượt → typed `BudgetExceeded`, 0 request"; §A.2 "giữ nguyên thứ tự hiện có (SecretMasker → skill gate → budget → adapter)"; §D F-097(2); §F "`usage.budget.max_cost_usd_per_run` | number | `null`"]

- **AC-11 (Must):** Given settings registry M-015 và app `create_app(settings_keys=SHIPPED_SETTING_KEYS)`, when đọc/ghi `usage.budget.max_tokens_per_run` (int ≥ 0, default null) và `usage.budget.max_cost_usd_per_run` (number ≥ 0, default null) qua settings API/store, then hai key đăng ký typed, non-secret, hỗ trợ ladder scope, ghi hợp lệ ⇒ 1 row `app_settings_audit`/write, ghi sai kiểu/miền (số âm, float cho key int, string, bool, NaN/inf) ⇒ 422 typed, 0 row `app_settings` + 0 row audit, 0 secret trong response/audit; `GET /usage/budget?run_id=` (có token) trả `{limits: {max_tokens_per_run, max_cost_usd_per_run}, spent: {tokens, cost_usd}, remaining: {tokens, cost_usd}}` với `remaining` clamp ≥ 0, `remaining` null khi limit null, `cost` spent/remaining null khi thiếu giá/không có run context, không có `run_id` ⇒ chỉ limits + spent/remaining null; app default `create_app()` vẫn boot với `DEFAULT_SETTING_KEYS=()`. [nguồn: phu-luc-P8 §F "Settings: `usage.budget.max_tokens_per_run` | int | `null`; `usage.budget.max_cost_usd_per_run` | number | `null`; … `GET /usage/budget` (remaining/limits)"; §C F-097; §A.6]

- **AC-12 (Must):** Given app/DB mặc định không có settings row P8 (trần token/cost `null`) và một bộ fixture step LLM, when chạy cùng fixture với baseline trước M-029, then payload gửi provider, thứ tự/ số provider call, kết quả step và checkpoint y hệt baseline (golden diff 0); 0 request/0 row `llm_usage` phát sinh thêm vì guard; F-097 không thêm migration/bước nào vào `migrations.py` (chỉ dùng bảng v8 do F-096 land), 0 bảng/cột/index mới, 0 dependency runtime; khi chỉ cost guard bật nhưng model chưa có giá ⇒ số call vẫn y hệt baseline. [nguồn: phu-luc-P8 §D F-097(3) "trần `null` → hành vi và số call y hệt baseline (diff 0)"; §A.2 "không có settings row P8 ⇒ hành vi, prompt, payload … y hệt hiện tại"; §A.1 migration duy nhất do F-096; §G "golden snapshot \"mặc định = hành vi cũ\" cho F-093/F-095/F-097/F-101"]

## In Scope

- Catalog giá token + capability (`tools`/`vision`/`reasoning`/`context_window`) read-only trong `app/models/` (bổ sung cạnh `app/models/model_catalog.py`), tra khớp model id chính xác, không network/không đoán
- Tính cost lúc đọc từ `llm_usage.tokens_in/tokens_out` × giá catalog (decimal chính xác, null nếu thiếu giá) và trả trong `GET /usage/summary.cost_usd`
- Budget guard pre-call trong `app/agents/runtime.py` cho `usage.budget.max_tokens_per_run` và `usage.budget.max_cost_usd_per_run`, ném typed `BudgetExceeded` trước adapter (0 request)
- Hai settings key trên `app/settings/registry.py` + `SHIPPED_SETTING_KEYS` (`app/api/server.py`) với validation typed/ladder/audit
- `GET /usage/budget` (trong `app/api/usage_router.py`) trả limits/spent/remaining sau token gate
- Test `services/agent-orchestrator/tests/test/test_pricing_catalog.py`, `services/agent-orchestrator/tests/test/test_budget_guard.py` + leak-scan secret cho F-097 + golden snapshot mặc định

## Out of Scope

- Không tự đoán giá/không fuzzy match/không fetch bảng giá qua mạng; không thêm cột `cost` hay bảng pricing vào schema (OD-2, OD-5)
- Không thêm settings key khác ngoài hai key `usage.budget.*` (ngưỡng cooldown thuộc F-098; nội dung catalog thuộc OD-5)
- Không ghi ledger usage (F-096), không cooldown/circuit breaker (F-098), không eval/scorecard (M-030), không retention/prune (M-031), không UI mới
- Không đổi hành vi guard `budget_tokens` của profile F-093; không đổi payload/thứ tự hook mặc định; không đổi `models.bindings`, verdict machine, `WS_EVENT_NAMES`
- Không gọi model/mạng thật khi test; không copy mã `knowledges/` (D-10); không sửa `migrations.py`, `docs/intel/**` hay module khác

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Bearer TM-1) | configure & read | Ghi `usage.budget.*` qua settings API (audit `local:operator`), đọc `GET /usage/budget`; 401 trước khi đọc/ghi khi thiếu/sai token |
| `AgentRuntime` | enforce budget | Đọc trần hiệu lực từ settings ladder M-015, tính spent + estimate pre-call, ném `BudgetExceeded` trước adapter; 0 request khi vượt |
| Catalog giá (`app/models/`) | read-only | Keyed model id chính xác; không secret, không network; cập nhật entry qua PR/designer, không runtime write |
| Settings registry M-015 | validate/audit | Typed int/number, non-secret, ladder; 1 audit row/write, 0 khi 422 |
| Caller chưa xác thực | none | 401 trước khi đọc/ghi |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `PricingEntry` (catalog) | `model_id` chính xác → `input_usd_per_mtok` ≥ 0, `output_usd_per_mtok` ≥ 0, `capabilities {tools, vision, reasoning, context_window}`; read-only; model lạ ⇒ null |
| `usage.budget.max_tokens_per_run` (settings) | int ≥ 0 hoặc `null` (mặc định `null` = không giới hạn), non-secret, ladder M-015 + audit |
| `usage.budget.max_cost_usd_per_run` (settings) | number ≥ 0 (USD/run) hoặc `null`, non-secret, ladder M-015 + audit |
| `BudgetExceeded` (typed error) | Reason `budget_exceeded`; fields `limit_kind` (`tokens`/`cost`), `limit`, `spent`, `estimated`; step FAILED, 0 request, 0 row |
| `BudgetStatus` | JSON `GET /usage/budget`: `{limits: {max_tokens_per_run, max_cost_usd_per_run}, spent: {tokens, cost_usd}, remaining: {tokens, cost_usd}}` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-5 | Catalog khớp model id chính xác (không fuzzy, không network, không đoán giá); cost = `tokens_in/1e6*input + tokens_out/1e6*output` bằng decimal chính xác; row có token mà thiếu giá ⇒ `cost_usd=null` | catalog/cost | §C F-097, §D F-097(1), §2.2 |
| BR-6 | Budget guard opt-in: hai key `usage.budget.*` (int/number ≥ 0 hoặc null, non-secret, ladder M-015 + audit); pre-call estimate + spent > trần ⇒ typed `BudgetExceeded` (reason `budget_exceeded`, 0 request, 0 row); model thiếu giá ⇒ bỏ qua cost guard; `null` ⇒ không guard; settings sai ⇒ 422 typed, 0 write/0 audit | runtime/settings/API | §D F-097(2)(3), §C F-097, §F, §A.2, §A.7, runtime.py:741-763 |
| BR-8 | Back-compat: `null` limits ⇒ hành vi/payload/số call y hệt baseline (diff 0); 0 dependency runtime mới; không đổi `WS_EVENT_NAMES`/verdict/`models.bindings`; F-097 không chạm `migrations.py` | cross-cutting | §A.2, §A.6, §A.7, §D F-097(3) |

## Testing Strategy

Test bắt buộc (phu-luc-P8 §G): `services/agent-orchestrator/tests/test/test_pricing_catalog.py` — tra đúng model id có giá, model lạ ⇒ null, entry giá âm/sai kiểu bị từ chối, 0 network/subprocess/eval; cost 2/8 USD/Mtok + 1000/500 = 0.006 sai số 0, thiếu giá ⇒ summary `cost_usd=null`; `services/agent-orchestrator/tests/test/test_budget_guard.py` — trần token vượt ⇒ `BudgetExceeded` typed + 0 request provider (spy) + 0 row; trần cost vượt ⇒ typed; model thiếu giá bỏ qua cost guard; trần null ⇒ golden diff 0 (payload/số call y hệt); settings 422 + audit row; `GET /usage/budget` remaining/clamp/null; leak-scan secret cho F-097 (settings/audit/response 0 secret). Lệnh (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_pricing_catalog.py tests/test/test_budget_guard.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py` (cwd `.`); gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Không gọi model thật, không gọi mạng. (QA wave 1 có thể mở rộng chi tiết.) KB tham chiếu (chỉ đọc, không copy — D-10): KB-103, KB-105, KB-107, KB-109..KB-111, KB-113..KB-115, KB-120, KB-122, KB-127.
