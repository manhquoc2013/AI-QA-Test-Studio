---
id: F-127
name: "Cross-Model Evaluator for Misunderstanding Detection"
slug: evaluator-cross-model
module-id: M-030
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:14Z"
last-updated: "2026-12-22T10:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/evaluation/
  - services/agent-orchestrator/app/api/eval_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/tests/test/test_cross_model_evaluator.py
---

# Feature: Cross-Model Evaluator for Misunderstanding Detection

## Description

F-127 bổ sung evaluator cross-model trong `app/evaluation/` để phát hiện test case bị "hiểu sai vấn đề": case đã sinh (`title`/`objective`/`steps` trong `test_cases`) được đối chiếu với requirement gốc của project truy vấn từ FTS5 (`document_chunks_fts` qua `Repository.search_chunks`). Evaluator gọi LLM-as-judge qua `LLMFactory`/`AgentRuntime` bằng model **luôn khác** model sinh (chọn từ binding của role LLM khác trong catalog hiện có), trả `verdict` (`aligned`/`misunderstood`/`uncertain`) + `confidence` + `reason` + `requirement_chunk_ids` + `regeneration_hint`. Verdict thấp ⇒ tự gắn `review_flag = ASSUMPTION_NEEDS_REVIEW` (DB + payload, 1 transaction) và đề xuất tái sinh prompt rõ hơn; `aligned` đủ tin cậy ⇒ giữ nguyên flag. Mặc định opt-in tắt (`evaluation.cross_model.enabled=false`); harness offline F-099 vẫn 0 LLM/0 network.

## Business Intent

Case sinh từ yêu cầu ngắn/mơ hồ dễ lệch intent; cờ `ASSUMPTION_NEEDS_REVIEW` hiện chỉ bật theo heuristic (chat ngắn), chưa đối chiếu requirement gốc. Nếu để chính model sinh tự chấm thì thiên vị "tự chấm bài". Evaluator dùng model khác đối chiếu với chunk requirement gốc, đánh dấu case hiểu sai cho người duyệt kèm gợi ý tái sinh rõ ràng — hoàn tất phần "nhận diện hiểu sai" của mục tiêu harness tự học/tự tối ưu (mục tiêu 6), không phá tính tất định của eval harness offline.

## Flow Summary

**Main:** gọi đánh giá (seam `app.evaluation.cross_model` / `POST /eval/cross-model`) với `project_id` + `case_ids` → cờ opt-in bật → xác định model sinh (`generator_model` tường minh hoặc binding `generator_role`, mặc định `test_architect`) → chọn evaluator role có model khác → đọc case của project → `search_chunks` lấy chunk requirement → runtime gọi judge (prompt đã mask, schema verdict) → verdict thấp ⇒ ghi `review_flag = ASSUMPTION_NEEDS_REVIEW` + trả `regeneration_hint`; `aligned` và confidence ≥ 0.7 ⇒ không đổi flag. **Alternate:** không chunk nào khớp ⇒ `no_requirement_context` (0 LLM, 0 ghi); cờ tắt/không có settings row ⇒ `disabled` (0 LLM, 0 ghi); flag đã bật + verdict `aligned` ⇒ giữ nguyên, không tự xóa. **Error:** không có model khác ⇒ typed `cross_model_unavailable`/`same_model`; LLM lỗi/schema sai ⇒ typed error, không đổi flag; `case_id` lạ/khác project ⇒ 404 typed; thiếu/sai bearer ⇒ 401 trước đọc DB/LLM.

## Acceptance Criteria

- **AC-14 (Must):** Given evaluator bật (`evaluation.cross_model.enabled=true`) và có role LLM trong catalog (`test_architect`/`optimizer`) có binding model khác model sinh, when đánh giá một test case đã sinh của project (qua seam `app.evaluation.cross_model` hoặc `POST /eval/cross-model`), then lời gọi judge đi qua `LLMFactory`/`AgentRuntime` tới binding có `model` khác `generator_model` (tham số tường minh, nếu không có thì model của binding `generator_role`, mặc định `test_architect`), kết quả trả `generator_model` và `evaluator_model` với `evaluator_model != generator_model`; không bao giờ tự chấm bằng chính model sinh. [nguồn: ra-soat-kien-truc §4.6 "dùng **model đánh giá khác model sinh** (LLM-as-judge) để không tự thiên vị"; §5 "Model **khác** model sinh"]
- **AC-15 (Must):** Given evaluator bật nhưng mọi binding role LLM khả dụng (hoặc `evaluator_role` chỉ định tường minh) resolve ra cùng model với model sinh (hoặc không có role LLM nào được cấu hình), when gọi đánh giá, then trả lỗi/trạng thái typed `cross_model_unavailable` (hoặc `same_model` khi `evaluator_role` trùng model sinh), 0 lời gọi LLM, 0 thay đổi `review_flag` của mọi case. [nguồn: ra-soat §4.6 "model đánh giá khác model sinh"; §5 "tránh 'tự chấm bài'"] [derived: nguồn yêu cầu model khác nhưng không nêu hành vi khi không cấu hình được model khác]
- **AC-16 (Must):** Given project đã ingest tài liệu requirement (có chunk trong `document_chunks_fts`) và case có `title`/`objective`/`steps` trong `test_cases`, when đánh giá case, then evaluator truy vấn `Repository.search_chunks(project_id, query)` (chỉ cùng `project_id`, `top_k` mặc định 5 — OD-7) với query dựng tất định từ title/objective/steps, chỉ gửi case đã mask + các chunk tìm được cho judge, và trả `verdict ∈ {aligned, misunderstood, uncertain}`, `confidence ∈ [0,1]`, `reason`, `requirement_chunk_ids`; when không có chunk nào khớp, then kết quả `no_requirement_context`, 0 lời gọi LLM và `review_flag` giữ nguyên (OD-10). [nguồn: ra-soat §4.6 "so sánh case sinh ra với intent/requirement gốc (truy vấn FTS5 chunks)"]
- **AC-17 (Must):** Given evaluator bật và case có verdict thấp (không phải `aligned` với `confidence ≥ 0.7` — hằng số ngưỡng OD-8), when judge trả kết quả, then trong một transaction ghi duy nhất `test_cases.review_flag` và `payload_json.review_flag` được đặt `ASSUMPTION_NEEDS_REVIEW` (các field khác không đổi) và response kèm `regeneration_hint` không rỗng (đề xuất tái sinh với prompt rõ hơn, chỉ đề xuất — không tự sinh/ghi đè case); when verdict `aligned` và `confidence ≥ 0.7`, then `review_flag` không bị đổi và `regeneration_hint` rỗng; evaluator không bao giờ tự xóa `ASSUMPTION_NEEDS_REVIEW` đã có. [nguồn: ra-soat §4.6 "verdict thấp → tự gắn `review_flag = ASSUMPTION_NEEDS_REVIEW` + đề xuất tái sinh với prompt rõ ràng hơn"]
- **AC-18 (Must):** Given không có settings row `evaluation.cross_model.enabled` hoặc giá trị `false` (mặc định), when gọi entry point đánh giá, then trả kết quả typed `disabled`, 0 lời gọi LLM, 0 ghi `llm_usage`/`test_cases`/`app_settings`; và trong mọi cấu hình, harness eval offline hiện có (`run_eval`/`POST /eval/run`/CLI `eval run`, F-099) vẫn 0 lời gọi LLM/0 network và scorecard không đổi. [nguồn: phu-luc-P9 §5 "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9"; module ba/00-lean-spec.md BR-1]
- **AC-19 (Must):** Given lời gọi judge thất bại (provider lỗi, retry/budget của runtime cạn, output không parse/không khớp schema `verdict`/`confidence`/`reason`/`regeneration_hint`), when đánh giá case, then trả lỗi typed, `review_flag` của case không đổi (không ghi dở), không có verdict bịa; given `case_id` không tồn tại hoặc không thuộc `project_id`, then typed 404 `case_not_found`, 0 lời gọi LLM, 0 thay đổi DB. [derived: nguồn không nêu failure mode; theo quy ước typed-error/no-partial-write của M-030 BR-3/BR-5]
- **AC-20 (Must):** Given route mới sau token gate loopback và case/chunk chứa sentinel dạng secret (API key/JWT/password), when gọi `POST /eval/cross-model` không có/sai bearer, then 401 + `WWW-Authenticate: Bearer` trước mọi đọc DB/lời gọi LLM; when gọi hợp lệ, then `SecretMasker` chạy trước lời gọi judge (prompt gửi đi không chứa secret gốc), lời gọi được ghi 1 row `llm_usage` qua runtime ledger (role evaluator, provider, model, tokens), và không lưu prompt/response/nội dung verdict vào bảng nào; `evaluation.cross_model.enabled` là key bool non-secret theo ladder M-015 + audit. [nguồn: phu-luc-P9 §5 "SecretMasker trước mọi lời gọi LLM (router, evaluator cross-model…)"; module ba/00-lean-spec.md BR-2, NFR-1; SEC-M030-01/02]

## In Scope

- Evaluator cross-model trong `app/evaluation/` (`cross_model.py`): chọn evaluator role có model khác model sinh, dựng prompt judge, schema verdict, service `evaluate_cases`
- Truy vấn requirement chunks qua FTS5 `Repository.search_chunks(project_id, query)` (tái dùng, không đổi schema/index)
- Ghi `review_flag = ASSUMPTION_NEEDS_REVIEW` (cột `test_cases` + `payload_json`) khi verdict thấp + trả `regeneration_hint`; không tự xóa cờ
- Settings key `evaluation.cross_model.enabled` (bool, default `false`, opt-in, non-secret, ladder + audit) ở `app/settings/registry.py` / module settings + `SHIPPED_SETTING_KEYS` (`app/api/server.py`)
- Route `POST /eval/cross-model` sau token gate (`app/api/eval_router.py`) + seam Python cho F-115
- Tests `services/agent-orchestrator/tests/test/test_cross_model_evaluator.py`

## Out of Scope

- Không thêm bảng/cột/index/migration (`migrations.py` thuộc M-002/F-106); không sửa eval harness offline F-099 (`run_eval`/`/eval/run` vẫn 0 LLM/0 network), scorecard F-100, policy F-101
- Không thêm role mới vào catalog M-028 (`ROLES`/`models.bindings` 5 role giữ nguyên); không sửa `app/agents/*`, `app/llm/*`, `app/evidence/*`
- Không tự sinh/tái sinh hay ghi đè nội dung case (chỉ đề xuất `regeneration_hint`); không auto-clear `ASSUMPTION_NEEDS_REVIEW`; không tích hợp trigger/ghi learning store (M-035/F-115), không router/provider (M-034)
- Không UI mới; không lưu prompt/response/verdict text vào DB/API/log; không sửa `docs/intel/**`, `_state.md`, `docs/JOURNAL.md`; không copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Bearer TM-1) | trigger/read | Gọi `POST /eval/cross-model` sau token gate loopback; không phân quyền theo project (Q-04); 401 khi thiếu/sai token |
| evaluator service (`app/evaluation/cross_model.py`) | judge/report | Chọn model khác model sinh, gọi judge qua runtime, trả verdict + đề xuất; ghi `review_flag` khi verdict thấp |
| role catalog (F-094/F-125) | role source | Nguồn role LLM hiện có (`test_architect`, `optimizer`) để chọn model khác; không thêm role |
| `Repository` (M-002/F-007) | data access | `search_chunks` (FTS5 project-scoped), đọc `test_cases`, ghi `review_flag` qua single-writer queue |
| `LLMFactory` + `AgentRuntime` (M-016/M-029) | call guard | Resolve binding, SecretMasker trước lời gọi, budget/retry, ghi `llm_usage` |
| Settings registry M-015 | validate/audit | `evaluation.cross_model.enabled` bool non-secret default `false`; ladder + audit |
| Người duyệt case (human reviewer) | review | Thấy cờ `ASSUMPTION_NEEDS_REVIEW` + đề xuất tái sinh ở flow duyệt hiện có (không UI mới) |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `CaseVerdict` / `CrossModelEvaluation` (kết quả trả về) | `case_id`, `verdict` (`aligned`/`misunderstood`/`uncertain`), `confidence` [0,1], `reason`, `requirement_chunk_ids`, `regeneration_hint`, `generator_model`, `evaluator_model`, `status` (`ok`/`flagged`/`no_requirement_context`/`disabled`); shape chi tiết — OD-8 |
| `review_flag` trên `TestCase` | `VERIFIED` \| `ASSUMPTION_NEEDS_REVIEW` (schema F-007); evaluator chỉ set `ASSUMPTION_NEEDS_REVIEW`, không xóa |
| Requirement chunks (FTS5) | Chunk `document_chunks_fts` của cùng `project_id` (content, section_path, rank), top-K mặc định 5 — OD-7 |
| `evaluation.cross_model.enabled` (settings) | bool default `false`, opt-in, non-secret; tắt/thiếu ⇒ evaluator không chạy LLM |
| `llm_usage` (M-029) | Ledger 1 row/lời gọi judge (role, provider, model, tokens, status) qua runtime; không lưu prompt/response |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-11 | Cross-model invariant: model judge luôn ≠ model sinh; không fallback tự chấm cùng model; thiếu model khác ⇒ typed `cross_model_unavailable`/`same_model`, 0 LLM call | evaluator/judge | ra-soat §4.6 "model đánh giá khác model sinh", §5 "Model **khác** model sinh" |
| BR-12 | Grounding: context judge = case đã mask (title/objective/steps) + top-K chunk từ `Repository.search_chunks(project_id, query)` (query dựng tất định, `top_k` mặc định 5, chỉ cùng `project_id`); 0 chunk khớp ⇒ `no_requirement_context`, 0 LLM, 0 ghi | evaluator/FTS5 | ra-soat §4.6 "truy vấn FTS5 chunks"; repository.py:317-335 |
| BR-13 | Verdict rule: judge trả `{verdict, confidence, reason, regeneration_hint}`; verdict thấp = không (`aligned` và `confidence ≥ 0.7` — OD-8); thấp ⇒ `test_cases.review_flag` = `payload_json.review_flag` = `ASSUMPTION_NEEDS_REVIEW` (1 transaction) + `regeneration_hint` không rỗng; cao ⇒ không đổi; không bao giờ xóa cờ; đề xuất chỉ tham khảo, không tự sinh case | evaluator/test_cases | ra-soat §4.6 "verdict thấp → tự gắn `review_flag = ASSUMPTION_NEEDS_REVIEW` + đề xuất tái sinh" |
| BR-14 | Opt-in & isolation: `evaluation.cross_model.enabled` bool default `false` (M-015 ladder + audit, non-secret); tắt/thiếu ⇒ `disabled`, 0 LLM, 0 ghi; harness offline F-099 giữ 0 LLM/0 network, scorecard không đổi; không DDL/bảng mới | settings/eval | phu-luc-P9 §5 "opt-in tắt cho mọi cờ mới; tương thích ngược"; module lean BR-1, BR-2 |
| BR-15 | Model resolution: `generator_model` tường minh > binding của `generator_role` (mặc định `test_architect`); evaluator role: `evaluator_role` tường minh (role LLM catalog qua `normalize_role`, model ≠ model sinh) > role LLM đầu tiên theo thứ tự catalog (`test_architect`, `optimizer`) có model ≠ model sinh; không sửa catalog/`models.bindings` | evaluator/catalog | ra-soat §5; P9 §1 F-127; catalog.py, binding_resolver.py |
| BR-16 | Security/audit: route sau `_require_settings_token` (401 trước đọc/LLM); SecretMasker trước mọi lời gọi judge; lời gọi ghi 1 row `llm_usage` qua runtime ledger; 0 prompt/response/verdict text lưu DB/API/log | route/runtime/log | P9 §5 "SecretMasker trước mọi lời gọi LLM (… evaluator cross-model)"; module lean BR-2, NFR-1; SEC-M030-01/02 |

## Testing Strategy

(populated by qa stage)
