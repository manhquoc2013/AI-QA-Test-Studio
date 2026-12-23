---
module: M-011
feature: F-107
stage: engineering-business-analyst
output: lean
source: docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md §2, §3, §4, §7; ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.3
features: F-107
---

# Lean Spec — F-107 Coverage Oracle Constrained Generation (M-011, slug coverage-oracle-generation)

## Scope & Non-Goals

Scope: quy tắc sinh đủ nhóm test ràng buộc bộ sinh M-011, đo bằng `coverage.py` làm oracle — `edge` (≥1 happy), `flow_rule` (≥1 happy + N negative + boundary + exception), `field_rule` (≥2 case: hợp lệ + không hợp lệ/biên), `api_op` (≥1 2xx + ≥1 lỗi); mọi `item_id` của `coverage.target_ids` (gồm cả `edge`) đều có entry trong report; `QuotaReport` (`SATISFIED`/`SHORTFALL`/`MISSING`); gap list JSON deterministic cạnh `coverage.json`; xuất `MISSING`/`SHORTFALL` cho M-035/F-114. Edit-target: `app/generator/coverage.py`, `app/generator/scenario.py` (+ module mới trong `app/generator/` nếu designer cần).
Non-goals: tự sinh batch bù/Orchestrator tự gọi lại (M-035/F-114); assertion library, `app/schemas/test_artifact.py`, `app/generator/{case,script,api_test,canonical}.py` (M-032/F-109); chạy suite/self-healing/evidence (M-013); data/persona (M-012); UI (M-007/M-020); capture/SiteModel (M-010); LLM trên đường sinh (D5); heuristic chất lượng test (M-035/F-115–116).

## Actors & Flows

Actors: Generator in-process (writer artifact), coverage oracle `coverage.py` (read-only), Orchestrator/M-035 F-114 (caller đọc gap list), Operator/QA (reader), SiteModel store M-010 (reader-only input); single local user, không auth (Q-04).
Main: SiteModel → `coverage.target_ids` (`edge`/`flow_rule`/`field_rule`/`api_op`) → bộ sinh gắn nhãn nhóm happy/negative/boundary/exception cho scenario/case → oracle đếm theo nhóm so ngưỡng từng loại → `QuotaReport` → ghi gap list JSON cạnh `coverage.json` → M-035/F-114 đọc `MISSING`/`SHORTFALL` để sinh batch bù.
Alternate: requirement đủ ngưỡng ⇒ entry `SATISFIED`, không vào gap list; SiteModel không có requirement addressable ⇒ report rỗng, 0 gap; chạy lại cùng input ⇒ report + gap list 0 byte diff.
Error: thiếu nhóm ⇒ `SHORTFALL` kèm `missing_groups` + `reason`, không tự coi là đạt; không có case ⇒ `MISSING`; SiteModel thiếu bằng chứng (flow không có ràng buộc biên, `api_op` không schema) ⇒ vẫn `SHORTFALL`/`MISSING` kèm lý do, không bịa dữ liệu, không lỗi untyped; case 0 assertion ⇒ `CaseRejected` (không thay bằng skip); vượt `MAX_CASES`/`MAX_ROWS` ⇒ lỗi giới hạn sẵn có, không ghi artifact dở dang.

## Acceptance Index

F-107 Coverage Oracle Constrained Generation — AC-31 (Must, main/oracle-coverage; unresolved-ref), AC-32 (Must, flow-rule groups; unhappy: missing-input, boundary, explicit-negative), AC-33 (Must, field-rule; unhappy: boundary/constraint-violation), AC-34 (Must, api-op; unhappy: error-status/validation), AC-35 (Must, oracle-after-batch + gap export; unhappy: missing-group negative control), AC-36 (Must, compatibility/regression/determinism), AC-37 (Must, unhappy: missing-evidence/empty-boundary).

## Cross-feature Business Rules

BR-1: Mỗi requirement addressable trong `coverage.target_ids(site_model)` có đúng một entry trong `QuotaReport`; id lạ hoặc `requirement_ref` không resolve được không được tính là đạt. Source P9 §2 "dùng `coverage.py` làm oracle"; AC-31.
BR-2: Ngưỡng tối thiểu theo loại: `edge` happy ≥1; `flow_rule` happy ≥1, negative ≥N (mặc định N ≥1), boundary ≥1, exception ≥1; `field_rule` ≥2 (≥1 hợp lệ + ≥1 không hợp lệ/biên); `api_op` ≥1 2xx + ≥1 lỗi 4xx/5xx/validation. Source report §4.3; AC-31..AC-34.
BR-3: Case phân nhóm bằng nhãn nhóm ổn định do bộ sinh gắn; case thiếu nhãn không được tính cho nhóm nào (không đoán). Source [derived: đo lường tất định, NFR-1].
BR-4: Oracle chỉ đọc và xuất gap; không sửa artifact, không tự sinh batch bù — sinh bù thuộc M-035/F-114. Source report §4.3; P9 §2.
BR-5: Không đổi hợp đồng đã released: `coverage_matrix/1` giữ nguyên schema/keys + round-trip; `generate_scenarios(flow, model)` mặc định giữ tổng `Then` = số edge (AC-7); `generate_api_tests` mặc định 1 test/api_op (AC-26); tái sinh 0 byte diff. Source P9 §4; M-011 AC-7, AC-26, NFR-1.
BR-6: Không phát `pytest.skip` trên case nhóm quota; thiếu bằng chứng ⇒ ghi `SHORTFALL`/`MISSING` kèm lý do, không bịa dữ liệu. Source M-011 BR-4; AC-13, AC-37.
BR-7: Gap list là JSON deterministic (không timestamp), sắp theo `kind`/`item_id`, ghi qua `canonical.write_if_changed`; tên file + schema tại Open Decisions. Source M-011 BR-3; NFR-1.

## NFRs

NFR-1 Reproducibility: 2 lần sinh cùng SiteModel ⇒ `QuotaReport` + gap list + artifact 0 byte khác biệt, thứ tự entry ổn định. Source M-011 NFR-1; AC-32, AC-36.
NFR-2 Compatibility: 0 test đã released của M-011 đỏ (gồm `test_generator_module_gate.py`: ≥50 case/10 flow, ≥5/flow, bind ≥0.95, 0 skip BOUND, 100% `requirement_ref`); `app/generator` không tham chiếu `app.agents`/`AgentRuntime`/`exec(`/`eval(`/`subprocess`. Source M-011 NFR-2, NFR-5; `test_generator_module_gate.py`; AC-36.
NFR-3 Quality density: 0 case nhóm quota thiếu assertion; 0 `pytest.skip`; mọi gap entry có `reason` không rỗng. Source M-011 NFR-2; AC-33, AC-34, AC-37.
NFR-4 Traceability: 100% entry/gap có `requirement_ref` resolve được về `coverage.target_ids`; 0 id lạ trong report. Source M-011 NFR-3; AC-31.

## Constraints & Data/Permission Boundaries

- Chỉ ghi: `app/generator/coverage.py`, `app/generator/scenario.py`, module mới trong `app/generator/` nếu designer cần, file test mới; **không** sửa `app/generator/{case,script,api_test,canonical}.py` và `app/schemas/test_artifact.py` (M-032/F-109, P9 §4); `app/generator/__init__.py` (`generate_all`) là điểm chạm chung — chỉ nối tiếp additive, giữ chữ ký/đầu ra cũ.
- F-107 phụ thuộc M-032/F-109 land trước (P9 §3) nhưng `_state.md` đang `depends-on: []` — owner software-project-manager.
- Đầu vào chỉ từ SiteModel M-010 đã release; không HTML/DOM thô (ADR-003); không gọi LLM trên đường sinh (D5); không secret trong artifact.
- Single local user, không auth/RBAC (Q-04); D-10: không copy mã `knowledges/`; không sửa `docs/intel/**`, `_state.md`.
- BA stage chỉ ghi tài liệu trong feature folder + feature brief của F-107.

## Open Decisions

- Số negative case N cho mỗi `flow_rule`: [CẦN BỔ SUNG: số negative case N cho mỗi flow_rule] — mặc định N ≥1, phủ các lớp dữ liệu sai/thiếu/lặp có bằng chứng trên phần tử của flow; owner business-analyst.
- Định nghĩa boundary cho `flow_rule` khi flow không có ràng buộc số/độ dài: [CẦN BỔ SUNG: định nghĩa boundary cho flow_rule khi flow không có ràng buộc nào] — mặc định lấy biên từ `field_rule` của flow khi có, không có bằng chứng ⇒ `SHORTFALL` lý do `no_boundary_evidence`; owner business-analyst.
- Tên file + schema của gap artifact xuất cho M-035/F-114: [CẦN BỔ SUNG: tên file và schema của gap artifact xuất cho M-035/F-114] — mặc định `coverage_gaps.json` cạnh `coverage.json`, schema `coverage_gaps/1`, không đổi `coverage_matrix/1`; owner engineering-solution-designer (+ M-035 owner).
- Cách gắn nhãn nhóm và cách sinh case `api_op` lỗi từ file F-107 sở hữu mà không đổi `api_test.py`/`test_artifact.py`: mặc định tag nhóm trên scenario + module mới trong `app/generator/`; owner engineering-solution-designer.
- Đã chốt ở rework QA wave 1 (assumption AC-31): AC-31 giữ nghĩa rộng — entry cho mọi `item_id` trong `coverage.target_ids(site_model)`, gồm cả `edge` (quota `{happy: 1}`); không thu hẹp về 3 loại QuotaRule vì câu chữ AC-31, design D2 và oracle QA đều dùng tập target_ids đầy đủ; owner business-analyst.
