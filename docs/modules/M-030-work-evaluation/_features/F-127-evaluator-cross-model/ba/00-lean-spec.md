---
module-id: M-030
feature-id: F-127
feature-name: "Cross-Model Evaluator for Misunderstanding Detection"
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-22T10:00:00Z
depends-on: []
features: [F-127]
sources: [feature-brief.md, docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md §1/§3/§4/§5, reports/AI-QA-Test-Studio-6748236e4895/ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.6/§5, docs/modules/M-030-work-evaluation/ba/00-lean-spec.md, services/agent-orchestrator/app/evaluation/, app/repository/repository.py:317-335, app/llm/factory.py:318-460, app/agents/runtime.py:942-1060, app/agents/catalog.py, app/api/eval_router.py, app/api/server.py:125-135, app/settings/registry.py]
---
## Phạm vi & Non-goals
- **F-127 Cross-Model Evaluator for Misunderstanding Detection (medium):** evaluator LLM-as-judge trong `app/evaluation/*` đối chiếu test case đã sinh (`test_cases` payload: title/objective/steps) với requirement gốc của project qua FTS5 (`Repository.search_chunks` trên `document_chunks_fts`); judge dùng model **khác** model sinh; verdict thấp ⇒ set `review_flag = ASSUMPTION_NEEDS_REVIEW` + trả `regeneration_hint`; cờ opt-in `evaluation.cross_model.enabled` mặc định `false`.
- **Non-goals:** không thêm bảng/cột/index/migration (`migrations.py` thuộc M-002/F-106); không sửa harness offline F-099 (`run_eval`/`POST /eval/run` vẫn 0 LLM/0 network), scorecard F-100, policy F-101; không thêm role vào catalog M-028 (`ROLES`/`models.bindings` 5 role giữ nguyên); không tự sinh/tái sinh hay ghi đè nội dung case (chỉ đề xuất); không tự xóa cờ `ASSUMPTION_NEEDS_REVIEW`; không router/provider (M-034), không trigger/ghi learning store (M-035/F-115), không UI mới; không lưu prompt/response/verdict text; không sửa `docs/intel/**`, `_state.md`, `docs/JOURNAL.md`; không copy mã `knowledges/` (D-10).

## Actors & Flows
- **Actors:** operator cục bộ (Bearer) và self-learning loop M-035/F-115 gọi seam; evaluator service (`app/evaluation/cross_model.py`); `LLMFactory`/`AgentRuntime` (mask, budget, ledger `llm_usage`); `Repository` (FTS5 + ghi flag); role catalog (nguồn role LLM hiện có `test_architect`, `optimizer`); settings registry M-015; người duyệt case (thấy cờ + đề xuất).
- **Main:** cờ bật → xác định model sinh (`generator_model` tham số, nếu không lấy binding `generator_role`, mặc định `test_architect`) → chọn evaluator role có model ≠ model sinh → đọc case thuộc `project_id` → `search_chunks(project_id, query)` lấy chunk requirement → runtime gọi judge (prompt đã mask, schema verdict) → verdict thấp ⇒ ghi `review_flag=ASSUMPTION_NEEDS_REVIEW` + trả `regeneration_hint`; `aligned` + confidence ≥ 0.7 ⇒ không đổi flag.
- **Alternate:** không chunk nào khớp ⇒ `no_requirement_context`, 0 LLM, 0 ghi; cờ tắt/không có settings row ⇒ `disabled`, 0 LLM, 0 ghi; case đã `ASSUMPTION_NEEDS_REVIEW` + verdict `aligned` ⇒ giữ nguyên flag (không auto-clear).
- **Error:** mọi binding role LLM trùng model sinh/không cấu hình ⇒ typed `cross_model_unavailable` (chỉ định `evaluator_role` trùng ⇒ `same_model`), 0 LLM, 0 ghi; LLM lỗi/budget/retry cạn/schema sai ⇒ typed error, không đổi flag; `case_id` lạ hoặc khác project ⇒ 404 typed; body sai ⇒ 422 typed; thiếu/sai bearer ⇒ 401 trước đọc DB/LLM.

## Acceptance Index
| Feature | Priority | AC-ids (taxonomy edge của unhappy-path) |
|---|---|---|
| F-127 | medium | AC-14, AC-15, AC-16, AC-17, AC-18, AC-19, AC-20 (Must) — không có model khác (AC-15), không có requirement context (AC-16), opt-in tắt + bất biến offline F-099 (AC-18), LLM/schema failure + case lạ (AC-19), 401 + secret sentinel + không lưu prompt (AC-20) |

## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-11 | Cross-model invariant: model judge luôn ≠ model sinh; không fallback tự chấm cùng model; thiếu model khác ⇒ typed `cross_model_unavailable`/`same_model`, 0 LLM call | 0 lời gọi khi bị từ chối; `evaluator_model != generator_model` | ra-soat §4.6 "model đánh giá khác model sinh", §5 "Model **khác** model sinh" |
| BR-12 | Grounding: context judge = case đã mask (title/objective/steps) + top-K chunk từ `Repository.search_chunks(project_id, query)` (query dựng tất định, `top_k` mặc định 5, chỉ cùng `project_id`); 0 chunk khớp ⇒ `no_requirement_context`, 0 LLM, 0 ghi (OD-10) | chunk ids trả về thuộc cùng project; 0 chunk ⇒ 0 call | ra-soat §4.6 "truy vấn FTS5 chunks"; repository.py:317-335 |
| BR-13 | Decision rule: judge trả `{verdict ∈ aligned\|misunderstood\|uncertain, confidence 0..1, reason, regeneration_hint}`; verdict thấp = không (`aligned` và `confidence ≥ 0.7` — hằng số OD-8); thấp ⇒ `test_cases.review_flag` = `payload_json.review_flag` = `ASSUMPTION_NEEDS_REVIEW` (1 transaction) + `regeneration_hint` không rỗng; cao ⇒ không đổi; không bao giờ xóa cờ; đề xuất chỉ để tham khảo, không tự sinh case | flag + hint đúng bảng chân lý; 1 transaction | ra-soat §4.6 "verdict thấp → tự gắn `review_flag = ASSUMPTION_NEEDS_REVIEW` + đề xuất tái sinh" |
| BR-14 | Opt-in & isolation: `evaluation.cross_model.enabled` bool default `false` (M-015 ladder + audit, non-secret); tắt/thiếu ⇒ `disabled`, 0 LLM, 0 ghi; harness offline F-099 (`run_eval`/`/eval/run`/CLI) giữ 0 LLM/0 network, scorecard không đổi; không DDL/bảng mới | default false; 0 call/0 row khi tắt; F-099 suite giữ xanh | phu-luc-P9 §5 "opt-in tắt cho mọi cờ mới; tương thích ngược"; module lean BR-1, BR-2 |
| BR-15 | Model resolution: `generator_model` tường minh > binding của `generator_role` (mặc định `test_architect`); evaluator role: `evaluator_role` tường minh (phải là role LLM catalog qua `normalize_role`, model ≠ model sinh) > role LLM đầu tiên theo thứ tự catalog (`test_architect`, `optimizer`) có model ≠ model sinh; không sửa catalog/`models.bindings` | chọn tất định với 2 binding cố định; 0 role mới | ra-soat §5; P9 §1 F-127; catalog.py, binding_resolver.py |
| BR-16 | Security/audit: route sau `_require_settings_token` (401 trước đọc/LLM); SecretMasker chạy trước mọi lời gọi judge; lời gọi ghi 1 row `llm_usage` qua runtime ledger (role, provider, model, tokens, status); 0 prompt/response/verdict text lưu DB/API/log | 401 + 0 statement; sentinel scan prompt = 0; 0 text lưu | P9 §5 "SecretMasker trước mọi lời gọi LLM (… evaluator cross-model)"; module lean BR-2, NFR-1; SEC-M030-01/02 |
| NFR-3 | Bảo mật: không rò secret từ case/chunk ra prompt/response/log; cờ settings non-secret; không lưu nội dung prompt/verdict | sentinel (API key/JWT/password) 0 hit trên wire/DB/response; 401 trước đọc | module lean NFR-1; P9 §5 |
| NFR-4 | Tin cậy & tất định: quyết định chọn model/chấm verdict/ghi flag tất định với stub LLM + chunk cố định; lỗi giữa chừng không để lại ghi dở; gọi lại cùng verdict thấp giữ nguyên 1 cờ (idempotent); lời gọi bị chặn bởi retry/budget runtime | ScriptedLLM cho output tất định; 0 write khi lỗi; gọi lại không đổi kết quả | module lean NFR-2; runtime.py; Q-03 |

## Ràng buộc & Ranh giới dữ liệu/Quyền
- **Seam dự kiến:** `app/evaluation/cross_model.py` (mới: chọn model + prompt judge + schema + service `evaluate_cases`), `app/evaluation/settings.py` (key `evaluation.cross_model.enabled`) + `app/api/server.py` (`SHIPPED_SETTING_KEYS`; `DEFAULT_SETTING_KEYS` vẫn `()`), `app/api/eval_router.py` (`POST /eval/cross-model`, sau token gate), `app/repository/repository.py` (tái dùng `search_chunks`/`list_project_test_cases`; thêm 1 method ghi `review_flag` qua single-writer queue — khối tách biệt với thay đổi F-106 cùng đợt 0), test `services/agent-orchestrator/tests/test/test_cross_model_evaluator.py`.
- **Đọc-only (seam có sẵn):** `document_chunks_fts`/`Repository.search_chunks`, `test_cases`, `llm_usage` (M-029), `LLMFactory.resolve_binding`/`client_for`, `AgentRuntime` + SecretMasker, catalog `ROLES`/`LLM_ROLES`, settings registry M-015.
- **Không chạm & sở hữu:** `migrations.py` (M-002/F-106 — không DDL), `app/agents/*` (F-125/F-117/F-119), `app/llm/*` (F-126/M-034/F-120), `app/evidence/*` (F-118), `app/schemas/test_artifact.py` (M-032), `_state.md` (orchestrator), `docs/intel/**`, `docs/JOURNAL.md`; không mã nguồn/test ở stage BA; không copy mã `knowledges/` (D-10).
- **Ranh giới dữ liệu/quyền:** một bearer token operator cục bộ cho mọi route loopback (không phân quyền theo project — Q-04 residual như F-099); `project_id` là ranh giới dữ liệu (case + chunk chỉ của project đó); không lưu prompt/response/verdict text; setting non-secret.
- **Triage:** `TRI-1797929801218-4563` (route direct); P9 đợt 0 độc lập, chặn M-035/F-115.

## Open Decisions
- **OD-7** — Entry point & request shape (F-127): mặc định seam Python `app.evaluation.cross_model.evaluate_cases(...)` (F-115 gọi) + route `POST /eval/cross-model` (API/CLI-only, không UI) body `{project_id, case_ids (bắt buộc, không rỗng), generator_role?, generator_model?, evaluator_role?, top_k?}` (top_k mặc định 5, biên 1..20), trả list kết quả theo case. Owner: solution designer.
- **OD-8** — Judge schema & ngưỡng (F-127): mặc định `{verdict: aligned|misunderstood|uncertain, confidence: float 0..1, reason: str, regeneration_hint: str}`, hằng số ngưỡng `confidence ≥ 0.7` cho `aligned`; prompt judge riêng (không dùng prompt template của role `test_architect`/`optimizer`); parse/schema lỗi ⇒ typed error. Owner: solution designer.
- **OD-9** — Định nghĩa "model khác model sinh" & nguồn chọn (F-127): mặc định so chuỗi `model` của binding resolve được; nguồn model sinh = tham số > binding `generator_role` (`test_architect`); M-034/F-112 router sau này có thể cấp selection, seam F-127 phải tương thích. Owner: solution designer + product owner.
- **OD-10** — Chính sách khi không có requirement context (F-127): mặc định `no_requirement_context`, không đổi `review_flag`, 0 LLM (không gắn cờ hàng loạt project chat-only). Owner: product owner.
- **OD-11** — Lưu kết quả đánh giá (F-127): mặc định không bảng mới, chỉ ghi `review_flag` + trả verdict/reason/hint trong response; F-115 tiêu thụ response; không lưu prompt/response. Owner: product owner + solution designer.
