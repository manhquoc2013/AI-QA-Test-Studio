---
id: F-036
name: Coverage Matrix
slug: coverage-matrix
module-id: M-011
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:19Z
last-updated: 2026-12-10T02:56:31Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/generator/coverage.py
  - services/agent-orchestrator/tests/test/test_generator_coverage.py
---

# Feature: Coverage Matrix

## Description

Tầng đầu tiên của M-011: biến SiteModel của M-010 thành một bảng phủ đo được. `build_coverage_matrix(site_model)` duyệt toàn bộ item nguồn — mỗi dòng `flow_edges` (edge), mỗi field có ràng buộc kiểm tra được của `elements` (`required`/`pattern`/`max_length`), mỗi business rule khai trong `flows`, và mỗi operation trong `api_ops` — để sinh đúng một `CoverageRow` cho mỗi target, với `row_key` ổn định `(kind, item_id)`, `requirement_ref` trỏ về item nguồn, `status` ∈ {COVERED, PARTIAL, MISSING} và `reason` khi thiếu. Matrix mang `coverage_pct` tính từ chính các dòng (không đếm lại từ nguồn), `missing()` trả các dòng chưa phủ, và toàn bộ dòng được sắp theo `(kind, item_id)` nên hai lần chạy cùng input cho ra cùng bytes.

## Business Intent

Người làm QA cần biết chỗ nào của ứng dụng chưa có test trước khi tin một con số "đã phủ". Không có matrix, mọi tuyên bố coverage của module là cảm tính và kế hoạch M-012/M-013 không có chỗ bám; biến nó thành dữ liệu có dòng, có trạng thái và có chủ (`requirement_ref`) để con số % phủ kiểm chứng lại được thay vì được tin.

## Flow Summary

Đọc SiteModel qua store của M-010 → liệt kê target theo 4 loại (`edge`, `field_rule`, `flow_rule`, `api_op`), chuẩn hoá `item_id` và `requirement_ref` → so với tập scenario/case hiện có (nếu có) để gán trạng thái: có case BOUND phủ ⇒ COVERED, chỉ có scenario hoặc case UNBOUND ⇒ PARTIAL, không có gì ⇒ MISSING kèm `reason` (`element_missing`, `dangling_scenario_ref`, `no_case`) → tính `coverage_pct = round(100 × COVERED / total, 2)`, với `total = 0` cho 0.0 chứ không phải 100 → trả `CoverageMatrix` (rows + pct + `missing()` + `duplicate_targets_dropped`) → orchestrator ghi `coverage.json` và bước tái sinh đọc lại đúng bytes đó.

## Acceptance Criteria

- AC-1 (Must): Given SiteModel 10 flow có N edge, M field-rule, K flow-rule và P `api_op`, when `build_coverage_matrix(site_model)`, then trả đúng N+M+K+P `CoverageRow`, mỗi dòng có `kind` ∈ {`edge`,`field_rule`,`flow_rule`,`api_op`}, `row_key` = `(kind, item_id)`, `status` ∈ {COVERED,PARTIAL,MISSING} và `requirement_ref` khác rỗng. (nguồn: PLAN §2 P2 F-036 — "Mỗi edge/field/rule sinh dòng có trạng thái")
- AC-2 (Must, unhappy — missing input / negative control): Given một edge trỏ tới `element_id` không tồn tại trong `elements`, when build, then vẫn có một dòng cho edge đó với `status=MISSING` và `reason=element_missing`; matrix không ném lỗi và không bỏ dòng. [derived: PLAN không nói đầu vào thiếu thì xử lý sao; bỏ dòng sẽ thổi phồng % phủ nên chọn dòng MISSING có lý do]
- AC-3 (Must): Given matrix đã build, when đọc `coverage_pct`, then nó bằng `round(100 * covered / total, 2)` và bằng giá trị test tính độc lập từ rows; thêm một dòng MISSING làm pct giảm; với `total == 0` thì `coverage_pct == 0.0` và `missing() == []`. (nguồn: PLAN §2 P2 F-036 — "% phủ tính được")
- AC-4 (Must, unhappy — consumer không có UI): Given matrix có cả ba trạng thái, when gọi `missing()`, then chỉ trả dòng MISSING/PARTIAL, mỗi dòng mang `kind`, `item_id`, `requirement_ref` và `reason`, serialize được `json.dumps` và không chứa dòng COVERED. [derived: M-011 không sở hữu UI, nên "dòng thiếu hiện trên UI" của PLAN được thoả bằng hợp đồng dữ liệu này]
- AC-5 (Must, unhappy — dangling ref): Given một dòng mang `scenario_id` không tồn tại trong tập scenario đang có, when build, then dòng đó bị hạ xuống `status=MISSING` với `reason=dangling_scenario_ref` và `coverage_pct` giảm tương ứng — không được giữ COVERED. [derived: chặn coverage giả khi scenario bị xoá hoặc đổi tên]
- AC-6 (Must, boundary — determinism + dedupe): Given cùng SiteModel, when build hai lần (kể cả khi nguồn trả item theo thứ tự khác), then `json.dumps` hai matrix bằng nhau từng byte; edge trùng bộ ba `(from_page, element_id, to_url)` gộp thành một dòng và `duplicate_targets_dropped` báo đúng số bị gộp. (nguồn: PLAN §2 P2 "tái sinh diff = 0" áp cho `coverage.json`)

## In Scope

- Sinh `CoverageMatrix` từ SiteModel đã release của M-010: 4 loại target (`edge`, `field_rule`, `flow_rule`, `api_op`), một dòng mỗi target.
- Ba trạng thái COVERED/PARTIAL/MISSING cùng `reason` đóng: `element_missing`, `dangling_scenario_ref`, `no_case`, `unbound_only`.
- `coverage_pct`, `missing()`, `duplicate_targets_dropped`, thứ tự dòng ổn định theo `(kind, item_id)`.
- Serialize/deserialize `coverage.json` (round-trip không đổi bytes) để orchestrator ghi và bước tái sinh đọc lại.

## Out of Scope

- Bất kỳ màn hình/bảng hiển thị coverage nào — thuộc M-007; F-036 chỉ giao dữ liệu.
- Sinh scenario/case/script (F-037..F-039) — F-036 chỉ *đọc* tham chiếu scenario/case để gán trạng thái.
- Crawl, page inventory, capture API và flow graph (M-010) — matrix không tự phát hiện target.
- Ngưỡng chất lượng coverage tối thiểu (chặn release khi < X%) — chưa có quyết định; hiện chỉ đo và báo.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Generator (in-process) | writer | Tạo `CoverageMatrix` và ghi `coverage.json` dưới artifact root của project. |
| Orchestrator / `TestArchitect` | caller | Gọi build sau khi M-010 giao SiteModel; không sửa trực tiếp rows. |
| Operator/QA | reader | Đọc matrix, `missing()`, `coverage_pct` qua artifact JSON / `Repository`. |
| SiteModel store (M-010) | reader-only input | Generator chỉ đọc item; không ghi ngược vào SiteModel. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `CoverageTarget` | `kind` ∈ {edge, field_rule, flow_rule, api_op}, `item_id`, `requirement_ref`, `flow_id` (nullable). |
| `CoverageRow` | `row_key` = `(kind, item_id)`, `status` ∈ {COVERED,PARTIAL,MISSING}, `scenario_id`/`case_id` (nullable), `reason` (nullable). |
| `CoverageMatrix` | `rows: list[CoverageRow]`, `coverage_pct: float`, `duplicate_targets_dropped: int`; `missing()` là hàm dẫn xuất. |
| `CoverageStatus` | Enum đóng 3 giá trị; không có trạng thái "SKIPPED" hay "UNKNOWN". |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Tập target chỉ dẫn xuất từ item SiteModel; generator không tự thêm mục tiêu và không nhận HTML thô (ADR-003). | target set | PLAN §2 P2; `AGENTS.md` ADR-003 |
| BR-2 | Trạng thái chỉ tính từ tham chiếu thật đang tồn tại; ref treo ⇒ MISSING với `reason`, không nâng thành COVERED. | status | PLAN §2 P2 F-036 "dòng thiếu"; AC-5 |
| BR-3 | `row_key = (kind, item_id)` là UNIQUE trong matrix; trùng bị gộp và đếm vào `duplicate_targets_dropped`. | dedupe | PLAN §2 P2 "tái sinh diff = 0" |
| BR-4 | Dòng sắp theo `(kind, item_id)`, `coverage_pct` tính từ rows, `total == 0` ⇒ 0.0 — không bao giờ 100 khi không có target. | determinism | AC-3, AC-6 |
| BR-5 | Matrix là hợp đồng dữ liệu (JSON); màn hình hiển thị dòng thiếu thuộc M-007, không thuộc M-011. | boundary | PLAN §2 P2 "dòng thiếu hiện trên UI" + Q-04 |

## Testing Strategy

Oracle: `services/agent-orchestrator/tests/test/test_generator_coverage.py` (pytest, fixture SiteModel 10 flow dựng trong test, không mạng, không LLM).

| AC | Test |
|---|---|
| AC-1 | `test_every_edge_field_rule_and_api_op_gets_exactly_one_row` |
| AC-2 | `test_edge_with_missing_element_still_yields_a_missing_row` (negative control) |
| AC-3 | `test_coverage_percentage_matches_rows_and_empty_set_is_zero` |
| AC-4 | `test_missing_rows_are_listable_and_json_serialisable` |
| AC-5 | `test_dangling_scenario_ref_demotes_a_row_to_missing` (negative control) |
| AC-6 | `test_two_runs_are_byte_identical_and_duplicate_edges_collapse` |

Cổng: `python -m pytest services/agent-orchestrator/tests/test/test_generator_coverage.py -q` (exit 0, 0 skipped). Cổng module `services/agent-orchestrator/tests/test/test_generator_module_gate.py` đọc `coverage_pct` của chính fixture 10 flow để chứng minh gate "test 10 flow → bảng đủ" của PLAN §2 P2.
