---
module-id: M-011
module-name: "Artifact Generation"
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-23T00:00:00Z
depends-on: [M-032]
features: [F-107]
sources: [feature-brief.md (F-107), TRI-1797929801218-4563.json, ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.3/§4.6, phu-luc-P9-dang-ky-module-feature.md §2/§4/§7, F-036/F-037/F-038/F-040 feature-briefs, M-032/F-109 feature-brief]
---

# Lean Spec — M-011/F-107 Coverage Oracle Constrained Generation

## Scope & Non-goals
- In scope: sinh nhóm case có ràng buộc độ phủ cho từng target SiteModel qua đường additive F-107-owned trong `app/generator/`: `flow_rule` = happy + N negative + boundary + exception; `field_rule` ≥2 (hợp lệ + không hợp lệ/biên); `api_op` = ≥1 2xx + ≥1 lỗi (AC-31..AC-33).
- In scope: kiểm chứng bằng `coverage.py` (`build_coverage_matrix`) làm oracle và xuất hợp đồng gap `MISSING` deterministic, sắp ưu tiên `flow_rule` > `field_rule` > `api_op` cho M-035/F-114 (AC-34, AC-37).
- Non-goals: sửa logic coverage F-036; vòng lặp Orchestrator sinh batch bù (M-035/F-114, M-004/F-117); thư viện assertion/codegen assert (M-032/F-109); thực thi runner/self-healing (M-012/M-013); UI hiển thị (M-007/M-020); schema/migration/API route mới.
- Non-goals: sửa cú pháp Gherkin, thêm Then vào `generate_scenarios`, thêm test vào `ApiTestSet.cases` — mọi tương tác với hàm cũ phải giữ output byte-identical (AC-36).

## Actors & Flows
- Actors: constrained generator (in-process writer); `coverage.py` oracle (read-only); Orchestrator/`TestArchitect` (caller); M-035/F-114 (read-only consumer của gap JSON); M-032/F-109 (dependency contract `Assertion`); Operator/QA (reader artifact).
- Main: đọc SiteModel M-010 → với mỗi target sinh đủ nhóm case ràng buộc (mang `requirement_ref` = `item_id`, ≥1 assertion, nhãn nhóm đóng, `case_key` tất định) → chạy `build_coverage_matrix(site_model, scenarios, cases)` → xuất gap JSON các dòng chưa `COVERED` → bàn giao M-035.
- Alternate: SiteModel rỗng/không có target ⇒ bộ case rỗng, gap rỗng, không lỗi; target đã phủ đủ ⇒ không có trong gap; nguồn trả item theo thứ tự khác ⇒ cùng bytes.
- Error: vượt giới hạn `coverage.py` (`MAX_CASES`, `MAX_API_OPS`, `MAX_ROWS`) ⇒ `GenerationLimitExceeded` typed, 0 artifact dở dang; target kind ngoài tập đóng ⇒ từ chối typed; output giữ thuần tất định, không network/LLM/clock/random.

## Acceptance Index
| Feature | Criteria | Unhappy-path taxonomy |
|---|---|---|
| F-107 Coverage Oracle Constrained Generation | AC-31..AC-37 (Must) | AC-34 negative control (gap oracle, empty model); AC-35 determinism + limit overflow + unknown kind; AC-36 regression compat pinned outputs; AC-37 gap handoff ordering/empty/round-trip |

## Business Rules & NFRs
- BR-1: Target chỉ lấy từ SiteModel qua `coverage.py` (`_targets`/`target_ids`), không tự thêm target ngoài matrix. Nguồn: phụ lục P9 §2; F-036 BR-1.
- BR-2: Nhóm tối thiểu theo kind target: `flow_rule` = happy + N negative (sai/thiếu/lặp) + boundary (min/max/±1) + exception (timeout/lỗi hệ thống/mất mạng); `field_rule` ≥2 (hợp lệ + không hợp lệ/biên) cho cả required/pattern/maxlength/options; `api_op` = ≥1 2xx + ≥1 lỗi (4xx/5xx/validation). Nguồn: báo cáo §4.3.
- BR-3: `N negative` mặc định = 3 (một case cho sai, thiếu, lặp), tham số hoá; [CẦN BỔ SUNG: giá trị N chính thức và tên tham số cấu hình]. Nguồn: báo cáo §4.3 "N negative (dữ liệu sai/thiếu/lặp)"; giả định BA.
- BR-4: Mọi case sinh mang `requirement_ref` = `item_id` target, ≥1 assertion, nhãn nhóm thuộc tập đóng; không sinh case 0 assertion. Nguồn: báo cáo §4.3; F-038 AC-13.
- BR-5: `coverage.py` là oracle duy nhất; gap = dòng chưa `COVERED` sau matrix; thứ tự handoff `flow_rule` > `field_rule` > `api_op` rồi `item_id`, JSON round-trip được. Nguồn: báo cáo §4.3, §4.6; phụ lục P9 §2.
- BR-6: Hàm cũ giữ hành vi: `generate_scenarios` (AC-7, tổng Then = số edge) và `generate_api_tests` (AC-26, 1 test/api_op) byte-identical, test pin cũ xanh không sửa test. Nguồn: F-037 AC-7; F-040 AC-26; phụ lục P9 §4.
- BR-7: Dữ liệu bắt được có secret phải che qua `canonical.redact`/SecretMasker; không raw HTML (ADR-003); không copy mã `knowledges/` (D-10). Nguồn: AGENTS.md KB-006/ADR-003/ADR-006; F-040 AC-30.
- NFR-1 Determinism (quality characteristic: reproducibility; target đo được): 2 lần sinh cùng SiteModel + cùng tham số ⇒ `diff_bytes == 0` on case set và gap JSON, 0 lệnh clock/random, bất biến với thứ tự nguồn. Nguồn: F-037 AC-12; F-038 AC-18.
- NFR-2 Compatibility (backward): 0 byte diff trên output `generate_scenarios`/`generate_api_tests`/case set cũ; 0 test pin phải sửa; 0 migration/DDL. Nguồn: F-037 AC-7; F-040 AC-26; phụ lục P9 §2.
- NFR-3 Performance/limits (bounded resource): số case/target không vượt `MAX_CASES=5000`, `MAX_API_OPS=500`, `MAX_ROWS=50000` của `coverage.py`; vượt ⇒ typed error, 0 output dở dang. Nguồn: `coverage.py:38-41`, `case.py:28`, `api_test.py:27`.
- NFR-4 Security (offline/validation, confidentiality): 0 network/LLM/DB call trong đường sinh; 0 secret literal chưa che xuất hiện trong output; input có secret vẫn qua redact. Nguồn: AGENTS.md KB-006/ADR-006; F-040 AC-30.
- NFR-5 Quality gates: `python -m pytest` (cwd `services/agent-orchestrator`, đúng file test mới), `python -m ruff check app tests`, `python scripts/check_layers.py` exit 0. Nguồn: AGENTS.md; phụ lục P9 §5.

## Constraints & Data/Permission Boundaries
- Edit-target chính (P9 §2): `services/agent-orchestrator/app/generator/coverage.py`, `app/generator/scenario.py` + hàm/mô-đun additive F-107-owned trong cùng package; không chạm `test_artifact.py` (seam M-032/F-109), `migrations.py` (M-002/F-106), `api_test.py`/`case.py` ngoài việc đọc.
- Dependency M-032/F-109 chưa land: dùng hợp đồng `Assertion(kind,target,expected)` và 5 kind hiện có (`visible`, `text`, `url`, `status`, `schema`) cho tới khi F-109 land; mọi lời gọi LLM trên toàn hệ vẫn qua `SecretMasker`.
- Input read-only: SiteModel (M-010) và matrix từ `coverage.py`; output chỉ là case set + gap JSON dưới artifact root; gap JSON thuộc hợp đồng đọc cho M-035/F-114, F-107 không tự sinh batch bù.
- Generator thuần in-process: không DB/route/UI; không biết `WS_EVENT_NAMES`; không phụ thuộc thời gian/random; UI coverage/badge thuộc M-007/M-020.

## Open Decisions
- OD-1: Tên hàm/mô-đun đường sinh ràng buộc và schema gap JSON (BA đề xuất thêm hàm additive trong `coverage.py`/`scenario.py` hoặc `app/generator/constrained.py`) — owner engineering-solution-designer.
- OD-2: Cách biểu diễn nhãn nhóm (tag Gherkin `@kind:` vs field `test_data["group"]` vs dataclass) phải giữ output cũ byte-identical — owner engineering-solution-designer.
- OD-3: Giá trị N negative chính thức và tham số cấu hình (BA đề xuất mặc định 3: sai/thiếu/lặp, tham số hoá) — owner product owner/report author; `[CẦN BỔ SUNG]` trong brief.
- OD-4: Cách mã hoá dữ liệu boundary (min/max/±1) và exception (timeout/lỗi hệ thống/mất mạng) thuần tất định khi SiteModel chưa có trường mô tả — owner engineering-solution-designer.
- OD-5: Ghi gap JSON ra artifact root (tên file/schema_version) hay trả trong bộ nhớ cho orchestrator truyền sang M-035 — owner engineering-solution-designer, thống nhất với M-035/F-114.
