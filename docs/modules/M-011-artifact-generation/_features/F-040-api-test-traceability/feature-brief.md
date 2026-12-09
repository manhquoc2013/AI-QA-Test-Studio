---
id: F-040
name: API Test &amp; Traceability
slug: api-test-traceability
module-id: M-011
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:22Z
last-updated: 2026-12-09T06:51:59Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/generator/api_test.py
  - services/agent-orchestrator/tests/test/test_generator_api_test.py
---

# Feature: API Test &amp; Traceability

## Description

Hai nửa gắn liền của M-011. Nửa thứ nhất: mỗi operation trong `api_ops` của SiteModel (method + path + status mong đợi + schema phản hồi bắt được) sinh ra một test httpx thật — assert status, assert body khớp JSON schema, chạy được trên mock API; `api_op` thiếu schema chỉ được assert status và bị đánh dấu `schema_unavailable`, không được sinh một test không assertion. Nửa thứ hai: trace index map `case_id → requirement_ref → item_id` cho toàn bộ artifact set (UI case, script BOUND, API case), tính `bind_ratio = bound_cases / total_cases` và xuất `bind_report` liệt kê từng case UNBOUND kèm lý do; ref rỗng hoặc treo bị loại khỏi tử số thay vì được đếm cho đủ ngưỡng 95%.

## Business Intent

Một bộ test tự sinh chỉ đáng tin khi mỗi case trả lời được "case này bảo vệ yêu cầu nào" — đó là điều kiện để M-013 phân loại lỗi sản phẩm và để M-012 gắn dữ liệu đúng chỗ. Đồng thời cổng P2 "bind ≥95%" chỉ có nghĩa nếu định nghĩa BOUND/UNBOUND là dữ liệu đo được chứ không phải cảm nhận; F-040 biến nó thành một phép chia có bằng chứng, kèm danh sách chỗ còn hở để người dùng quyết định thay vì phát hiện muộn.

## Flow Summary

Đọc `api_ops` từ SiteModel → với mỗi operation dựng `ApiCase` (method, path đã thay path-param, expected status, schema) → render file pytest dùng `httpx` gọi base URL của mock/fixture, header/body đã qua `SecretMasker` nên chỉ còn placeholder → chạy trên mock API: status sai hoặc body lệch schema ⇒ FAIL → gom mọi case (UI, script, API) vào trace index theo `requirement_ref`, resolve về item SiteModel; ref treo ⇒ `dangling_ref` và bị loại khỏi tử số → tính `bind_ratio`, so với 0.95, xuất `bind_report` (UNBOUND + lý do: `no_element`, `no_assertion`, `dangling_ref`) → orchestrator ghi artifact và cổng module đọc lại.

## Acceptance Criteria

- AC-26 (Must): Given một `api_op` có method, path, expected status và JSON schema phản hồi, when `generate_api_tests(api_ops)` rồi chạy `pytest` trên file sinh ra với mock API, then test gọi đúng method+path, assert status == expected, assert body khớp schema, và pass; đổi expected status trong test ⇒ FAIL. (nguồn: PLAN §2 P2 F-040 — "Test httpx từ `api_ops`; assert status + schema")
- AC-27 (Must, unhappy — negative control): Given một `api_op` không có schema phản hồi, when sinh, then test chỉ assert status và `api_op` đó xuất hiện trong `schema_unavailable`; không có test nào được sinh ra với 0 assertion. (nguồn: PLAN §2 P2 F-040 "assert status + schema"; negative control "case không assertion bị loại ở cổng")
- AC-28 (Must — traceability): Given artifact set của 10 flow, when `build_trace_index`, then `sum(1 for c in all_cases if not c.requirement_ref) == 0`, mỗi entry resolve `case_id → requirement_ref → item_id` có thật trong SiteModel, và case có ref treo được đánh `dangling_ref` + bị loại khỏi tử số bind thay vì tính là BOUND. (nguồn: PLAN §2 P2 F-040 — "100% case có `requirement_ref`")
- AC-29 (Must — bind ≥95%): Given artifact set 10 flow, when `compute_bind_report`, then `bound_cases / total_cases >= 0.95` với BOUND = có script sinh + ≥1 assert + locator resolve element (case API: test `api_op` sinh + pass mock), `bind_report` liệt kê mọi case UNBOUND kèm lý do; hạ một case BOUND xuống UNBOUND trong fixture ⇒ ratio < 0.95 và cổng FAIL (negative control). (nguồn: PLAN §2 P2 điều kiện ra — "bind ≥95%")
- AC-30 (Must — security boundary): Given `api_op` bắt được header `Authorization`/cookie/token, when sinh test API, then giá trị thô không là substring của bất kỳ file sinh ra; chỉ có placeholder thuộc họ che secret của `SecretMasker` (một nhãn kiểu `REDACTED_` + loại giá trị, ví dụ loại JWT hoặc API key) hoặc tham chiếu env; `SecretMasker` chạy trước mọi lời gọi LLM trên đường này. (nguồn: KB-006/ADR-006; `AGENTS.md` zero-leak outbound)

## In Scope

- `app/generator/api_test.py`: `ApiCase` + render pytest/httpx từ `api_ops` (method, path param, expected status, schema), chạy trên mock API dựng bằng `httpx`/FastAPI `TestClient`.
- Trace index `case_id → requirement_ref → item_id` trên toàn bộ artifact set; phát hiện `dangling_ref`.
- `bind_report`: `bound_cases`, `total_cases`, `bind_ratio`, danh sách UNBOUND + lý do (`no_element`, `no_assertion`, `dangling_ref`).
- Che secret trên header/body trước khi render (dùng `SecretMasker` sẵn có).

## Out of Scope

- Gọi API thật của site/khách hàng, lưu credential thật — test chỉ chạy trên mock/fixture trong gate.
- UI hiển thị bind report/trace (M-011 không sở hữu UI); report là hợp đồng dữ liệu JSON.
- Chạy suite, phân loại lỗi, healer (M-013); sinh dữ liệu/persona (M-012).
- Mở rộng capture API hay dedupe `api_ops` theo operation (M-010 F-033) — F-040 chỉ tiêu thụ.
- Sửa `app/security/*` hay `app/evidence/*` — chỉ dùng lại.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Generator (in-process) | writer | Sinh test API + trace index + bind report dưới artifact root. |
| Orchestrator | caller | Đọc `bind_ratio` để quyết định đạt/không đạt cổng P2. |
| Operator/QA | reader | Đọc `bind_report`, chạy test API trên mock; không sửa file sinh. |
| `SecretMasker` (M-003) | service | Chạy trước khi render/LLM; đầu ra chỉ placeholder. |
| SiteModel store (M-010) | reader-only input | `api_ops` là nguồn duy nhất cho test API. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `ApiCase` | `api_op_id`, `requirement_ref`, `method`, `path`, `expected_status`, `schema` (nullable), `source` (file pytest sinh ra). |
| `TraceEntry` | `case_id`, `requirement_ref`, `item_id`, `kind` ∈ {ui, script, api}. |
| `TraceIndex` | `entries: list[TraceEntry]`, `dangling: list[TraceEntry]`; tra `case_id → item_id`. |
| `BindReport` | `bound_cases`, `total_cases`, `bind_ratio`, `unbound: list[(case_id, reason)]`; `reason` ∈ {no_element, no_assertion, dangling_ref}. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Mỗi `api_op` sinh đúng một test; không có assertion nghĩa là không có test (thiếu schema ⇒ assert status + `schema_unavailable`). | api case | PLAN §2 P2 F-040; AC-27 |
| BR-2 | `requirement_ref` bắt buộc trên mọi case; ref rỗng/treo bị loại khỏi tử số bind và được báo, không được đếm cho đủ 95%. | trace/bind | PLAN §2 P2 F-040; AC-28 |
| BR-3 | `bind_ratio = bound_cases / total_cases`; BOUND = script sinh + ≥1 assert + locator resolve (API: test `api_op` pass mock); ngưỡng 0.95. | bind | PLAN §2 P2 "bind ≥95%"; AC-29 |
| BR-4 | Test API chỉ chạy trên mock/fixture, không gọi mạng ngoài trong gate; base URL tiêm qua env. | execution | [derived: Q-04 single local user + gate phải tất định] |
| BR-5 | Secret chỉ tồn tại dưới placeholder họ `REDACTED_` của `SecretMasker` hoặc tham chiếu env; `SecretMasker` chạy trước mọi lời gọi LLM. | security | KB-006; ADR-006 |
| BR-6 | Output sắp theo `api_op_id`/`case_id` và không timestamp ⇒ tái sinh 0 byte diff. | determinism | PLAN §2 P2 "tái sinh diff = 0" |

## Testing Strategy

Oracle: `services/agent-orchestrator/tests/test/test_generator_api_test.py` (mock API dựng trong test bằng FastAPI `TestClient`/`httpx`, không mạng ngoài).

| AC | Test |
|---|---|
| AC-26 | `test_each_api_op_gets_an_httpx_test_asserting_status_and_schema` |
| AC-27 | `test_api_op_without_schema_asserts_status_and_is_flagged` (negative control) |
| AC-28 | `test_every_case_has_a_resolvable_requirement_ref_and_dangling_is_listed` |
| AC-29 | `test_bind_ratio_meets_ninety_five_percent_and_reports_unbound` (negative control: hạ 1 case ⇒ fail) |
| AC-30 | `test_generated_api_test_never_contains_a_raw_token` |

Cổng: `python -m pytest services/agent-orchestrator/tests/test/test_generator_api_test.py -q` (exit 0, 0 skipped) — tương ứng cổng "pytest trên mock API" của PLAN §2 P2. Cổng module `services/agent-orchestrator/tests/test/test_generator_module_gate.py` tổng hợp AC-29 với F-036..F-039 để chứng minh đủ 6 điều kiện ra của P2.
