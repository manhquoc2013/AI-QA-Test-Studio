---
id: F-114
name: "Coverage-Gap Case Synthesis"
slug: coverage-gap-synthesis
module-id: M-035
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:01:52Z"
last-updated: "2026-12-23T02:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/learning/
  - services/agent-orchestrator/app/api/learning_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/tests/test/test_f114_coverage_gap_synthesis.py
---

# Feature: Coverage-Gap Case Synthesis

## Description

F-114 đóng vòng coverage `MISSING`: sau mỗi đợt sinh test (hoặc khi người vận hành yêu cầu),
chạy lại `build_coverage_matrix` trên SiteModel + scenario/test case hiện có (M-011/F-036), lấy
các dòng `MISSING` và sinh test case bù cho từng target còn trống (flow/field rule/API op) qua
đường sinh case hiện có (TestArchitect/AgentRuntime), ưu tiên theo tác động: `flow_rule` trước,
rồi `field_rule`, rồi `api_op`. Mỗi case bù mang `requirement_ref` đúng `item_id` của dòng
`MISSING` và có ít nhất một assertion, được lưu qua repository single-writer thành case UNBOUND
của đúng project; sau đó ma trận được dựng lại để xác nhận target không còn `MISSING`. Toàn bộ
nằm trong package mới `app/learning/`, opt-in tắt mặc định (`learning.enabled=false`), gọi LLM
qua `LLMFactory`/`AgentRuntime` (SecretMasker + `llm_usage`) và không thêm bảng/cột/migration.

## Business Intent

Ma trận coverage hiện chỉ báo `MISSING`; người dùng vẫn phải tự đọc báo cáo rồi tự viết bổ sung
từng case thiếu, nên khoảng trống requirement/flow/API có xu hướng tồn tại mãi qua các đợt sinh
test. Tự động chuyển `MISSING` thành case bù có truy vết `requirement_ref` (và dựng lại ma trận
để chứng minh đã đóng) biến coverage từ báo cáo bị động thành vòng lặp khép kín — phần
"bù case thiếu" của mục tiêu harness tự học/tự tối ưu (mục tiêu 6).

## Flow Summary

**Main:** người vận hành gọi sinh bù (seam `app/learning/` hoặc entry point theo yêu cầu có
token gate), hoặc đợt sinh test kết thúc khi `learning.enabled=true` → đọc SiteModel + scenario
+ case của project → `build_coverage_matrix(...).missing()` → sắp thứ tự tất định theo ưu tiên
`flow_rule` > `field_rule` > `api_op` (kind còn lại theo OD-2) → với từng target (trong trần
target/round OD-1) gọi đường sinh case hiện có, buộc case mang `requirement_ref=item_id` + ≥1
assertion → lưu case UNBOUND qua repository single-writer → dựng lại ma trận → trả summary
`synthesized`/`still_missing`/counts theo kind; target có case + assertion thành `COVERED`,
`coverage_pct` tăng. **Alternate:** không còn `MISSING` ⇒ trả `no_gaps`, 0 LLM, 0 ghi; không có
SiteModel/target ⇒ `no_site_model`/`no_targets`, 0 LLM, 0 ghi; gọi lại ngay sau khi đã đóng hết
⇒ 0 case mới, 0 LLM (idempotent). **Error:** cờ `learning.enabled` thiếu/false ⇒ typed
`disabled`, 0 LLM/0 ghi, hành vi cũ không đổi; một target sinh lỗi/trả case thiếu
`requirement_ref`/assertion hoặc ma trận không đổi ⇒ target đó giữ `MISSING` + lỗi typed, target
khác tiếp tục, không lưu case không hợp lệ, vòng lặp bị chặn trần; LLM lỗi ⇒ lỗi typed, không
ghi dở; sai bearer ⇒ 401 trước đọc DB/LLM.

## Acceptance Criteria

- **AC-1 (Must):** Given một project có SiteModel + scenario/case hiện có mà `build_coverage_matrix` (`app/generator/coverage.py`) trả ≥1 dòng `MISSING`, when chạy sinh case bù (seam `app/learning/` hoặc entry point có token gate) với `learning.enabled=true`, then chỉ các dòng `MISSING` được xử lý theo thứ tự tất định `flow_rule` trước `field_rule` rồi `api_op` (kind `edge` theo OD-2), và với mỗi target được xử lý sinh ≥1 test case mới mang `requirement_ref` đúng `item_id` của dòng đó + ≥1 assertion, lưu qua đường repository single-writer đúng `project_id`. [nguồn: ra-soat-kien-truc §4.6 "sau mỗi đợt sinh test (hoặc theo yêu cầu), chạy `build_coverage_matrix` → lấy `MISSING` → sinh test case bù cho từng requirement/flow còn trống, ưu tiên theo tác động (flow chính trước, rồi field rule, API op)"]
- **AC-2 (Must):** Given sinh case bù đã lưu case cho các target `MISSING`, when dựng lại `build_coverage_matrix` trên cùng SiteModel/scenario/case, then mọi target đã sinh case có assertion không còn `MISSING` (là `COVERED`), `coverage_pct` không giảm và tăng chặt khi có ≥1 target chuyển sang `COVERED`; summary trả `synthesized`, `still_missing` kèm số theo kind; target không cứu được giữ nguyên `MISSING` + `reason` cũ. [derived: nguồn nói "đóng vòng coverage MISSING" nhưng không nêu cách xác nhận vòng kín hay hình dạng summary]
- **AC-3 (Must):** Given ma trận coverage không có dòng `MISSING` nào (hoặc project chưa có SiteModel/không có target addressable), when chạy sinh bù, then trả typed `no_gaps` (hoặc `no_site_model`/`no_targets`) với 0 lời gọi LLM, 0 case mới, 0 ghi DB. [derived: biên rỗng của vòng lặp "lấy `MISSING` → sinh case bù"]
- **AC-4 (Must):** Given settings không có row `learning.enabled` hoặc giá trị `false` (mặc định), when gọi bất kỳ entry point sinh bù nào hoặc đợt sinh test kết thúc, then trả typed `disabled`, 0 lời gọi LLM, 0 ghi case/memory/settings, và luồng sinh test + coverage hiện có giữ nguyên hành vi (back-compat). [nguồn: phu-luc-P9 §5 "mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9"]
- **AC-5 (Must):** Given một target `MISSING` sinh lỗi (LLM/provider lỗi, output thiếu `requirement_ref` hoặc thiếu assertion, hoặc ma trận sau khi lưu vẫn `MISSING`), when vòng sinh bù chạy, then target đó giữ `MISSING` với trạng thái lỗi typed trong summary, các target khác vẫn được xử lý, không lưu case không hợp lệ, không ghi dở, vòng lặp dừng ở trần target/round (OD-1) và không lặp vô hạn. [derived: nguồn không nêu failure mode; theo quy ước typed-error/no-partial-write và trần sinh case hiện có]
- **AC-6 (Must):** Given SiteModel/chunk requirement chứa sentinel dạng secret (API key/JWT/password), when gọi sinh bù hợp lệ qua bất kỳ entry point nào (route sau token gate loopback), then `SecretMasker` chạy trước mọi lời gọi LLM (prompt gửi đi không chứa secret gốc), mỗi lời gọi ghi 1 row `llm_usage` qua runtime ledger, thiếu/sai bearer ⇒ 401 trước đọc DB/LLM, `learning.enabled` là key bool non-secret theo ladder M-015 + audit, và không lưu prompt/response vào DB/API/log. [nguồn: phu-luc-P9 §5 "SecretMasker trước mọi lời gọi LLM (router, evaluator cross-model, sinh case bù)"; module lean NFR-1]
- **AC-7 (Must):** Given `learning.enabled=true` và một đợt sinh test của project vừa kết thúc, when hook sau sinh chạy sinh bù cho đúng project đó, then lần chạy kế tiếp ngay sau khi không còn `MISSING` thêm 0 case và 0 lời gọi LLM (idempotent); mọi đọc/ghi chỉ lọc `project_id` của project đang xử lý, không đọc/ghi project khác, và không sửa quy tắc/điểm coverage (`coverage.py`) hay trạng thái `review_flag`/`VERIFIED` của case do generator tạo. [nguồn: ra-soat §4.6 "sau mỗi đợt sinh test (hoặc theo yêu cầu)"; ràng buộc sở hữu M-011/F-036, F-107]

## In Scope

- Chọn & sắp thứ tự target `MISSING` từ `build_coverage_matrix(...).missing()` (chỉ đọc, không sửa `coverage.py`)
- Gọi đường sinh case hiện có (`TestArchitect`/`AgentRuntime`, prompt coverage-guided) cho từng target; case bù buộc `requirement_ref=item_id` + ≥1 assertion; lưu UNBOUND qua `persist_case_set`/repository single-writer
- Dựng lại ma trận sau khi sinh + summary `synthesized`/`still_missing`; trần target/round; idempotent khi hết gap
- Seam `app/learning/` (coverage-gap), entry point theo yêu cầu (route/CLI sau token gate) + hook opt-in sau đợt sinh test; settings `learning.enabled` (bool, default `false`, non-secret, M-015 ladder + audit)
- Test Python tại `services/agent-orchestrator/tests/test/`

## Out of Scope

- Sửa `app/generator/coverage.py` (target/status/điểm coverage), template ràng buộc số case theo kind (M-011/F-107), hoặc logic sinh scenario/case hiện có khi `learning.enabled=false`
- Tự chạy test case, tự đặt `VERIFIED`, tự xoá `ASSUMPTION_NEEDS_REVIEW`, tự duyệt/áp patch
- Learning entry ngoài phạm vi F-114 (F-115/F-116 sở hữu); thêm bảng/cột/index/migration (`SCHEMA_VERSION` thuộc M-002/F-106)
- UI mới, Rust, đổi route/settings hiện có, sửa M-013/F-119 hoặc M-030/F-127; copy mã `knowledges/` (D-10)

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator cục bộ (Q-04, Bearer TM-1) | trigger/read | Gọi sinh bù theo yêu cầu sau token gate; nhận summary; 401 khi thiếu/sai token |
| `app/learning` coverage-gap service | orchestrate/write | Chọn `MISSING`, gọi generator qua runtime, lưu case qua repository single-writer; không tự VERIFIED/duyệt |
| `TestArchitect` / `AgentRuntime` (M-011/M-016) | generate | Chỉ sinh đề xuất case từ prompt đã mask; runtime ghi `llm_usage`; không ghi DB trực tiếp |
| `Repository` (M-002) | data access | Đọc SiteModel/scenario/case, ghi case UNBOUND qua single-writer queue |
| `build_coverage_matrix` (M-011/F-036) | oracle (read-only) | Nguồn `MISSING` và xác nhận đóng vòng; không bị sửa |
| Settings registry M-015 | validate/audit | `learning.enabled` bool non-secret default `false`; ladder + audit |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| Coverage gap (`CoverageRow`) | `kind` ∈ {`flow_rule`, `field_rule`, `edge`, `api_op`}, `item_id`, `requirement_ref`, `status=MISSING`, `reason`, `scenario_id`, `case_id` (đọc từ M-011 coverage.py) |
| Gap synthesis result | `status` (`ok`/`no_gaps`/`no_site_model`/`no_targets`/`disabled`), `synthesized[]`, `still_missing[]`, counts theo kind, `coverage_pct_before`/`coverage_pct_after` |
| TestCase bù (bảng `test_cases` hiện có) | `case_id`, `requirement_ref=item_id`, `assertions` ≥1, `review_flag` theo generator hiện có, trạng thái UNBOUND, `project_id` |
| `learning.enabled` (settings) | bool default `false`, opt-in, non-secret; thiếu/false ⇒ fail-closed |
| `llm_usage` (M-029) | 1 row/lời gọi LLM (role, provider, model, tokens, status) qua runtime; không prompt/response |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-9 | Chỉ xử lý dòng `MISSING` từ `build_coverage_matrix` (không sửa oracle); thứ tự ưu tiên tất định `flow_rule` > `field_rule` > `api_op` (kind `edge` — OD-2); case bù buộc `requirement_ref=item_id` + ≥1 assertion, lưu UNBOUND qua single-writer, project-scoped | AC-1, AC-2, AC-7 | ra-soat §4.6; coverage.py; case.py:32 |
| BR-10 | Vòng lặp có trần target/round (OD-1), dừng khi không còn `MISSING` hoặc không tiến bộ; gọi lại khi hết gap ⇒ 0 LLM/0 case (idempotent) | AC-2, AC-3, AC-5, AC-7 | [derived từ "đóng vòng coverage MISSING"] |
| BR-11 | Opt-in fail-closed `learning.enabled` (bool default `false`, M-015 ladder + audit); tắt/thiếu ⇒ `disabled`, 0 LLM/0 ghi, back-compat | AC-4, AC-6 | phu-luc-P9 §5 |
| BR-12 | Mọi lời gọi LLM qua `LLMFactory`/`AgentRuntime` (SecretMasker trước call, 1 row `llm_usage`/call), entry point sau loopback token gate (401 trước đọc/LLM), 0 prompt/response lưu DB/log | AC-6 | phu-luc-P9 §5; module NFR-1 |

## Testing Strategy

(populated by qa stage)
