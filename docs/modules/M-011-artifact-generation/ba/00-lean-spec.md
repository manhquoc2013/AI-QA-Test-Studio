---
module: M-011
stage: engineering-business-analyst
output: lean
verdict: Pass
source: reports/s-1468b6e3801b-c75424ccd80b/KE-HOACH-trien-khai-P1-P5-va-dang-ky-SDLC.md §2 P2; TRI-1796789118460-1881; docs/MODULE_PLAN.md §1.1
features: F-036, F-037, F-038, F-039, F-040
---
# Lean Spec — M-011 Artifact Generation

Mục tiêu (PLAN §2 P2): "SiteModel + tài liệu → coverage matrix, scenario Gherkin, case JSON, script chạy thật, test API."
Điều kiện ra nguyên văn: "10 flow → ≥50 case; bind ≥95%; tái sinh diff = 0; 0 case thiếu assertion; **0 `pytest.skip`** cho case BOUND."

## Scope & Non-Goals
**Scope:** F-036 coverage matrix (`app/generator/coverage.py`); F-037 scenario Gherkin (`app/generator/scenario.py`); F-038 case JSON + schema (`app/generator/case.py`, `app/schemas/test_artifact.py`); F-039 script codegen v2 (`app/browser/pom_codegen.py`, `app/generator/script.py`); F-040 API test + truy vết (`app/generator/api_test.py`). Đầu vào duy nhất: SiteModel đã release của M-010 (bảng `site_models`/`pages`/`elements`/`flows`/`flow_edges`/`api_ops`).
**Non-goals:** mọi màn hình của M-011 (module không sở hữu UI — "dòng thiếu hiện trên UI" được thoả bằng hợp đồng dữ liệu, màn hình thuộc M-007); crawl/capture/page inventory (M-010); chạy suite + self-healing + evidence v2 (M-013); data contract/persona/lease (M-012); hook extension (M-014); prompt LLM mới ngoài seam `TestArchitect` đã có.

## Actors & Flows
- **Generator** (in-process, không UI): 5 tầng sinh artifact từ SiteModel; thuần hàm, không gọi mạng, không gọi LLM.
- **`TestArchitect`** (`app/agents/test_architect.py:51`): seam gọi generator khi sinh case từ chat/tài liệu; LLM chỉ qua `AgentRuntime` và sau `SecretMasker`.
- **Operator/QA**: đọc artifact, coverage JSON và bind report qua đường đọc của `Repository`.
- **SiteModel store (M-010)**: nguồn đọc duy nhất; generator không nhận HTML thô (ADR-003).

**Main:** SiteModel (10 flow) → matrix (mỗi edge/field-rule/flow-rule/api_op một dòng trạng thái) → scenario `.feature` có `@trace`/`@data` → case JSON (≥1 assertion, `requirement_ref`) → script Python BOUND (0 `pytest.skip`) + test API httpx → tái sinh cùng input cho diff 0 byte → bind report + trace index.
**Alternate:** flow thiếu element ⇒ dòng `MISSING` (`element_missing`), scenario bị từ chối thay vì sinh step mồ côi; flow ra < 5 case ⇒ dòng `coverage_shortfall`, không sinh bù.
**Error:** case 0 assertion ⇒ `CaseRejected` (không thay bằng skip); BOUND cần skip ⇒ `UnboundCaseError`; edge không có kết quả quan sát được ⇒ `UnverifiableEdge`; `api_op` thiếu schema ⇒ `schema_unavailable` (chỉ assert status); ref treo ⇒ `dangling_ref`, loại khỏi tử số bind.

## Acceptance Index (F-036..F-040)
| Feature | Đường sửa | AC ids (priority; unhappy edge) | Cổng đo | Negative control |
|---|---|---|---|---|
| F-036 | `services/agent-orchestrator/app/generator/coverage.py` | AC-1..AC-6 (Must; missing-input, empty-boundary, dangling-ref) | `python -m pytest services/agent-orchestrator/tests/test/test_generator_coverage.py -q` | edge trỏ element không tồn tại vẫn có dòng `MISSING`, không bị bỏ |
| F-037 | `services/agent-orchestrator/app/generator/scenario.py` | AC-7..AC-12 (Must; malformed, orphan-step, unverifiable-edge) | `python -m pytest services/agent-orchestrator/tests/test/test_generator_scenario.py -q` | scenario thiếu `@trace` bị lint loại, không ghi file |
| F-038 | `services/agent-orchestrator/app/generator/case.py`, `services/agent-orchestrator/app/schemas/test_artifact.py` | AC-13..AC-19 (Must; zero-assertion, duplicate, schema) | `python -m pytest services/agent-orchestrator/tests/test/test_generator_case_schema.py -q` | case 0 assertion bị `CaseRejected`, không được sinh bù bằng skip |
| F-039 | `services/agent-orchestrator/app/browser/pom_codegen.py`, `services/agent-orchestrator/app/generator/script.py` | AC-20..AC-25 (Must; unbound, mutated-expectation, determinism) | `python -m pytest services/agent-orchestrator/tests/test/test_generator_script.py -q` | sửa kỳ vọng ⇒ test sinh ra FAIL, không skip/pass |
| F-040 | `services/agent-orchestrator/app/generator/api_test.py` | AC-26..AC-30 (Must; no-schema, dangling-ref, secret-leak) | `python -m pytest services/agent-orchestrator/tests/test/test_generator_api_test.py -q` trên mock API | token bắt được không xuất hiện raw trong artifact |

Criterion text chỉ sống trong `## Acceptance Criteria` của từng `feature-brief.md`; `AC-n` đánh một lần cho cả module (F-036 → AC-1..6 … F-040 → AC-26..30). Cổng hợp nhất của module: `services/agent-orchestrator/tests/test/test_generator_module_gate.py` — 10 flow ⇒ ≥50 case (≥5/flow), bind ≥95%, tái sinh diff 0 byte, 0 case thiếu assertion, 0 `pytest.skip` cho case BOUND, 100% case có `requirement_ref`.

## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | Target/đầu vào của mọi artifact chỉ đến từ item SiteModel; generator không tự đặt mục tiêu và không nhận HTML/DOM thô (ADR-003). | PLAN §2 P2; `AGENTS.md` ADR-003 |
| BR-2 | Mọi artifact mang `requirement_ref` trỏ về `item_id` SiteModel; không trace được ⇒ không sinh. | PLAN §2 P2 F-040 "100% case có `requirement_ref`" |
| BR-3 | Sinh là hàm thuần: cùng input ⇒ cùng bytes (không timestamp, không random, không phụ thuộc thứ tự dict); tái sinh ⇒ diff 0 byte. | PLAN §2 P2 "tái sinh diff = 0"; `app/browser/pom_codegen.py:1-6` |
| BR-4 | Case 0 assertion bị loại tại cổng; `pytest.skip` chỉ được tồn tại ở case UNBOUND, không bao giờ ở BOUND. | PLAN §2 P2 negative control; `app/browser/pom_codegen.py:134` |
| BR-5 | `SecretMasker` chạy trước mọi lời gọi LLM và trước khi ghi artifact; giá trị bí mật chỉ nằm lại dưới placeholder `[REDACTED_*]` hoặc tham chiếu env. | KB-006; ADR-006 |
| BR-6 | Thay đổi schema (nếu có) đi qua bậc `PRAGMA user_version` trong `app/storage/migrations.py`: một transaction `BEGIN IMMEDIATE` + bump mỗi bước, không `CREATE TABLE IF NOT EXISTS`. | `app/storage/migrations.py:1-20,88-120` |

## Non-Functional Requirements
| ID | Quality characteristic | Measurable target | Source |
|---|---|---|---|
| NFR-1 | Reproducibility | 2 lần sinh cùng input: 0 byte khác biệt trên cả 5 loại artifact; `sha256` bằng nhau. | PLAN §2 P2 "tái sinh diff = 0" |
| NFR-2 | Quality density | 0 case thiếu assertion; 0 `pytest.skip` trên case BOUND; 10 flow ⇒ ≥50 case, mỗi flow ≥5. | PLAN §2 P2 điều kiện ra |
| NFR-3 | Traceability | 100% case có `requirement_ref`; trace index trả `case_id → item_id` trong 1 truy vấn. | PLAN §2 P2 F-040 |
| NFR-4 | Security | 0 secret raw trong artifact/DB/evidence; evidence ghi dưới `~/.ai-qa-test-studio/evidence/` (D-12). | KB-006; D-12 |
| NFR-5 | Compatibility | `generate_page_object` byte-identical sau F-039; case UNBOUND giữ đúng 1 `pytest.skip`; `sop_models` chỉ mở rộng additive. | `tests/test_pom_codegen.py::test_test_file_compiles_and_skips_unbound`; `app/schemas/sop_models.py` |

## Constraints & Data/Permission Boundaries
- Một người dùng cục bộ, không auth (Q-04): không có role/màn hình đăng nhập; quyền duy nhất là tiến trình cục bộ ghi DB qua single-writer queue của `Repository`.
- M-011 không sở hữu UI: "dòng thiếu hiện trên UI" tồn tại dưới dạng `matrix.missing()` + bind report JSON, màn hình là việc của M-007.
- Ghi DB chỉ qua `Repository` (M-009 BR-1); đọc SiteModel chỉ qua store M-010, không đụng bảng bằng SQL rời.
- Không sửa mã M-009/M-010 ngoài hai seam được cấp: `app/agents/test_architect.py`, `app/browser/pom_codegen.py`, và bậc migration.

## Open Decisions
- **Lưu artifact: bảng DB hay tệp JSON?** Mặc định: tệp JSON dưới artifact root của project + `payload_json` của bảng `test_cases` sẵn có; bảng mới chỉ khi designer chứng minh cần truy vấn, và khi đó là bước kế tiếp của ladder. Owner: engineering-solution-designer.
- **Định nghĩa "bind ≥95%" chính xác:** mặc định `bound_cases / total_cases`, BOUND = có script sinh + ≥1 assert + locator resolve được về element; case API là BOUND khi test `api_op` sinh ra và pass trên mock API. Owner: engineering-solution-designer (+ QA).
- **Khoá định danh/tái sinh:** mặc định `case_key = sha256(canonical_json(site_hash, flow_id, step_signature, expected))`, UNIQUE, tái sinh là upsert theo khoá này. Owner: engineering-solution-designer.
- **Dòng thiếu phủ đến consumer không có UI bằng cách nào:** mặc định đọc qua `CoverageMatrix.missing()` + file `coverage.json` cạnh artifact; route đọc (nếu cần) do thiết kế chốt, màn hình thuộc M-007. Owner: engineering-solution-designer (+ M-007 owner).
