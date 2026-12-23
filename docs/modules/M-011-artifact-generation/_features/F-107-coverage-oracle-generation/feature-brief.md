---
id: F-107
name: "Coverage Oracle Constrained Generation"
slug: coverage-oracle-generation
module-id: M-011
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:01:27Z"
last-updated: "2026-12-23T00:00:00Z"
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/generator/coverage.py
  - services/agent-orchestrator/app/generator/scenario.py
---

# Feature: Coverage Oracle Constrained Generation

## Description

Tầng sinh artifact có ràng buộc độ phủ cho M-011: dùng `coverage.py` (`build_coverage_matrix`, các dòng `COVERED`/`PARTIAL`/`MISSING`) làm oracle để sinh đủ nhóm test cho từng target của SiteModel thay vì chỉ đường đi chính. Với mỗi `flow_rule` sinh ≥1 happy, N negative (dữ liệu sai/thiếu/lặp), ≥1 boundary (min/max/±1) và ≥1 exception (timeout, lỗi hệ thống, mất mạng); với mỗi `field_rule` (required/pattern/maxlength/options) sinh ≥2 case (hợp lệ + không hợp lệ/biên); với mỗi `api_op` sinh ≥1 case status 2xx và ≥1 case lỗi (4xx/5xx/validation). Mọi case mang `requirement_ref` trỏ đúng `item_id` của target, ≥1 assertion (theo thư viện của M-032/F-109 khi land, trước đó theo 5 kind hiện có) và `case_key` tất định; bước kiểm chứng chạy lại `build_coverage_matrix` sau khi sinh và xuất danh sách gap `MISSING` dạng JSON tất định cho M-035/F-114 đóng vòng bù case. Các hàm sinh cũ (F-037 `generate_scenarios`, F-040 `generate_api_tests`) giữ nguyên bytes.

## Business Intent

QA cần bộ test đầy đủ happy/unhappy/biên/ngoại lệ cho mỗi yêu cầu thay vì chỉ đường đi chính; coverage matrix đã biết chỗ thiếu nhưng chưa có gì sinh bù tương ứng, và M-035 cần một hợp đồng `MISSING` ổn định, có thứ tự ưu tiên để biết chính xác cần bù gì mà không phá vỡ output đã pin của M-011.

## Flow Summary

Luồng chính: đọc SiteModel của M-010 → sinh nhóm case có ràng buộc theo từng target (`flow_rule`: happy + negative + boundary + exception; `field_rule`: cặp hợp lệ + không hợp lệ/biên; `api_op`: 2xx + lỗi) qua đường F-107-owned, mỗi case mang `requirement_ref` = `item_id`, assertion và nhãn nhóm thuộc tập đóng → chạy `build_coverage_matrix(site_model, scenarios=..., cases=...)` làm oracle → xuất hợp đồng gap `MISSING` (sort theo ưu tiên `flow_rule` > `field_rule` > `api_op`) cho M-035/F-114. Luồng phụ: SiteModel rỗng/không có target ⇒ bộ case rỗng và gap rỗng, không lỗi; target đã phủ đủ ⇒ không xuất hiện trong gap; nguồn trả item thứ tự khác ⇒ cùng bytes. Luồng lỗi: vượt giới hạn `coverage.py` (`MAX_CASES`/`MAX_API_OPS`/`MAX_ROWS`) ⇒ `GenerationLimitExceeded` typed, không ghi artifact dở dang; target kind lạ ⇒ từ chối typed; mọi lời gọi giữ thuần tất định (không network/LLM/clock/random).

## Acceptance Criteria

- AC-31 (Must): Given một SiteModel có một flow target (`flow_rule`, `item_id` = tên flow) tồn tại trong `build_coverage_matrix`, when chạy sinh ràng buộc cho flow đó, then nhóm case sinh ra cho `flow_rule` có ≥1 case nhóm `happy`, ≥1 case nhóm `negative` (dữ liệu sai/thiếu/lặp), ≥1 case nhóm `boundary` (min/max/±1) và ≥1 case nhóm `exception` (timeout, lỗi hệ thống, mất mạng); mọi case có `requirement_ref` = `item_id` của flow, ≥1 assertion, nhãn nhóm thuộc tập đóng {happy, negative, boundary, exception} và `case_key` tất định. (nguồn: báo cáo §4.3 — "Mỗi `flow_rule`: ≥1 **happy case** + N **negative** (dữ liệu sai/thiếu/lặp) + **boundary** (min/max/±1) + **exception** (timeout, lỗi hệ thống, mất mạng).")
- AC-32 (Must): Given một phần tử có `field_rule` (`required`/`pattern`/`maxlength`/`options`) trong SiteModel (`item_id` theo `field_rule_ids`), when sinh ràng buộc cho target đó, then sinh ≥2 case: ≥1 case hợp lệ (giá trị thỏa ràng buộc) và ≥1 case không hợp lệ/biên (vi phạm ràng buộc hoặc tại biên min/max), mỗi case có `requirement_ref` = `item_id` của `field_rule` và ≥1 assertion; cả 4 loại ràng buộc đều có một cặp hợp lệ + không hợp lệ/biên. (nguồn: báo cáo §4.3 — "Mỗi `field_rule` (required/pattern/maxlength/options): ≥2 case (hợp lệ + không hợp lệ/biên).")
- AC-33 (Must): Given một `api_op` trong SiteModel (`item_id` = `METHOD path`), when sinh ràng buộc cho `api_op` đó, then có ≥1 case kỳ vọng status 2xx và ≥1 case lỗi (4xx/5xx/validation), mỗi case có `requirement_ref` = `item_id` của `api_op` và assertion status (và schema khi có `response_schema`); case 2xx và case lỗi là hai test tách biệt, không gộp chung một test. (nguồn: báo cáo §4.3 — "Mỗi `api_op`: ≥1 case status 2xx + ≥1 case lỗi (4xx/5xx/validation).")
- AC-34 (Must, unhappy — negative control): Given SiteModel và bộ case vừa sinh, when chạy bước kiểm chứng oracle bằng `build_coverage_matrix(site_model, scenarios=..., cases=...)` của `coverage.py`, then mọi target đã sinh đủ nhóm theo AC-31..AC-33 có dòng `COVERED`, mọi target chưa phủ giữ `MISSING` kèm `reason`, và đầu ra gap gồm đúng các dòng chưa `COVERED`; SiteModel không có target ⇒ bộ case rỗng, gap rỗng, không lỗi; negative control: xoá một case happy của một flow khỏi đầu vào oracle ⇒ dòng `flow_rule` của flow đó rời `COVERED` và xuất hiện trong gap. (nguồn: báo cáo §4.3 — "Kiểm chứng độ phủ: sau mỗi batch, chạy `build_coverage_matrix` — nếu còn `MISSING`, Orchestrator tự sinh batch bù"; phụ lục P9 §2 — "dùng `coverage.py` làm oracle; xuất `MISSING` cho M-035")
- AC-35 (Must, unhappy — determinism / limit overflow / unknown kind): Given hai lần sinh với cùng SiteModel và cùng tham số (kể cả khi nguồn trả edge/element/api_op theo thứ tự khác), when so kết quả, then danh sách case, `case_key`, thứ tự output và JSON gap giống nhau từng byte và không chứa timestamp/random; khi số case/target vượt giới hạn của `coverage.py` (`MAX_CASES`, `MAX_API_OPS`, `MAX_ROWS`), when sinh, then ném `GenerationLimitExceeded` typed và không ghi artifact dở dang; target kind ngoài tập đóng bị từ chối typed. [derived: PLAN §2 P2 "tái sinh diff = 0" áp cho generator M-011; giới hạn lấy từ `coverage.py`/`case.py`/`api_test.py` hiện có]
- AC-36 (Must — compatibility with pinned M-011 outputs): Given các test pin hiện có của M-011 (F-037 AC-7 `generate_scenarios` tổng số `Then` = số edge của flow; F-040 AC-26 `generate_api_tests` đúng 1 test cho mỗi `api_op`; F-038 AC-13/AC-18 case set và `case_key`), when F-107 land, then các hàm cũ không đổi hành vi và output byte-identical, test pin cũ vẫn xanh không sửa test; case happy/negative/boundary/exception và case lỗi `api_op` được phát qua đường do F-107 sở hữu (hàm/mô-đun additive trong `app/generator/coverage.py`/`scenario.py` hoặc file mới cùng package), không nhồi thêm `Then` vào `generate_scenarios` và không thêm test vào `ApiTestSet.cases` của `generate_api_tests`. [derived: tiêu chí pin AC-7/AC-26 đã release của M-011; phụ lục P9 §2 edit-target `coverage.py`/`scenario.py` và §4 cảnh báo M-032 vs F-107]
- AC-37 (Must — handoff M-035): Given tập gap sau kiểm chứng oracle, when xuất hợp đồng `MISSING` cho M-035, then JSON deterministic (sort key ổn định, không clock/random) liệt kê từng target chưa phủ với `kind`, `item_id`, `requirement_ref`, `reason`, sắp theo ưu tiên `flow_rule` > `field_rule` > `api_op` (trong cùng kind theo `item_id`), parse round-trip lại được, không chứa target đã `COVERED`; cùng input ⇒ cùng bytes. (nguồn: báo cáo §4.6 — "lấy `matrix.missing()` → Orchestrator tự sinh case bù theo ưu tiên `flow_rule` > `field_rule` > `api_op`, gắn `requirement_ref` để trace"; phụ lục P9 §2 — "xuất `MISSING` cho M-035")

## In Scope

- Sinh nhóm case có ràng buộc theo từng target của SiteModel qua đường additive do F-107 sở hữu trong `app/generator/`: `flow_rule` (happy + negative + boundary + exception), `field_rule` (≥2: hợp lệ + không hợp lệ/biên), `api_op` (2xx + lỗi).
- Kiểm chứng bằng `coverage.py` (`build_coverage_matrix`) làm oracle sau khi sinh; xác định target `COVERED`/còn thiếu.
- Xuất hợp đồng gap `MISSING` deterministic, sắp ưu tiên `flow_rule` > `field_rule` > `api_op`, cho M-035/F-114 đọc.
- Gắn `requirement_ref` = `item_id`, ≥1 assertion và nhãn nhóm thuộc tập đóng cho mọi case sinh ra.

## Out of Scope

- Sửa `build_coverage_matrix`/trạng thái coverage của F-036 — F-107 chỉ gọi `coverage.py` làm oracle.
- Vòng lặp Orchestrator tự sinh batch bù và việc tổng hợp case bù — M-035/F-114 (và M-004/F-117) sở hữu; F-107 chỉ giao gap.
- Thư viện assertion (`AssertionKind` mới, codegen assert) — M-032/F-109 sở hữu; F-107 chỉ tiêu thụ.
- Thực thi case, self-healing, chạy runner (M-012/M-013) và hiển thị coverage/UI (M-007/M-020).
- Thêm bảng/cột schema, migration, API route mới (M-002/F-106 sở hữu migrations).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Constrained generator (in-process, F-107) | writer | Sinh nhóm case có ràng buộc và hợp đồng gap JSON từ SiteModel; thuần tất định, không network/DB/LLM. |
| `coverage.py` (`build_coverage_matrix`) | reader-only oracle | Đọc SiteModel/case để chấm `COVERED`/`PARTIAL`/`MISSING`; F-107 không ghi ngược. |
| Orchestrator / `TestArchitect` | caller | Gọi sinh ràng buộc sau khi M-010 giao SiteModel; đọc gap để lên batch bù (qua M-035/F-114). |
| M-035 / F-114 Coverage-Gap Case Synthesis | read-only consumer | Đọc hợp đồng `MISSING` để sinh case bù theo ưu tiên. |
| M-032 / F-109 assertion library | dependency contract | Cung cấp `Assertion(kind,target,expected)` mở rộng; khi chưa land, F-107 dùng 5 kind hiện có. |
| Operator / QA | reader | Đọc bộ case và gap JSON qua artifact root. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `CoverageConstraintGroup` | Nhãn nhóm đóng cho case sinh ra: `happy`, `negative`, `boundary`, `exception` (flow_rule) và cặp `valid`/`invalid` (field_rule); `api_op` dùng `2xx`/`error`. |
| `ConstrainedCase` | `TestCaseArtifact` mở rộng ngữ nghĩa bởi nhãn nhóm; mang `requirement_ref` = `item_id` của target, `assertions` ≥1, `case_key` tất định. |
| `CoverageGap` | Target chưa phủ sau oracle: `kind` ∈ {flow_rule, field_rule, api_op}, `item_id`, `requirement_ref`, `reason`, thứ tự ưu tiên `flow_rule` > `field_rule` > `api_op` rồi `item_id`. |
| `ConstraintGenerationResult` | Bộ case sinh ra + gap list (và báo cáo shortfall nếu có); serialize deterministic. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Target sinh ràng buộc chỉ lấy từ SiteModel qua `coverage.py` (`_targets`/`target_ids`); không tự thêm target ngoài matrix. | target set | Phụ lục P9 §2; F-036 BR-1 |
| BR-2 | Nhóm tối thiểu theo kind: `flow_rule` = happy + N negative + boundary + exception; `field_rule` ≥2 (hợp lệ + không hợp lệ/biên); `api_op` = ≥1 2xx + ≥1 lỗi. | group minimums | Báo cáo §4.3 |
| BR-3 | `N negative` mặc định = 3 (một case cho mỗi lỗi dữ liệu: sai, thiếu, lặp), tham số hoá; [CẦN BỔ SUNG: giá trị N chính thức và tên tham số cấu hình]. | flow_rule negatives | Báo cáo §4.3 "N negative (dữ liệu sai/thiếu/lặp)"; giả định của BA |
| BR-4 | Mọi case sinh ra mang `requirement_ref` = `item_id` của target, ≥1 assertion, và nhãn nhóm thuộc tập đóng; không sinh case 0 assertion. | case contract | Báo cáo §4.3; F-038 AC-13 |
| BR-5 | `coverage.py` là oracle duy nhất: gap = dòng chưa `COVERED` sau khi chạy matrix với case sinh; thứ tự handoff `flow_rule` > `field_rule` > `api_op` rồi `item_id`. | oracle + handoff | Báo cáo §4.3, §4.6; Phụ lục P9 §2 |
| BR-6 | Tương thích ngược: `generate_scenarios` (AC-7) và `generate_api_tests` (AC-26) giữ output byte-identical; mọi năng lực mới là additive trong đường F-107-owned. | compatibility | F-037 AC-7; F-040 AC-26; Phụ lục P9 §4 |
| BR-7 | Thuần tất định, chạy offline (không network/LLM/clock/random); dữ liệu bắt được có secret được che qua `canonical.redact`/SecretMasker; không copy mã từ `knowledges/` (D-10). | boundary | AGENTS.md KB-006/ADR-003/ADR-006; F-040 AC-30 |

## Testing Strategy

Đề xuất cho QA wave 1 (QA chốt theo lane): oracle là test mới `services/agent-orchestrator/tests/test/test_generator_constrained.py` (pytest, SiteModel fixture dựng trong test, không mạng, không LLM), giữ nguyên các test pin hiện có của F-037/F-038/F-040.

| AC | Test dự kiến |
|---|---|
| AC-31 | `test_flow_rule_gets_happy_negative_boundary_exception_group` |
| AC-32 | `test_field_rule_gets_valid_and_invalid_boundary_pair` |
| AC-33 | `test_api_op_gets_2xx_and_error_case` |
| AC-34 | `test_coverage_oracle_marks_covered_and_lists_gaps` (negative control: drop a happy case) |
| AC-35 | `test_constrained_generation_is_deterministic_and_enforces_limits` |
| AC-36 | `test_legacy_generate_scenarios_and_api_tests_are_byte_identical` |
| AC-37 | `test_missing_gap_handoff_is_sorted_and_round_trips` |
