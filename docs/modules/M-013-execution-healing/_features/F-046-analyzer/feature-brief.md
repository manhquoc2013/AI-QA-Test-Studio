---
id: F-046
name: Failure Analyzer
slug: analyzer
module-id: M-013
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:43Z
last-updated: 2026-12-09T10:21:01Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/analyzer.py
  - services/agent-orchestrator/tests/test/test_f046_analyzer.py
---
# Feature: Failure Analyzer

## Description

`Analyzer` đọc kết quả một lượt chạy đã có bằng chứng và trả lời đúng một câu hỏi: lỗi này thuộc về
sản phẩm hay thuộc về locator của bài test? Mỗi lỗi nhận đúng một nhãn trong tập đóng `{product,
locator}`, kèm `step_index`, `error_kind`, `reason` ngắn và `evidence_refs[]` trỏ tới các entry có
thật trong evidence bundle (đường dẫn tồn tại, `sha256` khớp). Analyzer không tự sửa gì: nhãn
`locator` là đầu vào cho `RunnerHealer` (F-045) để đề xuất patch, còn nhãn `product` giữ nguyên
`verdict=FAIL` và không sinh bản ghi `healing_patches` nào. Không có bằng chứng thì Analyzer trả lỗi
typed chứ không đoán nhãn.

## Business Intent

Một báo cáo đỏ chỉ có giá trị khi nó nói đúng bên nào sai. Nếu healer đi "sửa" một lỗi sản phẩm thì
bộ test mất giá trị làm cổng chất lượng; nếu analyzer gán nhầm lỗi locator thành lỗi sản phẩm thì kỹ
sư đi tìm bug ở nơi không có bug. Feature này tách hai loại lỗi bằng bằng chứng thay vì bằng cảm
nhận, để mỗi đồng hồ sửa lỗi được tiêu đúng chỗ và để cổng nghiệm thu dựa trên dữ kiện.

## Flow Summary

Main: nhận danh sách case `FAIL`/`HEALED` của một lượt chạy → với mỗi case, mở bundle theo Q-07 →
chọn tín hiệu (loại exception, DOM/accessibility snapshot tại bước lỗi, ảnh chụp, log đã lọc) → áp
luật phân nhãn của M-013 (F-046) → xuất `label ∈ {product, locator}` + `evidence_refs[]` + `reason`.

Alternate: lỗi vừa có tín hiệu locator vừa có tín hiệu sản phẩm ⇒ ưu tiên tín hiệu locator chỉ khi
locator không resolve được trong snapshot; ngược lại (phần tử tồn tại, assertion sai) ⇒ `product`.

Error: bundle thiếu hoặc `sha256` lệch ⇒ trả lỗi typed `insufficient_evidence`, **không** phát nhãn;
case `INDETERMINATE`/`UNKNOWN` (verdict F-053) ⇒ không phân nhãn, giữ nguyên verdict.

## Acceptance Criteria

- AC-47 (Must): Given bộ 20 lỗi đã dán nhãn chuẩn (fixture của M-013), when `Analyzer` phân tích,
  then mỗi lỗi nhận đúng một nhãn trong tập đóng `{product, locator}` và khớp kỳ vọng 20/20. Nguồn:
  plan §2 P4 F-046 "Phân nhãn lỗi sản phẩm vs locator" + cổng "bộ 20 lỗi gán nhãn".
- AC-48 (Must): Given mỗi nhãn đã phát, when đọc kết quả, then có `evidence_refs[]` trỏ tới entry có
  thật trong bundle (file tồn tại và `sha256` khớp), kèm `step_index`, `error_kind`, `reason`; thiếu
  bằng chứng ⇒ trả lỗi typed `insufficient_evidence` thay vì phát nhãn [derived: nguồn yêu cầu "kèm
  bằng chứng"; cách xử lý khi không có bằng chứng do BA chốt]. Nguồn: plan §2 P4 F-046 "kèm bằng
  chứng".
- AC-49 (Must): Given một lỗi nhãn `locator`, when xuất kết quả, then kết quả đủ dữ kiện để F-045
  thử heal (`step_index`, `old_selector`, `error_kind`) và Analyzer không ghi file nguồn nào. Nguồn:
  plan §2 P4 F-046; điều kiện ra P4 (heal chỉ sau approval).
- AC-50 (Must): Given một lỗi nhãn `product`, when kết thúc phân tích, then `verdict=FAIL` được giữ
  nguyên, không có đề xuất patch và không có dòng `healing_patches` cho case đó. Nguồn: plan §2 P4
  F-046 "không 'chữa' lỗi sản phẩm" + negative control P4.

## In Scope

- `services/agent-orchestrator/app/agents/analyzer.py` (mới): luật phân nhãn, xuất kết quả typed.
- Đọc bundle qua `app/evidence/store.py` (`list_evidence`) và đọc `execution_runs`/`test_cases`.
- `services/agent-orchestrator/tests/test_analyzer.py` (mới) + bộ 20 lỗi đã dán nhãn.

## Out of Scope

- Heal và ghi `healing_patches` (F-045); định dạng bundle v2 và báo cáo HTML (F-047).
- Nhãn thứ ba cho lỗi hạ tầng/môi trường — lỗi đó đi theo verdict `BLOCKED`/`INDETERMINATE` của F-053.
- Gọi LLM để phân nhãn (Analyzer chạy bằng luật, tất định); UI hiển thị nhãn.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Kỹ sư QA (người dùng) | owner | Đọc nhãn và lý do để quyết định sửa sản phẩm hay sửa test |
| `Analyzer` (agent) | read | Chỉ đọc bundle + DB; **không** ghi file nguồn, không tạo patch |
| `RunnerHealer` (agent) | consume | Nhận kết quả `locator` làm đầu vào heal (F-045) |

## Entities

| Thực thể | Khoá | Trường quyết định |
|---|---|---|
| `execution_runs` | `id` | `verdict`, `exit_code`, `evidence_dir` |
| `test_cases` | `id` | `last_run_status`, `steps_json` (locator từng bước) |
| entry trong `manifest.json` | `path` | `kind`, `sha256` (nguồn của `evidence_refs`) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-15 | Mỗi nhãn phải kèm tham chiếu bằng chứng tồn tại trong bundle; không bằng chứng ⇒ `insufficient_evidence`, không đoán | AC-48 | plan §2 P4 F-046 "kèm bằng chứng" |
| BR-14 | Lỗi sản phẩm không bao giờ bị healer "chữa" thành xanh | AC-50 | plan §2 P4 negative control; spec §5 |
| BR-16 | Bundle phải đủ để mở offline (manifest `sha256` khớp file) trước khi Analyzer đọc | AC-48 | plan §2 P4 F-047 + điều kiện ra P4 |
| BR-5 | Exit code không phải sự thật của sản phẩm; chỉ counts/verdict của F-053 quyết định | AC-47 | M-008 BR-5; spec §11 |

## Testing Strategy

`tests/test_analyzer.py`: bộ 20 ca lỗi (10 sản phẩm, 10 locator) đi qua Analyzer, so nhãn 20/20; mỗi
kết quả phải resolve được `evidence_refs` và `sha256`; ca bundle thiếu file trả `insufficient_evidence`;
ca `product` không sinh patch; ca `locator` đủ trường cho F-045. Đo thêm tính tất định: cùng input,
hai lần chạy cho cùng nhãn.
