---
id: F-039
name: Script Codegen v2
slug: script-codegen-v2
module-id: M-011
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:22Z
last-updated: 2026-12-09T06:51:58Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/generator/script.py
  - services/agent-orchestrator/app/browser/pom_codegen.py
  - services/agent-orchestrator/tests/test/test_generator_script.py
---

# Feature: Script Codegen v2

## Description

Nâng `app/browser/pom_codegen.py` từ skeleton sang script thật mà không phá hợp đồng cũ. Đường UNBOUND hiện tại (gọi `generate_test_file(case_id, title, page_class, page_module, steps=[...])` không kèm assertion) giữ nguyên hành vi: đúng một `pytest.skip('UNBOUND: locators not bound yet')` và 0 `assert`. Đường mới — case BOUND có `assertions` — sinh script Playwright + pytest trong đó mỗi expectation thành một `assert` thật, `ast.parse` phải qua trước khi trả về, và số `pytest.skip` phải bằng 0: nếu template rơi vào tình huống cần skip cho một case BOUND thì generator ném `UnboundCaseError` thay vì ghi file. `generate_page_object` không được đổi một byte nào. Mã sinh ra chạy được trên fixture app, phân biệt đúng/sai bằng FAIL thật.

## Business Intent

P2 chỉ có nghĩa khi "test đã sinh" là test *chạy*. Hiện `pom_codegen.py:134` biến mọi case thành skip nên báo cáo luôn xanh mà không đo gì — đúng thứ mà Self-Healing/Analyzer (M-013) phải tách khỏi lỗi sản phẩm. F-039 là feature quyết định "có test chạy" thay vì "có skeleton" (PLAN §2 P2 xác định đây là rủi ro chính của giai đoạn), đồng thời là nơi bảo vệ giá trị đã giao của M-006: output POM và hành vi UNBOUND phải bất biến.

## Flow Summary

Nhận `TestCaseArtifact` đã BOUND (element resolve được + ≥1 assertion) → chọn Page Object theo `flow_id`/page của element → render script bằng đúng bộ `identifier()`/`_class_identifier()`/`_locator_expression()` sẵn có để tên không trôi → mỗi `Assertion` thành một dòng `assert` (visible/text/url/status/schema) → kiểm bằng `ast`: file parse được và số node `Assert` ≥ số assertion, nếu không thì ném lỗi chứ không trả source → ghi vào `tests/generated/<flow>/<case>.py` (đường dẫn tất định) → chạy `pytest` trên thư mục sinh ra với fixture app: `skipped == 0`, `failed == 0`; sửa một `expected` thì đúng test đó FAIL. Case UNBOUND đi đường cũ và vẫn skip đúng một lần.

## Acceptance Criteria

- AC-20 (Must — compatibility): Given fixture `LOCATORS` của `services/agent-orchestrator/tests/test_pom_codegen.py`, when `generate_page_object("Trang đăng nhập", LOCATORS, url=...)`, then source bằng từng byte với output đóng băng trước F-039 (golden), và `generate_page_object` gọi 2 lần cho cùng source. (nguồn: PLAN §2 P2 F-039 — chỉ `pom_codegen.py` là tệp chạm cho phần test-file; POM là hợp đồng M-006 đang chạy)
- AC-21 (Must — compatibility/negative control): Given lời gọi cũ `generate_test_file(case_id, title, page_class, page_module, steps=[...])` (không có assertion), when sinh, then source chứa đúng 1 `pytest.skip('UNBOUND: locators not bound yet')` và 0 `assert`, `ast.parse` qua, và `services/agent-orchestrator/tests/test_pom_codegen.py::test_test_file_compiles_and_skips_unbound` vẫn pass **không sửa test**. (nguồn: seam `app/browser/pom_codegen.py:105-138`; PLAN §2 P2 — skip chỉ được phép ở case không BOUND)
- AC-22 (Must — BOUND): Given case BOUND có k assertion, when `generate_test_file(..., assertions=[...])`, then `source.count("pytest.skip") == 0`, số node `ast.Assert` ≥ k, mỗi step expectation có ít nhất một assert tương ứng, và source `ast.parse` được. (nguồn: PLAN §2 P2 F-039 — "0 `pytest.skip` cho case BOUND; `ast.parse`; … assertion thật")
- AC-23 (Must — chạy thật): Given 50 case BOUND sinh từ fixture 10 flow, when chạy `pytest` trên thư mục sinh ra với fixture app, then kết quả có `skipped == 0` và `failed == 0`. (nguồn: PLAN §2 P2 F-039 cổng — "sinh 50 case rồi pytest chúng")
- AC-24 (Must, unhappy — negative control): Given một script BOUND đã sinh, when sửa một `expected` thành giá trị sai rồi chạy `pytest`, then đúng test đó FAIL (`failed == 1`), không skip và không pass. [derived: cổng "chạy được" chỉ có nghĩa nếu test phân biệt được đúng/sai]
- AC-25 (Must — determinism): Given một case BOUND, when sinh hai lần, then source byte-identical; ghi lại vào tệp đã có cùng nội dung cho 0 byte diff và không rewrite (mtime không đổi); không timestamp/random trong output. (nguồn: PLAN §2 P2 "tái sinh diff = 0")

## In Scope

- `app/browser/pom_codegen.py`: thêm đường BOUND cho `generate_test_file` (tham số `assertions`), giữ nguyên signature cũ và hành vi UNBOUND; `generate_page_object` bất biến.
- `app/generator/script.py`: chọn Page Object/module đích, dựng `AssertionPlan` từ `TestCaseArtifact`, ghi file theo đường dẫn tất định `tests/generated/<flow_id>/test_<case_key>.py`.
- Guard bằng `ast` trước khi trả source: parse được + đủ assert + 0 skip với case BOUND.
- Chạy được trên fixture app: fixture là app cục bộ (HTML tĩnh/FastAPI) phục vụ cho gate, không phải site thật.

## Out of Scope

- Sinh `api_op` test httpx và trace index (F-040).
- Chạy suite, retry, phân tích lỗi, patch tự động (M-013) — F-039 chỉ sinh script đúng.
- Sửa `identifier()`, `_locator_expression()`, `HEADER` hay bất kỳ hành vi POM nào (AC-20 chốt bất biến).
- Chạy test trên site thật/qua mạng hoặc qua MCP runner; orchestrate Playwright thật thuộc M-006/M-013.
- UI hiển thị script/diff — M-011 không sở hữu UI.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Generator (in-process) | writer | Sinh + ghi script; từ chối BOUND không assert/skip. |
| Orchestrator | caller | Gọi cho từng case BOUND; nhận `UnboundCaseError` để báo. |
| Operator/QA | reader/runner | Đọc script, chạy `pytest` trên thư mục sinh ra; không sửa script (header cấm). |
| Fixture app (test) | target | Chỉ tồn tại trong test, không phải hạ tầng sản phẩm. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `BoundScript` | `case_id`, `case_key`, `path` (`tests/generated/<flow_id>/test_<case_key>.py`), `source`, `assert_count`, `skip_count` (0 với BOUND). |
| `AssertionPlan` | Danh sách `(kind, locator_expr, expected)` dựng từ `TestCaseArtifact.assertions` qua `_locator_expression`. |
| `ScriptSet` | `scripts: list[BoundScript]`, `unbound: list[str]`, `skipped_count` (= 0 cho BOUND). |
| `UnboundCaseError` | Lỗi khi một case BOUND rơi vào nhánh cần skip; không bao giờ ghi file. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | `generate_page_object` và mọi helper dựng định danh là hợp đồng bất biến của M-006; F-039 không đổi byte. | POM | AC-20; `app/browser/pom_codegen.py:21-102` |
| BR-2 | `pytest.skip` chỉ được tồn tại ở case UNBOUND; case BOUND có skip ⇒ `UnboundCaseError`, không ghi file. | test file | PLAN §2 P2 điều kiện ra; `app/browser/pom_codegen.py:134` |
| BR-3 | Mỗi expectation phải thành `assert` thật (không comment `# TODO(bind)` cho case BOUND). | assertion | PLAN §2 P2 F-039 "assertion thật" |
| BR-4 | Source kiểm bằng `ast` trước khi trả/ghi: parse được, đủ `Assert`, 0 skip với BOUND. | guard | AC-22 |
| BR-5 | Đường dẫn và tên hàm tất định từ `case_key`/`case_id` (qua `identifier`), không timestamp ⇒ tái sinh 0 byte diff. | determinism | `app/browser/pom_codegen.py:1-6`; AC-25 |
| BR-6 | Script không chứa secret thô; dữ liệu nhạy cảm lấy từ env/placeholder `[REDACTED_*]`. | security | KB-006; ADR-006 |

## Testing Strategy

Oracle: `services/agent-orchestrator/tests/test/test_generator_script.py`; bộ test cũ `services/agent-orchestrator/tests/test_pom_codegen.py` là hợp đồng hồi quy, **không được sửa** (AC-21).

| AC | Test |
|---|---|
| AC-20 | `test_page_object_output_is_byte_identical_to_golden` |
| AC-21 | `test_unbound_generation_still_emits_exactly_one_skip_and_no_assert` (negative control, chạy cùng `tests/test_pom_codegen.py::test_test_file_compiles_and_skips_unbound`) |
| AC-22 | `test_bound_generation_has_asserts_and_zero_skip` |
| AC-23 | `test_fifty_bound_scripts_run_with_zero_skips_and_zero_failures` (sinh 50 rồi gọi pytest trên thư mục sinh ra) |
| AC-24 | `test_mutated_expectation_makes_the_generated_test_fail` (negative control) |
| AC-25 | `test_regenerating_the_same_case_is_byte_identical_and_not_rewritten` |

Cổng: `python -m pytest services/agent-orchestrator/tests/test/test_generator_script.py services/agent-orchestrator/tests/test_pom_codegen.py -q` (exit 0, 0 skipped) — tương ứng cổng "sinh 50 case rồi pytest chúng" của PLAN §2 P2. Cổng module `services/agent-orchestrator/tests/test/test_generator_module_gate.py` khẳng định lại `sum(skip_count) == 0` trên toàn bộ case BOUND của fixture 10 flow.
