---
id: F-096
name: LLM Usage & Latency Ledger
slug: llm-usage-ledger
module-id: M-029
status: proposed
classification: local
priority: high
created: 2026-12-19T02:56:21Z
last-updated: 2026-12-21T06:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/app/llm/adapter.py
  - services/agent-orchestrator/app/llm/factory.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/api/usage_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_usage_migration_v8.py
  - services/agent-orchestrator/tests/test/test_usage_ledger.py
---
# Feature: LLM Usage & Latency Ledger

## Description

F-096 ghi lại số liệu sử dụng LLM thực tế cho từng call thay vì chỉ ước lượng `len//4` trong bộ nhớ: adapter đọc `usage` (prompt/completion tokens) mà provider trả về (thiếu hoặc sai định dạng thì đánh dấu ước lượng), đo `latency_ms` quanh call, ghi nhận `fallback_used`; `AgentRuntime`/ledger ghi đúng một row `llm_usage` cho mỗi call (kể cả retry và fallback) với `step_key`, `role`, `provider_id`, `model`, `prompt_id`/`prompt_version`, `run_id`, `status`. Bảng `llm_usage` được tạo trong bước migration `v7→v8` duy nhất mà F-096 land (cùng `eval_scorecards`, `campaign_scorecards`, `idx_runs_case_created` theo §E). Ledger chỉ chứa số liệu, tuyệt đối không lưu prompt/response/tool arguments/secret. API `GET /usage/summary?project_id=&run_id=&role=` tổng hợp tokens, cost, calls, latency p50/p95 và fallback_calls sau token gate.

## Business Intent

Hiện tại adapter bỏ qua `usage` của nhà cung cấp và runtime chỉ ước lượng token trong bộ nhớ một phiên (`TOKENS_PER_CHAR = 4`, `_tokens_used`), nên không đo được chi phí, độ trễ hay tỷ lệ fallback theo role/model/project/run; cũng không có dữ liệu bền để M-030 làm scorecard. F-096 tạo nền số liệu đo được, bền và không rò rỉ nội dung, đồng thời giữ tương thích ngược hoàn toàn (không có settings row P8 ⇒ hành vi/payload/số call y hệt hiện tại).

## Flow Summary

- **Main:** một step gọi LLM qua `AgentRuntime` → SecretMasker → skill gate → budget gate (F-097) → `LLMFactory` chọn provider/fallback (breaker F-098) → adapter đo `latency_ms` quanh call và đọc `usage` trong response → runtime/ledger ghi đúng 1 row `llm_usage` cho call đó (`step_key`, `role`, `provider_id`, `model`, `prompt_id`/`prompt_version`, `tokens_in`/`tokens_out`, `tokens_estimated`, `latency_ms`, `fallback_used`, `status`, `run_id`) → `GET /usage/summary` tổng hợp theo filter `project_id`/`run_id`/`role`.
- **Alternate:** provider trả `usage` hợp lệ ⇒ `tokens_estimated=0`; provider không trả `usage` ⇒ `tokens_estimated=1`, tokens = ceil(len/4) tất định; call ngoài execution run ⇒ `run_id=NULL`; runtime không gắn role ⇒ `role='unassigned'` (OD-3); `GET /usage/summary` khi 0 row ⇒ tokens/calls = 0, `cost_usd`/latency = null; app dựng không kèm key mới ⇒ `/usage/*` không 500.
- **Error:** provider call lỗi vẫn ghi 1 row `status='FAILED'` (tokens 0 hoặc usage có được, `latency_ms` đo tới lúc lỗi); retry N lần + fallback ⇒ N+1 row khớp số provider call; lỗi ghi ledger chỉ log, không làm đổi kết quả call; thiếu/sai token ⇒ 401 trước khi đọc; app instance không đăng ký key ⇒ 503 `not_registered`; migration v7 fixture hỏng/không idempotent ⇒ fail loudly, rollback cả bước.

## Acceptance Criteria

- **AC-1 (Must):** Given một database v7 (fixture) hoặc DB mới và bước `_v8_*` trong `app/storage/migrations.py`, when gọi `migrate()`, then `SCHEMA_VERSION = 8`, `PRAGMA user_version = 8`; bảng `llm_usage` đúng 15 cột §E (`id` PK, `run_id`, `step_key` NOT NULL, `role` NOT NULL, `provider_id` NOT NULL, `model` NOT NULL, `prompt_id`, `prompt_version`, `tokens_in` INTEGER ≥ 0 DEFAULT 0, `tokens_out` INTEGER ≥ 0 DEFAULT 0, `tokens_estimated` 0/1, `latency_ms`, `fallback_used` 0/1, `status` CHECK `IN ('OK','FAILED')`, `created_at` NOT NULL) cùng 2 index `idx_llm_usage_run ON llm_usage(run_id)` và `idx_llm_usage_role_created ON llm_usage(role, created_at)`; `eval_scorecards` (+ `idx_eval_suite_created ON eval_scorecards(suite, created_at)`), `campaign_scorecards` (`campaign_id` FK `campaigns(id) ON DELETE CASCADE`), `idx_runs_case_created ON execution_runs(case_id, created_at)` được tạo cùng trong một bước `v7→v8`; bước chạy trong `BEGIN IMMEDIATE`, idempotent (chạy lại tại head no-op), 0 mất dữ liệu v7, 0 bảng v1..v7 bị đổi; các pin `SCHEMA_VERSION` hiện có trong test cũ (`test_migration_ladder_projects.py:65`, `test_account_lease.py:392`) được cập nhật thành 8 trong cùng wave; không module nào khác sửa `migrations.py`. [nguồn: phu-luc-P8 §A.1 "Một bước migration duy nhất của P8 (`v7→v8`) chứa bảng `llm_usage`, `eval_scorecards`, `campaign_scorecards` + index; F-096 (M-029) land trước, module khác không chạm `migrations.py`."; §E "Ladder: thêm `_v8_*` vào `app/storage/migrations.py` (transaction `BEGIN IMMEDIATE`, idempotent), `SCHEMA_VERSION = 8`. Không đổi bảng v1..v7."; module-brief §Purpose "Một bước migration v7→v8 duy nhất do F-096 land; các module khác không chạm migrations.py"]

- **AC-2 (Must):** Given provider fixture trả `usage: {prompt_tokens: 120, completion_tokens: 30}` và fixture không trả `usage` (hoặc `usage` sai định dạng/thiếu field/giá trị âm), when adapter hoàn tất call, then fixture có usage ⇒ row `tokens_in=120`, `tokens_out=30`, `tokens_estimated=0`; fixture thiếu/sai usage ⇒ `tokens_in = ceil(len(outbound)/4)`, `tokens_out = ceil(len(reply content + tool_calls)/4)`, `tokens_estimated=1` (ước lượng tất định, 0 lần gọi mạng thêm); `LLMReply` thêm field usage optional có default nên constructor/test cũ không đổi; `ScriptedLLM` hỗ trợ fixture usage; `latency_ms` là số nguyên ≥ 0 đo quanh call bằng clock monotonic/injectable. [nguồn: phu-luc-P8 §D F-096(1) "provider fixture trả `usage` 120/30 → row ghi 120/30, `tokens_estimated=0`; provider không trả usage → `tokens_estimated=1`, tokens ≈ len/4"; §C F-096 "Adapter đọc `usage` (prompt/completion tokens) hoặc đánh dấu ước lượng; đo latency, fallback_used"; §A.6 "clock injectable cho circuit breaker/tests"]

- **AC-3 (Must):** Given một step gọi LLM qua runtime (vòng tool, retry attempt, call primary, call fallback) trong hoặc ngoài một execution run, when call kết thúc (OK hoặc lỗi), then mỗi call phát sinh đúng 1 row `llm_usage`: `step_key` NOT NULL đúng key của step, `role` canonical theo catalog (hoặc `unassigned` khi runtime không gắn role — OD-3), `provider_id`/`model` của provider thực sự được gọi, `run_id` = `execution_runs.id` nếu trong run else NULL, `status='OK'`/`'FAILED'`, `fallback_used=1` chỉ cho call fallback, `prompt_id`/`prompt_version` từ F-095 nếu có else NULL, `created_at` UTC; retry N lần + fallback ⇒ N+1 row khớp số provider call; call lỗi vẫn có row FAILED; lỗi ghi ledger chỉ log, không làm đổi kết quả call. [nguồn: phu-luc-P8 §D F-096(2) "mọi call qua runtime (kể cả retry và fallback) sinh đúng 1 row/call với role/provider/model/step_key"; §E cột bảng; §D F-098(1) "lần 4 không gọi primary (0 request) mà dùng fallback"]

- **AC-4 (Must):** Given các row `llm_usage` có sẵn và app dựng bằng `create_app(settings_keys=SHIPPED_SETTING_KEYS)` (hoặc `create_app()` mặc định), when gọi `GET /usage/summary?project_id=&run_id=&role=` với các tổ hợp filter, then trả đúng 7 key `{tokens_in, tokens_out, cost_usd, calls, latency_p50_ms, latency_p95_ms, fallback_calls}`; `tokens_in`/`tokens_out`/`calls`/`fallback_calls` bằng SQL SUM/COUNT trên các row khớp; filter `run_id`/`role` khớp chính xác; filter `project_id` join `llm_usage.run_id` → `execution_runs.id` → `execution_runs.project_id` (row `run_id=NULL` không tính); `latency_p50_ms`/`latency_p95_ms` tính nearest-rank tất định trên `latency_ms` khác NULL, null nếu không có giá trị; 0 row ⇒ tokens/calls/fallback_calls = 0, `cost_usd`/latency = null; thiếu/sai token ⇒ 401 trước khi đọc; app không kèm key mới ⇒ 503 `not_registered`, không 500. [nguồn: phu-luc-P8 §F "Usage: `GET /usage/summary?project_id=&run_id=&role=` → `{tokens_in, tokens_out, cost_usd, calls, latency_p50_ms, latency_p95_ms, fallback_calls}`"; §D F-096(3) "`GET /usage/summary` tổng khớp `SUM(rows)`"; §F "API (sau token dependency loopback hiện có)"]

- **AC-5 (Must):** Given prompt/response chứa sentinel giống secret (API key/JWT/password, kể cả đã được SecretMasker mask) và một step chạy xong, when quét DB (row + bytes), file log, response `/usage/*` và audit, then 0 sentinel/0 prompt/0 response/0 tool arguments xuất hiện; `llm_usage` không có cột/JSON chứa nội dung; thứ tự hook giữ nguyên SecretMasker → skill gate → budget → adapter; API summary chỉ trả số liệu tổng hợp, không trả danh sách prompt/response. [nguồn: phu-luc-P8 §A.3 "Không lưu nội dung prompt/response trong ledger hay scorecard — chỉ số liệu; secret mask giữ nguyên thứ tự hiện có (SecretMasker → skill gate → budget → adapter)."; §D F-096(3) "DB không chứa prompt/response/secret (leak-scan)"; §G "leak-scan secret cho F-096/F-097"]

- **AC-6 (Must):** Given app mặc định không có settings row P8 và các test hiện có (F-016/F-060/replay cache/agent), when chạy bước LLM qua runtime, then payload gửi provider (temperature 0.0, 4 field binding, 5 role key `models.bindings`), số provider call, kết quả replay `step_key` và `StepRecord`/checkpoint y hệt baseline (golden diff 0); `models.bindings` vẫn đủ 5 role key; `WS_EVENT_NAMES` vẫn 8 tên, verdict machine không đổi; không thêm dependency runtime (stdlib + SQLite); `DEFAULT_SETTING_KEYS` vẫn `()` và `create_app()` không truyền key vẫn boot. [nguồn: phu-luc-P8 §A.2 "không có settings row P8 ⇒ hành vi, prompt, payload (temperature 0.0, 4 field binding, 5 role key) y hệt hiện tại."; §A.6 "Không thêm phụ thuộc runtime: stdlib + SQLite"; §G "golden snapshot \"mặc định = hành vi cũ\" cho F-093/F-095/F-097/F-101"]

## In Scope

- Bước migration `v7→v8` duy nhất trong `app/storage/migrations.py` với toàn bộ DDL §E (`llm_usage` + 2 index, `eval_scorecards` + index, `campaign_scorecards`, `idx_runs_case_created`), `SCHEMA_VERSION = 8`, cập nhật pin test cũ 7→8
- Adapter `app/llm/adapter.py`: đọc `usage` provider, thêm field usage optional vào `LLMReply`, hỗ trợ fixture trong `ScriptedLLM`, đo `latency_ms`; không đổi payload gửi provider
- Ghi ledger 1 row/call tại runtime/factory (`app/agents/runtime.py`, `app/llm/factory.py`) gồm cả retry/fallback/lỗi; truyền `run_id`, `step_key`, `role`, `prompt_id`/`prompt_version`
- `app/api/usage_router.py` (mới) + `app/api/server.py`: `GET /usage/summary?project_id=&run_id=&role=` sau token gate; đăng ký router
- Test `services/agent-orchestrator/tests/test/test_usage_migration_v8.py`, `services/agent-orchestrator/tests/test/test_usage_ledger.py` + leak-scan; cập nhật các pin `SCHEMA_VERSION` hiện có

## Out of Scope

- Không lưu prompt/response/tool arguments/nội dung lỗi/secret trong ledger, API, log hay audit
- Không lưu cột `cost` trong `llm_usage` (cost tính lúc đọc ở F-097 — OD-2); không bảng usage theo project riêng (lọc project qua `run_id`→`execution_runs`)
- Không tính budget/cost guard (F-097), không cooldown/circuit breaker (F-098), không eval/scorecard (M-030), không retention/prune/CI (M-031)
- Không thêm UI; không đổi `models.bindings` (5 role key/4 field), replay cache, `WS_EVENT_NAMES`, verdict machine; không thêm dependency runtime; không đổi payload/hành vi mặc định khi không có settings row P8
- Không gọi model/mạng thật khi test; không copy mã `knowledges/` (D-10); không sửa `docs/intel/**` hay module khác

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Bearer TM-1) | read summary | `GET /usage/summary` sau token gate; chỉ đọc số liệu tổng hợp; 401 trước khi đọc khi thiếu/sai token; audit `local:operator` |
| `AgentRuntime` / `LLMFactory` / adapter | write ledger | Ghi đúng 1 row/call sau khi provider call kết thúc (OK/FAILED); không ghi nội dung prompt/response; lỗi ghi chỉ log |
| `migrations.py` (ladder M-009) | migrate schema | F-096 là chủ duy nhất bước v8; `BEGIN IMMEDIATE`, idempotent; module khác không chạm |
| `Orchestrator` | provide run_id | Cung cấp `run_id = execution_runs.id` cho call trong run; ngoài run `run_id=NULL` |
| Caller chưa xác thực | none | 401 trước khi đọc |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `llm_usage` (bảng v8) | 15 cột §E: `id` PK, `run_id` (nullable, không FK để giữ ledger khi run bị xoá), `step_key` NOT NULL, `role` NOT NULL (canonical hoặc `unassigned`), `provider_id` NOT NULL, `model` NOT NULL, `prompt_id`/`prompt_version` nullable (F-095), `tokens_in`/`tokens_out` INTEGER ≥ 0 DEFAULT 0, `tokens_estimated` 0/1, `latency_ms` INTEGER nullable (≥ 0), `fallback_used` 0/1, `status` `OK`/`FAILED`, `created_at` UTC; 2 index `idx_llm_usage_run`, `idx_llm_usage_role_created` |
| `LLMReply.usage` / `LLMUsageRow` | Dữ liệu đo một call (tokens provider hoặc ước lượng, `latency_ms`, estimated flag); `LLMReply` thêm field usage optional default để tương thích ngược |
| `UsageSummary` | JSON 7 key của `GET /usage/summary`: `{tokens_in, tokens_out, cost_usd, calls, latency_p50_ms, latency_p95_ms, fallback_calls}` (cost do F-097 tính lúc đọc; F-096 trả null khi chưa có catalog/thiếu giá) |
| `_v8_*` schema step | Bước trong `app/storage/migrations.py` tạo `llm_usage`, `eval_scorecards`, `campaign_scorecards`, `idx_runs_case_created`; `SCHEMA_VERSION = 8` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Một migration `v7→v8` duy nhất do F-096 land (toàn bộ DDL §E); module khác không chạm `migrations.py`; idempotent, `BEGIN IMMEDIATE`, 0 đổi bảng v1..v7 | migrations/tests | §A.1, §E, module-brief §Purpose |
| BR-2 | Ledger không lưu prompt/response/tool args/secret; giữ thứ tự SecretMasker → skill gate → budget → adapter; leak-scan 0 sentinel | ledger/API/log | §A.3, §D F-096(3), AGENTS.md/ADR-006 |
| BR-3 | Mỗi call LLM qua runtime (chính, tool round, retry, fallback) = đúng 1 row/call với role/provider/model/step_key/status/fallback_used/run_id; `tokens_estimated=1` + ceil(len/4) khi provider không trả usage; `latency_ms` đo quanh call | runtime/adapter/ledger | §D F-096(1)(2), §E |
| BR-4 | `GET /usage/summary` 7 key sau token gate; tổng khớp SQL SUM/COUNT; filter project qua `run_id`→`execution_runs.project_id`; p50/p95 nearest-rank trên latency non-null; 0 row ⇒ zeros + null | API usage | §F, §D F-096(3) |
| BR-8 | Back-compat: không settings row P8 ⇒ payload/hành vi/số call y hệt baseline (temperature 0.0, 4 field binding, 5 role key); 0 dependency runtime mới; `WS_EVENT_NAMES`/verdict/`models.bindings` không đổi | cross-cutting | §A.2, §A.6, §A.7 |

## Testing Strategy

Test bắt buộc (phu-luc-P8 §G): `services/agent-orchestrator/tests/test/test_usage_migration_v8.py` — fresh DB và fixture v7 qua `migrate()` đạt `user_version=8`, đủ bảng/cột/index §E (kể cả CHECK constraints), chạy lại no-op, 0 mất dữ liệu, bảng v1..v7 không đổi; `services/agent-orchestrator/tests/test/test_usage_ledger.py` — fixture provider `usage` 120/30 ⇒ row 120/30 `tokens_estimated=0`, thiếu/sai usage ⇒ `tokens_estimated=1` tokens ≈ len/4; mỗi call/retry/fallback đúng 1 row; `GET /usage/summary` tổng khớp `SUM(rows)` theo `project_id`/`run_id`/`role`; leak-scan 0 prompt/response/secret trong DB/API/log; golden snapshot mặc định = hành vi cũ. Lệnh (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_usage_migration_v8.py tests/test/test_usage_ledger.py -q`; lint `python -m ruff check app tests`; bất biến `python scripts/check_layers.py` (cwd `.`); gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Không gọi model thật, không gọi mạng. (QA wave 1 có thể mở rộng chi tiết.) KB tham chiếu (chỉ đọc, không copy — D-10): KB-103, KB-105, KB-107, KB-109..KB-111, KB-113..KB-115, KB-120, KB-122, KB-127.
