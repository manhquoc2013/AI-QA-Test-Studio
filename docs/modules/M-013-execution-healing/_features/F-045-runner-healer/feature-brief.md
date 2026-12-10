---
id: F-045
name: Runner Healer
slug: runner-healer
module-id: M-013
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:43Z
last-updated: 2026-12-09T10:21:00Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/runner_healer.py
  - services/agent-orchestrator/tests/test/test_f045_runner_healer.py
---
# Feature: Runner Healer

## Description

`RunnerHealer` là agent nối vòng chạy thật của M-013: nó gọi `qa-runner-mcp` cho từng case của một
campaign, đọc `exit_code`, log đã lọc và accessibility snapshot của lượt chạy, rồi chỉ can thiệp khi
lỗi thuộc nhóm locator/timeout. Mỗi case chạy xong sinh đúng một dòng `execution_runs` mang
`campaign_id`, `build_sha` và `verdict` do máy tính (F-052/F-053), không có dòng nào được tạo mà
không có lần chạy thật. Khi một heal đạt ngưỡng tin cậy `0.85`, healer ghi một bản ghi
`healing_patches` với `approval_status='PENDING_APPROVAL'`; file test/POM **không** bị sửa trong
lượt chạy — con người duyệt patch ở bước sau. Healer không bao giờ "chữa" một lỗi sản phẩm.

## Business Intent

Người QA cần một câu trả lời có thể bảo vệ: "bản build này, với đúng tập case này, có đạt không?".
Hiện tại runner, thợ sửa và kho bằng chứng là ba mảnh rời, chưa ai nối chúng thành một lượt chạy có
kết luận. Feature này biến "chạy 50 case" từ một việc thủ công thành một lượt chạy có bằng chứng,
có giới hạn retry rõ ràng, và có đường duyệt patch tách khỏi đường chạy — nhờ vậy một sửa lỗi tự
động không thể lặng lẽ đổi mã nguồn của khách hàng.

## Flow Summary

Main: chọn campaign (F-052) → với mỗi case, `run_tests` qua `qa-runner-mcp` (timeout + kill cây tiến
trình do runner bảo đảm) → đọc `exit_code`, log lọc, ảnh chụp; ghi `execution_runs` kèm `build_sha`
và `verdict` → nếu lỗi thuộc nhóm locator/timeout, xin locator thay thế và chấm confidence → ghi
manifest bằng chứng (F-047).

Alternate: confidence `>= 0.65` và `< 0.85` ⇒ chạy tiếp phần còn lại của flow với locator đã heal và
đánh dấu case `HEALED`, **không** tạo patch; confidence `>= 0.85` ⇒ thêm một dòng `healing_patches`
`PENDING_APPROVAL` chứa unified diff.

Error: retry vượt giới hạn của một bước ⇒ case `FAIL`, không heal thêm; lỗi assertion sản phẩm ⇒
không heal, không patch, `verdict=FAIL`; runner timeout ⇒ `verdict=INDETERMINATE`; `run_tests` trả
lỗi typed ⇒ case ghi `verdict=UNKNOWN` kèm lý do, lượt chạy đi tiếp case kế.

## Acceptance Criteria

- AC-42 (Must): Given một campaign gồm 50 case gắn với fixture site (45 case `python -c` không phát
  count block, 5 case lỗi assertion), when `RunnerHealer` chạy suite qua `qa-runner-mcp`, then cả 50 case
  có dòng `execution_runs` thật (`exit_code`, `duration_ms`, `evidence_dir`, manifest khớp `sha256`);
  45 case không có count block ghi `verdict='UNKNOWN'` (BR-5 — không PASS nào suy từ exit code) và 5 case
  lỗi ghi `verdict='FAIL'`; không case nào bị bỏ qua hay ghi khống. Nguồn: plan §2 P4 F-045 "Chạy 50
  case" + điều kiện ra "50 case chạy thật"; BR-5 (SCR-1, 2026-12-09).
- AC-43 (Must): Given một bước bị lỗi locator/timeout, when healer thử lại, then số lần thử mỗi bước
  không vượt `max_attempts` (mặc định 2 lần retry, cấu hình được); vượt ngưỡng ⇒ case `FAIL` và
  không có vòng lặp vô hạn [derived: plan chỉ nói "retry có giới hạn"; con số mặc định 2 do BA chọn].
  Nguồn: plan §2 P4 F-045 "retry có giới hạn".
- AC-44 (Must): Given heal đạt confidence `>= 0.85`, when healer kết thúc bước, then có đúng một dòng
  `healing_patches` với `approval_status='PENDING_APPROVAL'`, và file test/POM giữ nguyên từng byte
  (so hash trước/sau) — không đường nào tự áp patch. Nguồn: plan §2 P4 F-045 "patch chỉ
  `PENDING_APPROVAL`"; spec §11 GĐ3; `self_healing.py:PERSIST_DIFF_THRESHOLD`.
- AC-45 (Must): Given confidence `< 0.85`, when healer xử lý, then `0.65 <= c < 0.85` ⇒ case `HEALED`
  và không có dòng `healing_patches`; `c < 0.65` ⇒ không heal, `verdict=FAIL`. Nguồn: spec §11 GĐ3;
  `self_healing.py:RUN_LOOP_THRESHOLD`.
- AC-46 (Must): Given case lỗi vì assertion nghiệp vụ (lỗi sản phẩm, không phải locator/timeout),
  when healer chạy, then không heal, không tạo `healing_patches`, `verdict=FAIL` — lỗi sản phẩm không
  bị "chữa" thành xanh. Nguồn: plan §2 P4 negative control (dòng "lỗi sản phẩm **không** bị healer
  'chữa' thành xanh").

## In Scope

- `services/agent-orchestrator/app/agents/runner_healer.py` (mới): vòng chạy suite, đọc kết quả
  runner, gọi `app/browser/self_healing.py` cho nhóm lỗi locator, ghi `execution_runs`/`healing_patches`.
- `services/agent-orchestrator/app/browser/self_healing.py`: tái dùng ngưỡng `0.65`/`0.85` đã có,
  không đổi hợp đồng `build_patch`.
- `services/agent-orchestrator/app/evidence/store.py`: ghi manifest cho mỗi case (định dạng v2 do F-047).
- `services/agent-orchestrator/tests/test_runner_healer.py` (mới), fixture site của `tests/browser/`.

## Out of Scope

- Áp patch vào mã nguồn sau khi duyệt — M-013 chỉ tạo `PENDING_APPROVAL`; bước duyệt/áp là thao tác
  người dùng trên UI (M-007 sở hữu bề mặt UI).
- Heal lỗi sản phẩm, heal lỗi môi trường/hạ tầng.
- Phân nhãn lỗi (F-046), định dạng evidence v2 và Optimizer (F-047), bảng `campaigns` + luật verdict
  (F-052/F-053), mọi bề mặt UI.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Kỹ sư QA (người dùng) | owner | Chạy campaign; duyệt patch `PENDING_APPROVAL` ở bước sau (ngoài feature) |
| `RunnerHealer` (agent) | write | Ghi `execution_runs` + `healing_patches`; **không** ghi file test/POM |
| `qa-runner-mcp` | execute | Spawn tiến trình, trả `exit_code`, `duration_ms`, `evidence_dir` |
| Model/LLM | propose | Đề xuất locator thay thế; không quyết verdict |

## Entities

| Thực thể | Khoá | Trường quyết định |
|---|---|---|
| `execution_runs` | `id` | `campaign_id`, `build_sha`, `verdict`, `exit_code`, `duration_ms`, `evidence_dir` |
| `healing_patches` | `id` | `run_id`, `case_id`, `confidence`, `old_selector`, `new_selector`, `unified_diff`, `approval_status` |
| `test_cases` | `id` | `last_run_status` (cập nhật sau mỗi case) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-12 | Lượt nghiệm thu chỉ đạt khi 50 case chạy thật; không dòng `execution_runs` nào không có lần chạy thật | AC-42 | plan §2 P4 điều kiện ra |
| BR-13 | Patch chỉ sinh khi confidence `>= 0.85` và luôn `PENDING_APPROVAL`; lượt chạy không sửa file test/POM | AC-43, AC-44 | plan §2 P4 F-045; spec §11 GĐ3; §4.1 |
| BR-14 | Lỗi sản phẩm không bao giờ bị healer "chữa" thành xanh; healer chỉ chạm lỗi locator/timeout | AC-46 | plan §2 P4 negative control; spec §5 |
| BR-3 | PASS chỉ tái dùng khi cùng `build_sha` và `case_set_hash`; build NULL/unresolved ⇒ không tái dùng PASS | AC-42 | M-008 BR-3; spec §11 GĐ3 |
| BR-5 | Không verdict nào suy từ `exit_code` khi thiếu count block: `passed`/`failed` NULL **luôn** ⇒ `UNKNOWN`; PASS chỉ khi `passed>0 ∧ failed=0 ∧ exit_code=0` | AC-42, AC-45 | M-008 BR-5; spec §11; SCR-1 |

## Testing Strategy

`tests/test_runner_healer.py` (pytest, tmp SQLite WAL + fixture site): lượt 50 case chạy thật đếm
đúng 50 dòng `execution_runs`; locator hỏng có retry rồi `HEALED`; locator hỏng với confidence cao tạo
`healing_patches` `PENDING_APPROVAL` và hash file không đổi; assertion sản phẩm không tạo patch;
`max_attempts` chặn vòng lặp. Negative control bắt buộc: lỗi sản phẩm phải ra `FAIL`, và một lần
chạy không được phép sinh patch khi confidence dưới `0.85`.
