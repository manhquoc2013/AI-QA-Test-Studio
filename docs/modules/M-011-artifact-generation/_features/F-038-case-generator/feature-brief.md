---
id: F-038
name: Case Generator
slug: case-generator
module-id: M-011
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:21Z
last-updated: 2026-12-09T06:51:58Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/generator/case.py
  - services/agent-orchestrator/app/schemas/test_artifact.py
  - services/agent-orchestrator/tests/test/test_generator_case_schema.py
---

# Feature: Case Generator

## Description

Biến `FeatureDoc` đã lint của F-037 thành case JSON có thể chấm được: mỗi `TestCase` phải mang ít nhất một `Assertion` (`kind` ∈ {`visible`,`text`,`url`,`status`,`schema`} + `expected`), một `requirement_ref` trỏ về item SiteModel, một `case_key` ổn định và schema hợp lệ theo `app/schemas/test_artifact.py` (`TestCaseArtifact`, mở rộng additive từ `app/schemas/sop_models.py::TestCase`). Candidate không có assertion bị `CaseRejected` tại cổng — không bao giờ được sinh bù bằng `pytest.skip` hay một "case rỗng". Bộ sinh khử trùng lặp theo `case_key`, báo `per_flow_counts`, gắn `coverage_shortfall` cho flow ra dưới 5 case, và tái sinh trên cùng input phải cho 0 byte khác biệt trên toàn bộ artifact set.

## Business Intent

Đây là chỗ quyết định "có test" hay "có vỏ test": một case không assertion là một dòng báo cáo xanh không đo gì, và một case không trace được là một dòng không ai dám sửa. Bằng cách buộc assertion + `requirement_ref` ở tầng dữ liệu, F-038 biến yêu cầu "0 case thiếu assertion" của P2 thành một bất biến kiểm được bằng `len()` thay vì một lời hứa, đồng thời đảm bảo số lượng (10 flow → ≥50 case) đến từ nội dung chứ không từ việc nhân bản case.

## Flow Summary

Nhận `FeatureDoc` của từng flow → mỗi Scenario thành một hoặc nhiều `TestCaseArtifact` (happy path + các biến thể dữ liệu/biên khai báo trong `@data`) → mỗi step `Then` thành một `Assertion` với `expected` lấy từ bước đó, `requirement_ref` lấy từ `@trace` → dựng `case_key = sha256(canonical_json(...))`, gộp case trùng khoá và đếm `duplicates_dropped` → validate bằng pydantic, candidate 0 assertion bị `CaseRejected(code="no_assertion")` và ghi vào danh sách từ chối → cộng `per_flow_counts`, flow dưới 5 case thành dòng `coverage_shortfall` → trả `CaseSet` và (qua `Repository`) đọc lại theo `case_id` cho `requirement_ref` + số assertion không đổi; chạy lại cả quy trình trên cùng input cho ra bytes y hệt.

## Acceptance Criteria

- AC-13 (Must, unhappy — negative control của module): Given một Scenario sinh ra candidate không có assertion nào, when `generate_cases(scenario)`, then candidate đó bị loại với `CaseRejected(code="no_assertion")`, không xuất hiện trong `CaseSet` và không được thay bằng `pytest.skip`; mọi case còn lại có `len(assertions) >= 1` với `kind` + `expected` khác rỗng. (nguồn: PLAN §2 P2 F-038 — "Mỗi case ≥1 assertion"; negative control "case không assertion bị **loại** ở cổng, không được sinh bù bằng skip")
- AC-14 (Must, unhappy — schema): Given payload thiếu `requirement_ref`, thiếu `objective`, `steps == []` hoặc `test_type` ngoài danh sách đóng, when `TestCaseArtifact.model_validate(payload)`, then ném `ValidationError` nêu đúng đường dẫn field; payload hợp lệ validate qua và giữ default `binding_status="UNBOUND"`, `review_flag="VERIFIED"`. (nguồn: PLAN §2 P2 F-038 — "validate schema"; default lấy từ `app/schemas/sop_models.py:14-15,40-41`)
- AC-15 (Must): Given hai case cùng `case_key` (cùng flow, cùng chữ ký step, cùng `expected`), when sinh, then chỉ còn một case và `duplicates_dropped == 1`; hai case khác `expected` hoặc khác flow giữ nguyên cả hai. (nguồn: PLAN §2 P2 F-038 — "khử trùng lặp")
- AC-16 (Must, unhappy — trace): Given một case có `requirement_ref` rỗng hoặc trỏ tới `item_id` không tồn tại trong SiteModel, when sinh, then ném `MissingRequirementRefError` (rỗng) hoặc đánh dấu `dangling_ref` (treo) và loại case khỏi `CaseSet`; 100% case còn lại có `requirement_ref` non-empty resolve được. (nguồn: PLAN §2 P2 F-040 — "100% case có `requirement_ref`")
- AC-17 (Must, volume): Given SiteModel fixture 10 flow, when `generate_cases` trên cả 10 flow, then tổng case ≥50, mỗi flow ≥5, `per_flow_counts` khớp số case thật, và flow nào ra dưới 5 được báo bằng dòng `coverage_shortfall` (kèm `flow_id`) — không đệm case không assertion cho đủ số. (nguồn: PLAN §2 P2 điều kiện ra — "10 flow → ≥50 case")
- AC-18 (Must — tái sinh): Given cùng SiteModel + cùng tham số, when chạy toàn bộ dây chuyền sinh hai lần rồi so bytes từng artifact (`coverage.json`, `.feature`, case JSON, script, file API test), then `diff_bytes == 0` cho mọi cặp và `case_key` của từng case ổn định giữa hai lần. (nguồn: PLAN §2 P2 điều kiện ra — "tái sinh diff = 0"; "0 case thiếu assertion" đo bằng `sum(not c.assertions) == 0`)
- AC-19 (Must — persistence round-trip): Given case đã sinh, when lưu qua `Repository.save_artifact` rồi đọc lại theo `case_id`, then `requirement_ref` và số assertion không đổi, `binding_status`/`review_flag` giữ đúng giá trị đã lưu và cột `script_path` vẫn `NULL` cho tới khi F-039 gán. [derived: PLAN không nói cách lưu; giữ tương thích hợp đồng `test_cases` M-002 để không phá M-009/M-013]

## In Scope

- `app/schemas/test_artifact.py`: `TestCaseArtifact` (mở rộng additive từ `TestCase`: `assertions`, `requirement_ref`, `case_key`), `Assertion`, `CaseSet`, `CaseRejection`.
- Sinh case từ `FeatureDoc`: happy path + biến thể `@data`, một `Assertion` cho mỗi `Then`.
- Khử trùng lặp theo `case_key`; validate pydantic; loại candidate 0 assertion và case thiếu/treo `requirement_ref`.
- `per_flow_counts` + dòng `coverage_shortfall`; serialize case JSON ổn định (sắp theo `case_key`).
- Đọc lại qua `Repository` để giữ hợp đồng `test_cases` của M-002.

## Out of Scope

- Sinh mã Python/script cho case (F-039) — F-038 dừng ở case JSON có assertion.
- Sinh test API từ `api_ops` (F-040) — case API có cùng schema nhưng do F-040 dựng.
- Chạy case, retry, self-healing (M-013); gán dữ liệu/persona/lease (M-012).
- Sửa `app/schemas/sop_models.py` theo hướng phá vỡ (chỉ được mở rộng additive hoặc import từ đó).
- Prompt/pipeline LLM sinh case từ tài liệu — vẫn qua `TestArchitect` (`app/agents/test_architect.py:51`); nối FTS5 vào `_document_prompt` là quyết định riêng, chưa cam kết ở đây.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Generator (in-process) | writer | Tạo `CaseSet`, ghi case JSON; từ chối case xấu thay vì sửa. |
| `TestArchitect` | caller | Gọi sau khi có `FeatureDoc`; nhận `CaseRejection` để báo cho người dùng. |
| Repository (M-002/M-009) | writer (single-writer queue) | Lưu case qua `save_artifact`; generator không tự mở transaction. |
| Operator/QA | reader | Đọc case JSON, `per_flow_counts`, danh sách từ chối. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `TestCaseArtifact` | Kế thừa `TestCase`: `case_id`, `title`, `objective`, `test_type`, `priority`, `binding_status`, `review_flag`, `preconditions`, `test_data`, `steps`, `postconditions`; thêm `requirement_ref`, `assertions: list[Assertion]`, `case_key`. |
| `Assertion` | `kind` ∈ {visible,text,url,status,schema}, `target` (element_id/url/api_op), `expected` (non-empty). |
| `CaseSet` | `cases: list[TestCaseArtifact]`, `per_flow_counts: dict[str,int]`, `duplicates_dropped: int`, `rejected: list[CaseRejection]`, `shortfalls: list[str]`. |
| `CaseRejection` | `code` ∈ {no_assertion, missing_requirement_ref, dangling_ref, schema_invalid}, `scenario_id`, `detail`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Case không có ≥1 assertion bị loại tại cổng sinh; không có đường nào biến nó thành `pytest.skip` hay case rỗng. | case | PLAN §2 P2 negative control |
| BR-2 | `requirement_ref` là bắt buộc và phải resolve về item SiteModel; treo/rỗng ⇒ loại, không "đoán" chủ. | trace | PLAN §2 P2 F-040 |
| BR-3 | `case_key` là UNIQUE trong `CaseSet` và ổn định giữa các lần chạy; trùng bị gộp và đếm. | dedupe | PLAN §2 P2 "khử trùng lặp" |
| BR-4 | Thứ tự case trong output sắp theo `case_key`; JSON canonical (sort_keys) ⇒ tái sinh 0 byte diff. | determinism | PLAN §2 P2 "tái sinh diff = 0" |
| BR-5 | Schema case chỉ mở rộng additive trên `TestCase` của M-009/M-002: default `binding_status="UNBOUND"`, `review_flag="VERIFIED"` giữ nguyên. | schema | `app/schemas/sop_models.py:14-15,40-41` |

## Testing Strategy

Oracle: `services/agent-orchestrator/tests/test/test_generator_case_schema.py` — đúng đường dẫn cổng đã ghi trong intake `TRI-1796789118460-1881` (`verification_commands[0]`).

| AC | Test |
|---|---|
| AC-13 | `test_case_without_assertion_is_rejected_never_padded_with_skip` (negative control) |
| AC-14 | `test_schema_refuses_missing_ref_objective_steps_and_unknown_type` |
| AC-15 | `test_duplicate_case_keys_collapse_and_different_expectations_survive` |
| AC-16 | `test_every_case_has_a_resolvable_requirement_ref` (negative control: dangling) |
| AC-17 | `test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow` |
| AC-18 | `test_regenerating_unchanged_input_gives_zero_byte_diff` |
| AC-19 | `test_case_round_trips_through_repository_with_ref_and_assertions` |

Cổng: `python -m pytest services/agent-orchestrator/tests/test/test_generator_case_schema.py -q` (exit 0, 0 skipped) — tương ứng cổng "`pytest tests/generator/test_case_schema.py`" của PLAN §2 P2, đặt theo layout test hiện hành của repo. Cổng module `services/agent-orchestrator/tests/test/test_generator_module_gate.py` tổng hợp AC-17/AC-18 với F-036/F-039/F-040.
