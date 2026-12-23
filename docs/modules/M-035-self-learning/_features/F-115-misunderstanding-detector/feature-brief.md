---
id: F-115
name: "Misunderstanding Detection Evaluator"
slug: misunderstanding-detector
module-id: M-035
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:01:53Z"
last-updated: "2026-12-23T02:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/learning/
  - services/agent-orchestrator/app/api/learning_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/tests/test/test_f115_misunderstanding_detector.py
---

# Feature: Misunderstanding Detection Evaluator

## Description

F-115 là vòng tự học quanh evaluator cross-model đã có của M-030/F-127: khi được yêu cầu (hoặc
sau đợt sinh test khi bật cờ), F-115 quét các test case đã sinh của project bằng cách gọi seam
`app.evaluation.cross_model.evaluate_cases` (F-127 tự đảm bảo model đánh giá luôn khác model sinh
và tự gắn `review_flag = ASSUMPTION_NEEDS_REVIEW` cho verdict thấp), rồi với mỗi verdict thấp ghi
một learning entry vào learning store tái dùng `project_memories` (M-023/F-081, `MemoryStore` — 0
bảng/cột/migration mới) kèm provenance (`case_id`, `requirement_chunk_ids`, verdict, confidence,
model sinh/đánh giá) và `regeneration_hint` đã mask; đồng thời trả về đề xuất tái sinh cho người
duyệt (chỉ đề xuất, không tự sinh/ghi đè nội dung case, không tự xoá cờ). Mọi thứ nằm trong
`app/learning/`, opt-in hai lớp (`learning.enabled` và `evaluation.cross_model.enabled`, mặc định
tắt).

## Business Intent

Case sinh từ yêu cầu mơ hồ dễ "hiểu sai vấn đề"; F-127 đã phát hiện và trả `regeneration_hint`
nhưng chưa tích hợp trigger hay ghi learning store, nên cùng kiểu hiểu sai sẽ lặp lại ở các đợt
sinh sau. F-115 đóng vòng học đó: biến phát hiện hiểu sai thành tri thức dự án bền (đã mask, có
provenance, chống trùng) và đề xuất tái sinh rõ ràng hơn cho người duyệt — hoàn tất phần "nhận
diện hiểu sai" của mục tiêu harness tự học/tự tối ưu (mục tiêu 6).

## Flow Summary

**Main:** người vận hành gọi quét hiểu sai (seam `app/learning/` hoặc route sau token gate) với
`learning.enabled=true` → chọn `case_ids` (vắng ⇒ toàn bộ test case của project — OD-5) → gọi
seam F-127 `evaluate_cases(project_id, case_ids, settings, repository, ...)` → F-127 chọn model
khác model sinh, ground chunk requirement FTS5, gọi judge, gắn `review_flag` khi verdict thấp và
trả verdict/confidence/`requirement_chunk_ids`/`regeneration_hint` → F-115 với mỗi verdict thấp
ghi đúng 1 learning entry active vào `project_memories` qua `MemoryStore` (masked, dedupe theo
khóa OD-6) + gom đề xuất tái sinh (`case_id`, `requirement_chunk_ids`, hint, evaluator_model)
trong summary. **Alternate:** verdict `aligned` hoặc `no_requirement_context` ⇒ không ghi entry
cho case đó nhưng vẫn đếm trong summary; quét lại cùng cảnh ⇒ entry cũ, `created=false`, 0 dòng
trùng (idempotent); không có case/chunk ⇒ 0 entry, 0 LLM. **Error:** `learning.enabled` thiếu/false
⇒ typed `disabled`, 0 LLM/0 ghi; F-127 trả `disabled`/`cross_model_unavailable`/`same_model` ⇒
typed như F-127, 0 entry, 0 đổi `review_flag`; judge/runtime lỗi hoặc `case_id` lạ (404) ⇒ lỗi
typed, không ghi dở; sai bearer ⇒ 401 trước đọc DB/LLM.

## Acceptance Criteria

- **AC-8 (Must):** Given `learning.enabled=true` và project có test case đã sinh, when chạy quét hiểu sai (seam `app/learning/` hoặc route sau token gate) với danh sách `case_ids` (vắng ⇒ toàn bộ case của project — OD-5), then F-115 gọi seam M-030/F-127 `app.evaluation.cross_model.evaluate_cases` cho đúng các case đó và với mỗi verdict thấp theo luật F-127 (không phải `aligned` với confidence ≥ 0.7) ghi đúng 1 learning entry active vào bảng hiện có `project_memories` (0 bảng/cột mới) kèm provenance (`case_id`, `requirement_chunk_ids`, verdict, confidence, generator_model, evaluator_model) và `regeneration_hint` đã mask; `review_flag` chỉ do F-127 ghi, F-115 không ghi lại; summary đếm kết quả theo verdict/status. [nguồn: ra-soat-kien-truc §4.6 "Evaluator (M-030) so sánh case sinh ra với intent/requirement gốc (truy vấn FTS5 chunks); verdict thấp → tự gắn `review_flag = ASSUMPTION_NEEDS_REVIEW` + đề xuất tái sinh với prompt rõ ràng hơn; dùng model đánh giá khác model sinh"; phu-luc-P9 dòng M-035 "package mới `app/learning/`"; F-127 out-of-scope "không tích hợp trigger/ghi learning store (M-035/F-115)"]
- **AC-9 (Must):** Given đã có learning entry active cho cùng (project, `case_id`, tập `requirement_chunk_ids` đã sort, verdict), when quét lại cùng cảnh, then không tạo thêm dòng active trùng (`created=false`, trả entry cũ), 0 dòng trùng trong `project_memories`; verdict/khóa khác tạo entry mới theo luật fingerprint/supersede hiện có của `MemoryStore`. [derived: nguồn nói "ghi pattern vào learning store" nhưng không nêu chống trùng khi quét lặp; theo BR-5 module và dedupe sẵn có của F-081]
- **AC-10 (Must):** Given `learning.enabled` thiếu/false, hoặc F-127 trả `disabled` (thiếu `evaluation.cross_model.enabled`), `cross_model_unavailable` hay `same_model`, when chạy quét, then trả trạng thái typed tương ứng (`disabled` / lỗi typed của F-127), 0 entry learning được ghi, 0 thay đổi `review_flag`, và F-115 không tự gọi LLM hay tự chọn model trước F-127. [nguồn: phu-luc-P9 §5 "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9"; F-127 AC-15/AC-18]
- **AC-11 (Must):** Given một case có kết quả `no_requirement_context` hoặc `aligned`, hoặc judge/runtime lỗi, hoặc `case_id` không thuộc project, when chạy quét, then case `aligned`/`no_requirement_context`/lỗi không ghi learning entry (vẫn đếm trong summary), lỗi judge/runtime hoặc 404 trả lỗi typed của F-127 và không để dòng dở, các case hợp lệ khác không bị ảnh hưởng méo dữ liệu. [derived: F-127 AC-16/AC-19 + biên "chỉ verdict thấp mới là hiểu sai"]
- **AC-12 (Must):** Given một case bị verdict thấp có `regeneration_hint`, when quét hoàn tất, then kết quả trả kèm đề xuất tái sinh per case (`case_id`, `requirement_chunk_ids`, hint đã mask, `evaluator_model`) lấy từ response của F-127; F-115 không tự sinh/tái sinh/ghi đè nội dung case, không tự xoá hay tự đặt `review_flag`, không tự áp dụng hint. [nguồn: ra-soat §4.6 "đề xuất tái sinh với prompt rõ ràng hơn"; F-127 out-of-scope "Không tự sinh/tái sinh hay ghi đè nội dung case (chỉ đề xuất `regeneration_hint`); không auto-clear `ASSUMPTION_NEEDS_REVIEW`"]
- **AC-13 (Must):** Given entry/proposal được expose qua route sau token gate loopback, when gọi thiếu/sai bearer thì 401 + `WWW-Authenticate` trước mọi đọc DB/LLM; khi gọi hợp lệ, then mọi truy vấn lọc `project_id` của project đang xử lý, nội dung lưu/trả đã qua `SecretMasker` (không lộ secret), mỗi lời gọi judge ghi 1 row `llm_usage` qua F-127/runtime, `learning.enabled` là key bool non-secret theo ladder M-015 + audit, và không lưu prompt/response thô vào DB/API/log. [nguồn: phu-luc-P9 §5 "SecretMasker trước mọi lời gọi LLM (router, evaluator cross-model, sinh case bù)"; module NFR-1]

## In Scope

- Trigger quét hiểu sai trong `app/learning/` (misunderstanding) gọi seam M-030/F-127 `evaluate_cases` (chỉ đọc seam, không sửa `app/evaluation/*`)
- Ghi learning entry cho verdict thấp vào `project_memories` qua `MemoryStore` (reuse `memory/`, masked, provenance, dedupe idempotent — khóa OD-6)
- Trả đề xuất tái sinh per case (từ `regeneration_hint` của F-127) cho người duyệt; không ghi đè case/cờ
- Entry point theo yêu cầu (seam + route sau token gate) + trigger opt-in sau đợt sinh test khi `learning.enabled=true`; settings `learning.enabled` (default `false`, non-secret, M-015)
- Test Python tại `services/agent-orchestrator/tests/test/`

## Out of Scope

- Sửa `app/evaluation/*`, `evaluate_cases`, luật verdict/flag/hint, chọn model hoặc `evaluation.cross_model.enabled` — thuộc M-030/F-127; chọn router/tier model — thuộc M-034
- Tự sinh/tái sinh/ghi đè nội dung case, tự xoá/đặt `review_flag`, tự app `regeneration_hint`, tự duyệt
- Thêm bảng/cột/index/migration; sửa `MemoryStore`/`recall`/API memory hoặc gating `memory.enabled` (M-023); ghi learning entry lỗi lặp (F-116 sở hữu)
- UI mới, Rust, đổi route/settings hiện có; copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Q-04, Bearer TM-1) | trigger/read | Gọi quét theo yêu cầu sau token gate; đọc summary + đề xuất tái sinh; 401 khi thiếu/sai token |
| `app/learning` misunderstanding service | orchestrate/write | Gọi F-127 seam, ghi learning entry (`project_memories`) đã mask; không sửa case/`review_flag` |
| F-127 `evaluate_cases` (M-030) | judge (read-only seam) | Chọn model khác model sinh, gọi judge qua runtime, set `review_flag` khi verdict thấp, trả hint |
| `MemoryStore` / `project_memories` (M-023) | learning store | Lưu entry đã mask + fingerprint dedupe; không thêm schema |
| `Repository` (M-002) | data access | Đọc `test_cases` project-scoped để chọn case; single-writer |
| Settings registry M-015 | validate/audit | `learning.enabled` (+ dùng `evaluation.cross_model.enabled` của F-127); ladder + audit |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| Misunderstanding learning entry (`project_memories`) | `id`/`fingerprint`, `project_id`, `kind` ∈ KINDS (OD-6), `source_kind="misunderstanding"`, content masked (verdict/confidence + hint/reason rút gọn), `provenance_json` {case_id, requirement_chunk_ids, verdict, confidence, generator_model, evaluator_model} |
| Scan result | `status`, `case_ids[]`, counts theo verdict/status của F-127 (`aligned`/`misunderstood`/`uncertain`/`no_requirement_context`/`disabled`), `recorded[]`, `proposals[]` |
| Regeneration proposal | `case_id`, `requirement_chunk_ids`, `hint` (masked, từ `regeneration_hint`), `evaluator_model`; chỉ trả về, không ghi đè case |
| F-127 response (`evaluate_cases`) | `status`, `generator_model`, `evaluator_model`, `results[]` {case_id, status, verdict, confidence, reason, requirement_chunk_ids, regeneration_hint, review_flag} (đọc read-only) |
| `learning.enabled` + `evaluation.cross_model.enabled` (settings) | bool default `false`, non-secret, opt-in cả 2 lớp; thiếu lớp nào cũng fail-closed |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-13 | Trigger quét hiểu sai chỉ qua seam F-127 `app.evaluation.cross_model.evaluate_cases` (không tự gọi LLM/chọn model); model evaluator ≠ model sinh do F-127 đảm bảo; F-115 không sửa `app/evaluation/*` | AC-8, AC-10 | ra-soat §4.6 "dùng model đánh giá khác model sinh"; F-127 non-goal |
| BR-14 | Chỉ verdict thấp theo luật F-127 (không phải `aligned` với confidence ≥ 0.7 — OD-6) mới ghi learning entry vào `project_memories` (reuse `memory/`, 0 DDL); `aligned`/`no_requirement_context`/lỗi ⇒ 0 entry; dedupe (project, case_id, chunk ids, verdict) idempotent | AC-8, AC-9, AC-11 | ra-soat §4.6; F-127 BR-13 |
| BR-15 | Đề xuất tái sinh chỉ là dữ liệu trả về từ hint của F-127: không tự sinh/ghi đè nội dung case, không auto-clear/auto-set `review_flag` ngoài F-127, không tự áp dụng hint | AC-12 | ra-soat §4.6 "đề xuất tái sinh với prompt rõ ràng hơn"; F-127 non-goal |
| BR-16 | Opt-in 2 lớp (`learning.enabled` + `evaluation.cross_model.enabled`, default `false`): thiếu/tắt ⇒ disabled/0 ghi; route sau loopback token gate (401 trước DB/LLM); SecretMasker trước store + lời gọi LLM (qua F-127/runtime); 1 row `llm_usage`/judge call; project-scoped; không lưu prompt/response thô | AC-10, AC-13 | phu-luc-P9 §5; module NFR-1 |

## Testing Strategy

(populated by qa stage)
