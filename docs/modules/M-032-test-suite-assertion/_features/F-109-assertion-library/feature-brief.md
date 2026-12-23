---
id: F-109
name: Reusable Assertion Library
slug: assertion-library
module-id: M-032
status: proposed
classification: local
priority: medium
created: 2026-12-22T09:01:41Z
last-updated: 2026-12-23T05:53:04Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/generator/assertions.py
  - services/agent-orchestrator/app/schemas/test_artifact.py
  - services/agent-orchestrator/app/browser/pom_codegen.py
  - services/agent-orchestrator/app/generator/api_test.py
  - services/agent-orchestrator/app/generator/case.py
  - services/agent-orchestrator/tests/test/test_m032_assertion_library.py
  - services/agent-orchestrator/tests/test/test_assertion_library.py
---
# Feature: Reusable Assertion Library

## Description

Mở rộng `Assertion`/`AssertionKind` trong `services/agent-orchestrator/app/schemas/test_artifact.py` (hiện chỉ `Literal["visible","text","url","status","schema"]`) với các kind trong báo cáo rà soát: `equals`, `contains`, `status_code`, `json_path`, `count`, `regex`, đồng thời giữ nguyên 5 kind cũ và tên field `kind`/`target`/`expected` để payload `payload_json` đã lưu và consumer F-121 không vỡ. Gom sinh assert vào một thư viện chung trong `app/generator` (một bảng ánh xạ `(family, kind)` → biểu thức assert, escape literal + kiểm AST D6), rồi cho `case.py` phát assertion kiểu mới theo grammar gợi ý tường minh trên Then step, `script.py`/`pom_codegen.py` render kind trang bằng Playwright, `api_test.py` render kind API bằng httpx — thay cho mỗi case tự viết một kiểu assertion khác nhau.

## Business Intent

Assertion trùng lặp và khác chuẩn trong từng case khiến sửa một kiểu kiểm tra phải sửa rải rác và lệch hành vi giữa các case; thư viện assertion tái dùng cho phép case mang assertion giàu ngữ nghĩa (equals/contains/regex/count/status_code/json_path), UI hiển thị badge theo kind, và codegen phát assert nhất quán từ một nguồn duy nhất mà không phá vỡ output đã pin của M-011.

## Flow Summary

Luồng chính: scenario/SiteModel → `case.py` phân loại Then step bằng hàm thuần dùng chung (`classify_then_assertion`: prefix `equals:`/`contains:`/`regex:`/`visible:`/`count=`/`status_code=`/`status=`/`json_path=`) → `Assertion(kind, target, expected)` lưu trong `TestCaseArtifact.assertions` (và `payload_json`) → `script.py` đưa assertions cho `pom_codegen.generate_test_file` (browser) hoặc `api_test.generate_api_tests` (API) → cả hai gọi cùng thư viện chung để phát đúng câu assert đã escape, parse được AST và qua `assert_no_injected_nodes` với import allow-list theo family. Luồng phụ: payload cũ với kind `text`/`url`/`visible`/`status`/`schema` vẫn validate và render byte-identical như trước; Then step không có prefix giữ legacy `url` (expected khác rỗng) hoặc `text`. Luồng lỗi: kind ngoài `AssertionKind`, `target`/`expected` rỗng ⇒ `ValidationError`; kind không hợp lệ cho family, `expected` sai dạng (`count` không phải số nguyên ≥ 0, `status_code`/`status` ngoài 100..599, `regex` không compile được hoặc > 1024 ký tự), path `json_path` chứa `__` hoặc quá sâu ⇒ từ chối typed, 0 dòng code, không thực thi input chưa escape.

## Acceptance Criteria

- AC-7 (Must): Given `Assertion`/`AssertionKind` trong `app/schemas/test_artifact.py`, when validate assertion cũ và mới, then `AssertionKind` giữ 5 kind cũ (`visible`, `text`, `url`, `status`, `schema`) và thêm 6 kind `equals`, `contains`, `status_code`, `json_path`, `count`, `regex`; kind ngoài danh sách, `target` rỗng, `expected` rỗng ⇒ `ValidationError`; payload JSON đã lưu của case cũ (kind `text`/`url`/...) vẫn parse không đổi bytes/`case_key`; field vẫn tên `kind`/`target`/`expected` (F-121 AC-29 đọc `payload_json.assertions`); không thêm field bắt buộc mới vì assertion gắn với case/step hiện có (một case = một Then step). [nguồn: "`type` (`visible`, `equals`, `contains`, `status_code`, `json_path`, `count`, `regex`), `target` (selector/element/field), `expected`"; module brief "mở rộng Assertion/AssertionKind trong schemas/test_artifact.py"] [derived: giữ tên `kind` thay vì đổi thành `type` và giữ 5 kind cũ để tương thích ngược]
- AC-8 (Must): Given thư viện assertion chung mới trong `app/generator` (DR-2: `app/generator/assertions.py`), when sinh code cho một assertion bất kỳ, then chỉ một bảng ánh xạ `(family ∈ {browser, api}, kind)` → biểu thức assert được mọi codegen dùng; mọi literal escape qua `repr`/`comment_safe`, code sinh parse được bằng `ast.parse` và qua `assert_no_injected_nodes` với import allow-list tham số hoá (browser `{pytest, playwright, pages, re}`; API `{os, httpx, re}`) (D6/F-039 AC-22, SEC-M032-04/05); kind không hỗ trợ cho family hoặc `expected` sai dạng (`count` không phải số nguyên ≥ 0, `status_code`/`status` không phải số 100..599, `regex` không compile được hoặc > 1024 ký tự) ⇒ từ chối typed (`AssertionUnsupportedError`/`AssertionValueError`, đều là `ValueError` có `.code`), 0 dòng code. [nguồn: "sinh assert từ thư viện chung (playwright `expect()` / API check), tránh mỗi case viết assertion khác nhau."] [derived: bảng ánh xạ, validate expected, từ chối typed, node-check theo family]
- AC-9 (Must): Given case browser có assertion, when `script.py` gọi `pom_codegen.generate_test_file(..., assertions=...)`, then mỗi kind trang render đúng qua thư viện chung: `visible` → `assert <loc>.is_visible()`; `equals`/`text` → `assert <loc>.inner_text() == expected`; `contains` → `assert expected in <loc>.inner_text()`; `regex` → `import re` (chỉ khi cần) + `assert re.search(pattern, <loc>.inner_text()) is not None`; `count` → `assert <loc>.count() == int(expected)`; `url` → `assert pom.page.url == expected`; `bound_visible` giữ nguyên; kind chỉ dành API (`status`, `status_code`, `json_path`, `schema`) gửi cho browser ⇒ từ chối typed; chuỗi render legacy giữ nguyên byte-for-byte, script vẫn BOUND 0 `pytest.skip` và cùng case ⇒ cùng bytes. [nguồn: "`generator/script.py` + `pom_codegen.py` sinh assert từ thư viện chung (playwright `expect()` / API check)"] [derived: ánh xạ từng kind sang hàm Playwright theo DR-2]
- AC-10 (Must): Given case API/`api_op` có assertion (map `op["assertions"]` tùy chọn), when `api_test.generate_api_tests`/`render_api_test_file` sinh file pytest httpx, then dùng cùng thư viện chung cho kind API: `status_code`/`status` → `response.status_code == expected`; `json_path` → `_json_path(payload, path) == expected` (hàm thuần duyệt dict/list, không `eval`/`exec`/`getattr`, từ chối key `__`-dunder, độ sâu ≤ 16); `count` → `len(_json_path(payload, path)) == expected`; `schema` → kiểm response theo schema hiện có; `equals`/`contains`/`regex` → so trên `response.text`; base URL chỉ đọc từ `os.environ["QA_API_BASE_URL"]`, secret mask như hiện tại; `render_api_test_file` chạy `ast.parse` + node-check tham số hoá (allow-list `{os, httpx, re}`, không `eval`/`exec`/`getattr`/`__import__`); kind trang gửi cho API (`visible`, `url`) bị từ chối typed; cùng input ⇒ cùng output bytes. [nguồn: "sinh assert từ thư viện chung (playwright `expect()` / API check)"; module brief "generators case/script/api_test"] [derived: ánh xạ kind sang httpx assertion, `_json_path` thuần, node-check API theo SEC-M032-05]
- AC-11 (Must): Given Then step của scenario và SiteModel, when `case.py` sinh `Assertion` qua hàm phân loại thuần `classify_then_assertion(then_step, trace)`, then grammar prefix tường minh trong `then_step.expected` cho ra kind mới tất định: `equals:<text>`, `contains:<text>`, `regex:<pattern>`, `visible:<label>`, `count=<int>`, `status_code=<n>` / `status=<n>`, `json_path=<path> == <value>`; không có prefix ⇒ legacy giữ nguyên (`url` khi expected khác rỗng, ngược lại `text`) để golden/`case_key` pin của F-038 không đổi; prefix sai dạng vẫn giữ kind tương ứng để renderer từ chối typed; `target` = `element_id` hoặc trace (riêng `json_path` target = path); cả 7 kind nguồn phát được từ đầu vào phù hợp; cùng input ⇒ cùng payload/`case_key`; scenario không có Then vẫn bị từ chối `no_assertion`. [nguồn: "thực thể `assertion` gắn vào từng step: `type` (...)`"; module brief "generators case/script/api_test so generated cases can emit the richer assertions"] [derived: grammar chốt theo design DR-2; hàm phân loại thuần, ưu tiên giữ output legacy]
- AC-12 (Must): Given nhánh mã nguồn M-032/F-109, when chạy gate Python, then test pin của M-011/F-038/F-039/F-040 (byte-identical case set, POM, API test) vẫn xanh; test mới phủ ma trận kind × family (browser/API) và các ca từ chối; `app/generator` vẫn thuần tất định không network/DB/clock (`re` là stdlib, không I/O); `python -m pytest`, `python -m ruff check app tests`, `python scripts/check_layers.py` xanh; 0 dependency runtime mới, 0 mã copy từ `knowledges/` (D-10). [nguồn: AGENTS.md; M-011 AC-15] [derived: gate set và tương thích ngược]

## In Scope

- `app/schemas/test_artifact.py`: mở rộng `AssertionKind` (6 kind mới) và validate của `Assertion` (giữ 5 kind cũ, giữ field `kind`/`target`/`expected`).
- Thư viện assertion chung trong `app/generator` (DR-2: `app/generator/assertions.py`): bảng ánh xạ `(family, kind)` → biểu thức assert cho browser và API, escape literal, kiểm AST D6 với import allow-list theo family, validate `expected` theo kind.
- `app/generator/case.py`: `classify_then_assertion` phân loại Then step theo grammar prefix, giữ nguyên output legacy.
- `app/generator/script.py` + `app/browser/pom_codegen.py`: render toàn bộ kind trang qua thư viện chung.
- `app/generator/api_test.py`: render kind API qua thư viện chung + node-check API.

## Out of Scope

- UI badge assertion và form ISO 29119 — M-020/F-121 sở hữu (chỉ tiêu thụ `payload_json.assertions`).
- `app/generator/scenario.py`, gherkin syntax, coverage matrix/oracle (M-011/F-107 sở hữu); F-109 không đổi cú pháp Gherkin, chỉ đọc `Step.text`/`element_id`/`expected`.
- Thêm bảng/cột lưu assertion riêng hay migration mới (assertion nằm trong `test_cases.payload_json`).
- Thực thi assertion trong runner Rust hay self-healing locator (M-005/M-013 sở hữu).
- UI/logic của thư viện assertion theo ngôn ngữ tự nhiên (LLM) — phân loại phải thuần tất định.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Generator pipeline (M-011/F-038, F-039, F-040) | in-process consumer | Gọi thư viện chung để sinh assertion và code; thuần, không network/DB |
| Workbench UI (M-020/F-121) | read-only consumer | Đọc `payload_json.assertions` (kind bất kỳ) để render badge |
| Operator | read | Nhận case/script chứa assertion đã escape; không có quyền viết mã sinh ra |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|

| `Assertion` (`test_artifact.py`) | `{kind, target, expected}` — `kind` thuộc 11 giá trị, `target`/`expected` chuỗi không rỗng |
| `AssertionKind` | `Literal["visible","text","url","status","schema","equals","contains","status_code","json_path","count","regex"]` |
| Bảng ánh xạ assertion (mới) | `(family ∈ {browser, api}, kind, target, expected)` → dòng code assert hoặc lỗi typed `AssertionUnsupportedError`/`AssertionValueError` |
| Phân loại Then step (mới) | Hàm thuần `classify_then_assertion(then_step, trace) → (kind, target, expected)` theo grammar prefix |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|

| BR-1 | Giữ 5 kind cũ; `text` tương đương `equals`, `status` tương đương `status_code`; payload cũ byte-identical | AC-7, AC-9, AC-12 | report §4.1; `test_artifact.py:22`; DR-2 |
| BR-2 | Một bảng ánh xạ assertion duy nhất cho mọi codegen; literal luôn escape + kiểm AST D6 với import allow-list theo family | AC-8, AC-9, AC-10 | report §4.1; F-039 AC-22; SEC-M032-04/05 |
| BR-3 | `expected` phải hợp lệ theo kind (`count` số nguyên ≥ 0, `status_code`/`status` 100..599, `regex` compile được và ≤ 1024 ký tự, `json_path` không key `__` và sâu ≤ 16) trước khi phát code | AC-8, AC-10 | derived; SEC-M032-05/06 |
| BR-4 | `case.py` tất định; không prefix ⇒ legacy `url`/`text`; prefix grammar DR-2 (`equals:`, `contains:`, `regex:`, `visible:`, `count=`, `status_code=`, `status=`, `json_path=<path> == <value>`) phát kind mới | AC-11, AC-12 | M-011 AC-15; design DR-2 |
| BR-5 | Không thêm bảng/cột/migration; assertion sống trong `payload_json`; không đổi tên field `kind` | AC-7, AC-12 | F-106 AC-25; F-121 AC-29 |

## Testing Strategy

(populated by qa stage)
