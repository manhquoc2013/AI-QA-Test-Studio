---
id: F-037
name: Scenario Generator
slug: scenario-generator
module-id: M-011
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:21Z
last-updated: 2026-12-09T06:51:57Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/generator/scenario.py
  - services/agent-orchestrator/tests/test/test_generator_scenario.py
---

# Feature: Scenario Generator

## Description

Sinh kịch bản Gherkin từ flow của SiteModel và đảm bảo kịch bản đó *đọc được bằng máy*: `generate_scenarios(flow)` dựng `FeatureDoc` với một Feature cho mỗi flow, mỗi Scenario mang bắt buộc tag `@trace:<requirement_ref>` và `@data:<dataset-key>` (hoặc `none`), mỗi bước Given/When/Then trỏ tới element bằng `element_id` có thật trong `elements` chứ không bằng text tự do. `render()` xuất text Gherkin, `parse_feature()` đọc lại thành model, và `lint()` trả danh sách `LintIssue(code, line, scenario_id)` đóng: `missing_trace`, `bad_data_tag`, `orphan_step`, `empty_then`, `syntax`. Không bước nào được mồ côi: step không trỏ tới element/URL quan sát được thì scenario bị từ chối thay vì được ghi ra.

## Business Intent

Scenario Gherkin là bản dịch duy nhất giữa "người đọc hiểu luồng nghiệp vụ" và "máy sinh case có assertion". Nếu tag truy vết và dữ liệu không bị buộc ngay ở tầng này, mọi tầng sau (case JSON, script, test API) mất chủ và bài học từ F-040 "100% case có `requirement_ref`" không thể giữ; lint ở đây là cổng rẻ nhất để chặn kịch bản rỗng nghĩa trước khi nó thành 50 test giả.

## Flow Summary

Nhận một flow của SiteModel (entry page + danh sách edge có thứ tự, mỗi edge mang `element_id` và `to_url`) → dựng `Background` chứa bước mở trang entry → mỗi edge thành một khối `When` (thao tác trên element) + `Then` (kết quả quan sát được: URL đích hoặc element hiện ra) → gắn `@trace` từ `requirement_ref` của flow/edge và `@data` từ khai báo dữ liệu của flow (không có ⇒ `none`) → `lint()` kiểm tag, orphan step, `Then` rỗng, thứ tự Given/When/Then → `render()` xuất text ổn định (thứ tự step = thứ tự edge, không timestamp) và `parse_feature()` đọc lại cho cùng model; scenario không qua lint thì ném lỗi và không có file `.feature` nào được ghi.

## Acceptance Criteria

- AC-7 (Must): Given một flow có ≥3 edge, mỗi edge có `element_id` tồn tại và `to_url` quan sát được, when `generate_scenarios(flow)` rồi `render()`, then text parse lại bằng `parse_feature()` không lỗi, có ≥1 `Scenario`, mỗi Scenario mang tag `@trace:` và `@data:` khác rỗng, và số bước `Then` bằng số edge của flow. (nguồn: PLAN §2 P2 F-037 — "Gherkin parse hợp lệ; `@trace`/`@data` bắt buộc")
- AC-8 (Must, unhappy — negative control): Given một Scenario không có tag `@trace`, when `lint(doc)`, then trả `LintIssue(code="missing_trace")` kèm `scenario_id` + `line`, `valid=False`, và `generate_scenarios` từ chối ghi scenario đó (`ScenarioRejected`). (nguồn: PLAN §2 P2 F-037 "`@trace`/`@data` bắt buộc")
- AC-9 (Must, unhappy — orphan step / negative control): Given một step trỏ tới `element_id` không có trong `elements`, when `lint`/`render`, then trả `LintIssue(code="orphan_step")` và generator ném `OrphanStepError` mà không tạo file `.feature` nào. (nguồn: PLAN §2 P2 F-037 — "không step mồ côi")
- AC-10 (Must, boundary — round-trip): Given một FeatureDoc hợp lệ, when `parse_feature(render(doc))`, then model bằng `doc` và `render(parse_feature(text))` bằng `text` từng byte; với text sai thứ tự (`Then` đứng trước `When`) thì `parse_feature` ném `GherkinSyntaxError` có số `line` đúng. [derived: PLAN chỉ nói "parse hợp lệ", round-trip là cách đo "hợp lệ"]
- AC-11 (Must, unhappy — data tag): Given flow không khai dữ liệu, when render, then `@data:` đúng giá trị `none`; với flow có khai, giá trị phải khớp `^[a-z0-9_.-]+$`; giá trị sai (khoảng trắng, hoa, rỗng) ⇒ `LintIssue(code="bad_data_tag")` và không render. [derived: PLAN buộc `@data` nhưng không định nghĩa cú pháp; chọn slug thường để dùng lại được làm khoá dataset ở M-012]
- AC-12 (Must): Given cùng một flow, when `generate_scenarios` + `render()` hai lần (kể cả khi nguồn trả edge theo thứ tự ngẫu nhiên), then hai text bằng nhau từng byte, thứ tự step bám thứ tự edge đã chuẩn hoá, và không có timestamp/random trong output. (nguồn: PLAN §2 P2 "tái sinh diff = 0")

## In Scope

- Sinh `.feature` Gherkin cho từng flow: `Background` (mở entry page), `Scenario` theo edge, `@trace` + `@data` bắt buộc.
- Bộ parse + render Gherkin con (Feature/Scenario/Given/When/Then/Tags) với round-trip byte-identical và lỗi cú pháp có số dòng.
- `lint()` với 5 mã lỗi đóng: `missing_trace`, `bad_data_tag`, `orphan_step`, `empty_then`, `syntax`.
- Từ chối scenario không đạt lint trước khi ghi file (không ghi một phần).

## Out of Scope

- Sinh case JSON và assertion (F-038) — F-037 chỉ giao FeatureDoc đã lint.
- Sinh script Playwright (F-039) — `.feature` không được biên dịch thành Python ở đây.
- Thực thi Gherkin bằng một runner BDD (behave/pytest-bdd) — chưa chọn runner; đó là quyết định của thiết kế.
- Sinh kịch bản từ tài liệu/chat bằng LLM — đường đó đi qua `TestArchitect` (M-004), không thuộc F-037.
- Màn hình xem/sửa `.feature` — M-011 không sở hữu UI.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Generator (in-process) | writer | Sinh + lint `.feature` dưới artifact root; không ghi file khi lint fail. |
| Orchestrator / `TestArchitect` | caller | Gọi theo flow; nhận `LintIssue` để báo, không sửa text đã render. |
| Operator/QA | reader | Đọc `.feature` và danh sách lỗi lint; có thể chạy lại lint độc lập. |
| SiteModel store (M-010) | reader-only input | Cung cấp flow/edge/element; không ghi ngược. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `FeatureDoc` | `flow_id`, `title`, `tags`, `background: list[Step]`, `scenarios: list[ScenarioDoc]`. |
| `ScenarioDoc` | `scenario_id`, `title`, `tags` (`@trace`, `@data`), `steps: list[Step]` (Given/When/Then theo thứ tự). |
| `Step` | `keyword` ∈ {Given,When,Then,And}, `text`, `element_id` (nullable), `expected` (chỉ Then). |
| `LintIssue` | `code` ∈ {missing_trace,bad_data_tag,orphan_step,empty_then,syntax}, `line`, `scenario_id`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Mỗi Scenario phải có `@trace` trỏ `requirement_ref` của flow/edge và `@data` (slug hoặc `none`); thiếu ⇒ không render. | tags | PLAN §2 P2 F-037 |
| BR-2 | Mọi step phải trỏ tới `element_id` có trong `elements` hoặc `to_url` của edge; không có ⇒ `orphan_step`, không ghi file. | steps | PLAN §2 P2 F-037 |
| BR-3 | Mỗi edge phải sinh đúng một `Then` có `expected` khác rỗng (URL đích hoặc element hiện ra); edge không có kết quả quan sát được ⇒ `UnverifiableEdge`. | Then | [derived: bảo toàn "assertion thật" cho F-038/F-039] |
| BR-4 | Render là hàm thuần: thứ tự step theo thứ tự edge chuẩn hoá, không timestamp, không random ⇒ tái sinh byte-identical. | render | PLAN §2 P2 "tái sinh diff = 0" |
| BR-5 | Không nhận HTML/DOM thô; step chỉ tham chiếu `element_id` của SiteModel (ADR-003). | input | ADR-003; `AGENTS.md` |

## Testing Strategy

Oracle: `services/agent-orchestrator/tests/test/test_generator_scenario.py` (pytest, fixture flow dựng trong test).

| AC | Test |
|---|---|
| AC-7 | `test_generated_feature_parses_with_trace_and_data_tags` |
| AC-8 | `test_scenario_without_trace_fails_lint_and_writes_nothing` (negative control) |
| AC-9 | `test_orphan_step_is_refused_and_no_file_is_written` (negative control) |
| AC-10 | `test_parse_render_roundtrip_is_byte_identical_and_syntax_error_has_line` |
| AC-11 | `test_data_tag_is_none_when_absent_and_must_be_a_slug` |
| AC-12 | `test_two_renders_are_byte_identical_regardless_of_source_order` |

Cổng: `python -m pytest services/agent-orchestrator/tests/test/test_generator_scenario.py -q` (exit 0, 0 skipped) — tương ứng cổng "parse + lint" của PLAN §2 P2. Cổng module `services/agent-orchestrator/tests/test/test_generator_module_gate.py` dùng `.feature` của 10 flow làm đầu vào cho F-038.
