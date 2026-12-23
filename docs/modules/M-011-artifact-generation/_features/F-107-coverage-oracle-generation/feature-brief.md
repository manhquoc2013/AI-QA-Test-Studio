---
id: F-107
name: "Coverage Oracle Constrained Generation"
slug: coverage-oracle-generation
module-id: M-011
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:01:27Z"
last-updated: "2026-12-23T09:00:00Z"
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/generator/coverage.py
  - services/agent-orchestrator/app/generator/scenario.py
  - services/agent-orchestrator/app/generator/__init__.py
  - services/agent-orchestrator/app/schemas/test_artifact.py
---

# Feature: Coverage Oracle Constrained Generation

## Description

Ràng buộc bộ sinh artifact của M-011 bằng một coverage oracle dựng trên `app/generator/coverage.py`: mỗi `edge` phải có ≥1 case happy; mỗi `flow_rule` phải có đủ bốn nhóm case happy / negative / boundary / exception; mỗi `field_rule` (required/pattern/maxlength/options) phải có ≥2 case gồm hợp lệ và không hợp lệ/biên; mỗi `api_op` phải có ≥1 case 2xx và ≥1 case lỗi (4xx/5xx/validation). Sau mỗi batch sinh, oracle đối chiếu scenario/case đã sinh với danh sách requirement addressable (`coverage.target_ids`) và phân loại từng requirement thành `SATISFIED`, `SHORTFALL` (thiếu nhóm, kèm tên nhóm) hoặc `MISSING` (không có case nào), rồi xuất gap list deterministic cạnh `coverage.json` cho M-035/F-114 dùng làm đầu vào sinh batch bù. F-107 chỉ đo và ràng buộc việc sinh; F-107 không tự sinh batch bù.

## Business Intent

Mục tiêu "harness tự học/tự tối ưu" chỉ đóng được vòng nếu "thiếu phủ" là dữ liệu máy đọc được. Sinh đủ nhiều case happy cho một flow vẫn có thể chưa từng thử dữ liệu sai, giá trị biên hay một lần timeout, nên coverage 100% hiện tại có thể chỉ là phủ đường hạnh phúc. Biến quy tắc "đủ nhóm" thành coverage oracle đo được giúp pipeline biết chính xác nhóm nào còn thiếu trên từng requirement, tránh sinh trùng và làm đầu vào tin cậy cho batch bù của M-035/F-114.

## Flow Summary

Nhận SiteModel + (các) batch scenario/case đã sinh → lấy danh sách requirement addressable duy nhất từ `coverage.py` (`edge`, `flow_rule`, `field_rule`, `api_op`) → phân loại từng scenario/case vào nhóm happy / negative / boundary / exception theo nhãn nhóm ổn định do bộ sinh gắn → so với ngưỡng tối thiểu của loại requirement → trả `QuotaReport` với trạng thái `SATISFIED` / `SHORTFALL` / `MISSING`, số quan sát theo nhóm, nhóm thiếu và lý do → ghi gap list JSON deterministic cạnh `coverage.json` (không đổi schema `coverage_matrix/1`) → xuất `MISSING`/`SHORTFALL` cho M-035/F-114. Bộ sinh gắn nhãn nhóm khi sinh scenario/case; giữ nguyên đầu ra mặc định của `generate_scenarios(flow, model)` (AC-7) và `generate_api_tests(api_ops)` (AC-26); tái sinh cùng input cho 0 byte diff.

## Acceptance Criteria

- AC-31 (Must — oracle): Given một SiteModel có các requirement addressable thuộc `edge`, `flow_rule`, `field_rule`, `api_op` và tập artifact đã sinh cho nó, when coverage oracle chạy, then nó trả một quota report có đúng một entry cho mỗi `item_id` trong `coverage.target_ids(site_model)` (không thừa, không thiếu, gồm cả `edge`, mỗi `requirement_ref` resolve được về SiteModel), mỗi entry ghi loại requirement, ngưỡng tối thiểu theo loại (`edge` = `{happy: 1}`), số đã quan sát theo từng nhóm happy/negative/boundary/exception và trạng thái `SATISFIED` / `SHORTFALL` / `MISSING`; đủ ngưỡng ⇒ `SATISFIED`, thiếu bất kỳ nhóm nào ⇒ `SHORTFALL` kèm đúng tên nhóm thiếu, không có case nào ⇒ `MISSING`. (nguồn: report §4.3 "Quy tắc sinh đầy đủ nhóm test (ràng buộc cho TestArchitect, dùng `coverage.py` làm oracle)"; phụ lục P9 §2 F-107 "dùng `coverage.py` làm oracle; xuất `MISSING` cho M-035")
- AC-32 (Must — flow_rule): Given một `flow_rule` với các edge và phần tử của flow, when chuỗi sinh có ràng buộc chạy, then flow đó có ≥1 case happy (đi hết các edge của flow), ≥1 case negative (dữ liệu sai/thiếu/lặp; [CẦN BỔ SUNG: số negative case N cho mỗi flow_rule]), ≥1 case boundary (min/max/±1 suy từ ràng buộc `required`/`pattern`/`maxlength`/`options`/`input_type` của phần tử trong flow; [CẦN BỔ SUNG: định nghĩa boundary cho flow_rule khi flow không có ràng buộc nào]) và ≥1 case exception (timeout, lỗi hệ thống, mất mạng); mọi case mang `requirement_ref` đúng bằng tên `flow_rule`, có ≥1 assertion, scenario sinh ra qua `lint()` không có lỗi, và chạy lại cùng SiteModel cho 0 byte diff. (nguồn: report §4.3 "Mỗi `flow_rule`: ≥1 happy case + N negative (dữ liệu sai/thiếu/lặp) + boundary (min/max/±1) + exception (timeout, lỗi hệ thống, mất mạng).")
- AC-33 (Must — field_rule): Given một `field_rule` của phần tử với constraint thuộc {required, pattern, maxlength, options}, when chuỗi sinh có ràng buộc chạy, then requirement đó có ≥2 case với `requirement_ref` bằng field_rule id: ≥1 case hợp lệ (dữ liệu thỏa constraint) và ≥1 case không hợp lệ hoặc biên sát ngưỡng (required ⇒ rỗng/thiếu; pattern ⇒ chuỗi không khớp; maxlength ⇒ độ dài `maxlength+1` hoặc `maxlength`; options ⇒ giá trị ngoài danh sách); mỗi case có ≥1 assertion và không chứa `pytest.skip`. (nguồn: report §4.3 "Mỗi `field_rule` (required/pattern/maxlength/options): ≥2 case (hợp lệ + không hợp lệ/biên).")
- AC-34 (Must — api_op): Given một `api_op` có `method`, `path_template`, `statuses` và schema (nếu có), when chuỗi sinh có ràng buộc chạy cho SiteModel, then trên artifact set của site có ≥1 case happy mang `requirement_ref` bằng api item id và kỳ vọng status 2xx, cùng ≥1 case lỗi mang cùng `requirement_ref` với kỳ vọng 4xx/5xx hoặc validation error; mỗi case có assertion và không chứa `pytest.skip`; đầu ra mặc định của F-040 (`generate_api_tests` đúng 1 test/api_op, AC-26) không đổi. (nguồn: report §4.3 "Mỗi `api_op`: ≥1 case status 2xx + ≥1 case lỗi (4xx/5xx/validation).")
- AC-35 (Must — kiểm chứng sau batch + xuất MISSING): Given tập artifact sau một batch sinh, when oracle chạy sau batch (dựa trên `build_coverage_matrix`), then mọi requirement `MISSING` trong coverage matrix hoặc thiếu nhóm theo quota được xuất thành gap list JSON deterministic cạnh `coverage.json` (mỗi entry: `kind`, `item_id`, `requirement_ref`, `missing_groups`, `reason`; tên file/schema tại Open Decisions của lean spec); input đủ ngưỡng ⇒ gap list rỗng và mọi requirement `SATISFIED`; negative control (cố ý bỏ một nhóm) ⇒ gap list chỉ đúng requirement + nhóm bị thiếu; `coverage.json` giữ nguyên schema `coverage_matrix/1` và round-trip của F-036. (nguồn: report §4.3 "Kiểm chứng độ phủ: sau mỗi batch, chạy `build_coverage_matrix` — nếu còn `MISSING`, Orchestrator tự sinh batch bù (đóng vòng với mục tiêu 6)."; phụ lục P9 §2 "xuất `MISSING` cho M-035")
- AC-36 (Must — tương thích & bất biến): Given toàn bộ test hiện có của M-011 và fixture 10 flow, when thay đổi F-107 land, then các bất biến đã released vẫn giữ: `generate_scenarios(flow, model)` mặc định vẫn cho tổng số bước `Then` bằng số edge của flow (AC-7/AC-12); `coverage_matrix/1` không đổi; `generate_all` vẫn cho 10 flow ≥50 case và ≥5 case/flow (AC-17), bind ratio ≥0.95 (AC-29), 0 case thiếu assertion, 0 skip trên case BOUND (AC-13), 100% `requirement_ref` resolve được (AC-16), tái sinh 0 byte diff (AC-18/NFR-1); `generate_api_tests` mặc định vẫn đúng 1 test/api_op (AC-26); không module nào trong `app/generator` tham chiếu `app.agents`, `AgentRuntime`, `exec(`, `eval(`, `subprocess` (S4). (nguồn: [derived: phụ lục P9 §4 xếp F-107 sau M-032/F-109 và tách file khỏi `case/script/api_test/canonical` để không phá hợp đồng đã released])
- AC-37 (Must — thiếu bằng chứng & biên rỗng): Given một SiteModel thiếu bằng chứng để sinh một nhóm bắt buộc (ví dụ flow không có ràng buộc biên nào để suy boundary, hoặc `api_op` không có schema), when chuỗi sinh + oracle chạy, then oracle vẫn báo `SHORTFALL`/`MISSING` kèm lý do (không tự coi là đạt), bộ sinh không bịa dữ liệu và không ném lỗi không typed; SiteModel không có requirement addressable nào ⇒ quota report rỗng, 0 gap, `coverage_pct = 0.0000`. (nguồn: [derived: M-011 AC-5 empty-boundary + BR-2 "không trace được ⇒ không sinh", và quy tắc "không bịa dữ liệu" của M-011])

## In Scope

- `app/generator/coverage.py`: quota rule theo loại requirement (`edge`, `flow_rule`, `field_rule`, `api_op`), phân loại scenario/case theo nhóm happy/negative/boundary/exception, `QuotaReport` (`SATISFIED`/`SHORTFALL`/`MISSING`), gap list JSON deterministic cạnh `coverage.json` (không đổi schema `coverage_matrix/1`).
- `app/generator/scenario.py`: sinh thêm nhóm scenario/case happy/negative/boundary/exception theo ràng buộc và gắn nhãn nhóm ổn định; giữ mặc định `generate_scenarios(flow, model)` tương thích AC-7.
- Ràng buộc sinh cho `api_op`: ≥1 case 2xx + ≥1 case lỗi trên artifact set của site (không sửa `api_test.py` — M-032/F-109).
- Xuất `MISSING`/`SHORTFALL` (gap list) cho M-035/F-114.

## Out of Scope

- Tự sinh batch bù / Orchestrator tự gọi lại theo gap — M-035/F-114 (`coverage-gap-synthesis`).
- Assertion library mới, mở rộng `AssertionKind`, `app/schemas/test_artifact.py` — M-032/F-109.
- Sửa `app/generator/{case,script,api_test,canonical}.py` — M-032/F-109 (phụ lục P9 §4); cần chạm thì qua design + seam claim.
- Chạy suite, self-healing, evidence — M-013; dữ liệu/persona — M-012; UI — M-007/M-020.
- Thay đổi capture/SiteModel — M-010; heuristic chất lượng test/self-learning khác — M-035/F-115, F-116.
- Gọi LLM trên đường sinh: giữ LLM-free (D5).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Generator (in-process) | writer | Sinh scenario/case theo nhóm + ghi artifact dưới artifact root. |
| Coverage oracle (`coverage.py`) | service | Đọc SiteModel + artifact set; chỉ đọc, không sửa artifact. |
| Orchestrator / M-035 F-114 | caller | Đọc gap list (`MISSING`/`SHORTFALL`) để lập batch bù; F-107 không tự gọi lại. |
| Operator/QA | reader | Chạy pytest, đọc quota report/gap list; không sửa file sinh. |
| SiteModel store (M-010) | reader-only input | Nguồn duy nhất cho requirement addressable. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `QuotaRule` | Ngưỡng tối thiểu theo loại requirement: `edge` → happy 1; `flow_rule` → happy 1, negative N, boundary 1, exception 1; `field_rule` → 2 (1 hợp lệ + 1 không hợp lệ/biên); `api_op` → 2 (1 status 2xx + 1 lỗi 4xx/5xx/validation). |
| `QuotaEntry` | `kind`, `item_id`, `requirement_ref`, `required`, `observed` (theo 4 nhóm), `status` ∈ {`SATISFIED`, `SHORTFALL`, `MISSING`}, `missing_groups`, `reason`. |
| `QuotaReport` | `entries` sắp theo `item_id` (deterministic), `satisfied_pct`, `shortfalls`, `missing`. |
| `GapEntry` / gap list JSON | `kind`, `item_id`, `requirement_ref`, `missing_groups`, `reason`; xuất cạnh `coverage.json`, không đổi `coverage_matrix/1`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Mỗi requirement addressable trong `coverage.target_ids(site_model)` có đúng một entry trong `QuotaReport`; id lạ hoặc `requirement_ref` không resolve được không được tính là đạt. | oracle | phụ lục P9 §2 "dùng `coverage.py` làm oracle"; AC-31 |
| BR-2 | Ngưỡng tối thiểu theo loại: `edge` happy ≥1; `flow_rule` happy ≥1, negative ≥N (mặc định N ≥1), boundary ≥1, exception ≥1; `field_rule` ≥2 (≥1 hợp lệ + ≥1 không hợp lệ/biên); `api_op` ≥1 2xx + ≥1 lỗi. | quota | report §4.3; AC-32..AC-34 |
| BR-3 | Case được phân nhóm bằng nhãn nhóm ổn định do bộ sinh gắn; case thiếu nhãn không được tính cho nhóm nào (không đoán). | classification | [derived: đo lường tất định, M-011 NFR-1] |
| BR-4 | Oracle chỉ đọc và xuất gap; không sửa artifact, không tự sinh batch bù — việc sinh bù thuộc M-035/F-114. | boundary | report §4.3; phụ lục P9 §2 |
| BR-5 | Không đổi hợp đồng đã released: `coverage_matrix/1` giữ nguyên schema/keys + round-trip; `generate_scenarios(flow, model)` mặc định giữ tổng `Then` = số edge (AC-7); `generate_api_tests` mặc định 1 test/api_op (AC-26); tái sinh 0 byte diff. | compatibility | phụ lục P9 §4; M-011 AC-7, AC-26, NFR-1 |
| BR-6 | Không phát `pytest.skip` trên case nhóm quota; SiteModel thiếu bằng chứng ⇒ ghi `SHORTFALL`/`MISSING` kèm lý do, không bịa dữ liệu. | quality | M-011 BR-4; AC-13, AC-37 |
| BR-7 | Gap list là JSON deterministic (không timestamp), sắp theo `kind`/`item_id`, ghi qua `canonical.write_if_changed`; không đổi `coverage.json`. | output | M-011 BR-3; NFR-1 |

## Testing Strategy

Oracle đề xuất (QA chốt danh sách cuối): `services/agent-orchestrator/tests/test/test_generator_oracle_quota.py` (mới) cho AC-31..AC-37; hồi quy chạy lại `test_generator_coverage.py`, `test_generator_scenario.py`, `test_generator_case_schema.py`, `test_generator_script.py`, `test_generator_api_test.py`, `test_generator_module_gate.py`; cổng: `python -m pytest` các file trên (cwd `services/agent-orchestrator`), `python -m ruff check app tests`, `python scripts/check_layers.py`; mọi AC không cần UI/Rust.
