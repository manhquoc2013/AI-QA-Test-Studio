---
id: F-021
name: Dual-Loop Self-Healing (0.65 / 0.85)
slug: dual-loop-self-healing
module-id: M-006
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:11:08Z
last-updated: 2026-12-07T08:35:22Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/browser/self_healing.py
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/tests/test_self_healing.py
  - services/agent-orchestrator/tests/test_healing_patch_persistence.py
  - services/agent-orchestrator/tests/test/test_storage.py
---

# Feature: Dual-Loop Self-Healing (0.65 / 0.85)

## Description

Khi bước chạy test thất bại vì thay đổi giao diện/locator (`ElementNotFound`, `TimeoutError` khi wait/click/fill, `StrictModeViolation`), RunnerHealerAgent thu thập ngữ cảnh lỗi (Step Action + Expected + Old Locator + Compact A11y Tree + Screenshot), chấm điểm tin cậy `confidence ∈ [0,1]` cho locator ứng viên rồi quyết theo hai ngưỡng: `< 0.65` không tự sửa (case giữ `FAILED` + bằng chứng cho QA); `≥ 0.65` (LOOP 1 RUN RECOVERY) thử lại bước hiện tại với locator mới, case `HEALED`, không ghi đè file test, gắn cờ cảnh báo cho QA; `≥ 0.85` (LOOP 2 PERSIST DIFF) thêm unified diff cho file POM/Test Script lưu bảng `healing_patches` ở trạng thái `PENDING_APPROVAL` chờ người dùng Approve/Reject (hoặc auto-apply nếu cấu hình bật). Ứng viên phải khớp `role` + `accessible name` với kỳ vọng trước khi được tin (§7.2 — chống sửa nhầm nút Xóa thay vì Lưu). Đã giao: `app/browser/self_healing.py` + `tests/test_self_healing.py`. Còn giao: ghi/đọc `healing_patches` qua `repository.py`.

## Business Intent

Giảm chi phí bảo trì script khi UI đổi liên tục: lượt chạy tự vượt qua thay đổi nhỏ, và thay đổi đủ chắc chắn thì đề xuất sửa mã nguồn có người duyệt — không bao giờ tự đè file test mà không có kiểm soát. Đạt tiêu chí GĐ3: "đổi tên/attribute một locator trên trang mẫu: hệ thống tự phục hồi lượt chạy (`≥ 0.65`) và tạo diff sửa script (`≥ 0.85`) để duyệt áp dụng".

## Flow Summary

Main: test step fail (locator/timeout) → thu thập ngữ cảnh lỗi (action + expected + old locator + a11y compact + screenshot) → chấm `confidence` → `tier_for`: `< 0.65` REJECT (case `FAILED` + bằng chứng cho QA); `[0.65, 0.85)` RUN_LOOP_065 → thử lại bước hiện tại với locator mới trong phiên chạy, nếu bước và phần còn lại PASS → case `HEALED` + lưu bằng chứng + cờ cảnh báo QA, không ghi đè file, `build_patch` trả `None`; `≥ 0.85` PERSIST_DIFF_085 → chạy tiếp như Loop 1 ĐỒNG THỜI `unified_diff` cho file POM/test → `HealingPatch` `approval_status=PENDING_APPROVAL` → ghi bảng `healing_patches` (confidence, loop_tier, old/new selector, unified_diff) qua repository → người dùng duyệt Approve/Reject trên UI. Alternate: guard `role`+`name` không khớp → `HealingRejected`; auto-apply nếu cấu hình bật. Error: `confidence` ngoài `[0,1]` → `ValueError`; diff rỗng ở tier persist → `HealingRejected`; `confidence < 0.65` → `HealingRejected`.

## Acceptance Criteria

- AC-15 (Must): Given `confidence ∈ [0,1]`, when `tier_for` chạy, then `confidence < 0.65` → REJECT (không tự sửa, case giữ `FAILED` và xuất bằng chứng cho QA), `0.65 ≤ confidence < 0.85` → RUN_LOOP_065, `confidence ≥ 0.85` → PERSIST_DIFF_085; ngoài `[0,1]` → `ValueError`. Nguồn: §6.2.
- AC-16 (Must): Given tier RUN_LOOP_065, when chữa lỗi, then thử lại ngay bước hiện tại với locator ứng viên trong phiên chạy hiện tại; nếu bước và phần còn lại PASS → case `HEALED` + lưu bằng chứng, KHÔNG tự ghi đè file test vĩnh viễn, gắn cờ cảnh báo để QA kiểm tra; `build_patch` trả `None` (không persist patch). Nguồn: §6.2 Loop 1.
- AC-17 (Must): Given tier PERSIST_DIFF_085, when chữa lỗi, then chạy tiếp như Loop 1 ĐỒNG THỜI sinh unified diff cho file Page Object/Test Script với header `--- a/<path>` / `+++ b/<path>`, và patch có `approval_status=PENDING_APPROVAL` chờ Approve/Reject (auto-apply chỉ khi cấu hình bật); diff rỗng → từ chối. Nguồn: §6.2 Loop 2.
- AC-18 (Must): Given locator ứng viên khớp nhầm nút tương tự nhưng khác nghĩa (Xóa thay vì Lưu), when `build_patch` với `expected_role`+`expected_name`, then guard `role` + `accessible name` không khớp → `HealingRejected`, không có patch nào được sinh. Nguồn: §7.2 ("Self-Healing sửa sai selector" — "Yêu cầu đối chiếu `role` + `accessible name` + ngữ cảnh bước test").
- AC-19 (Must): Given patch ở tier PERSIST_DIFF_085, when lưu qua repository, then bản ghi `healing_patches` (bảng §4.1) gồm `run_id`, `case_id`, `confidence`, `loop_tier ∈ {RUN_LOOP_065, PERSIST_DIFF_085}`, `old_selector`, `new_selector`, `unified_diff`, `approval_status` mặc định `PENDING_APPROVAL` (∈ `PENDING_APPROVAL|APPLIED|REJECTED`); đọc lại được theo `run_id`/`case_id`/`approval_status`. Nguồn: §4.1, §6.2. [GAP: API repository hiện chưa có — wave dev giao tại `app/repository/repository.py` + `tests/test_healing_patch_persistence.py`]
- AC-20 (Must): Given `test_type` là tác vụ nhạy cảm, when chữa lỗi, then luôn yêu cầu duyệt trước khi áp dụng (không auto-apply). Nguồn: §7.2 ("luôn yêu cầu duyệt khi `test_type` là tác vụ nhạy cảm").
- AC-21 (Must): Given đổi tên/attribute một locator trên trang mẫu, when chạy lại, then hệ thống tự phục hồi lượt chạy (confidence `≥ 0.65`, case `HEALED`) và với confidence `≥ 0.85` tạo diff sửa script để duyệt áp dụng — đạt tiêu chí hoàn tất GĐ3. Nguồn: §11 GĐ3; MODULE_PLAN §3.

## In Scope

- Đã giao: `app/browser/self_healing.py` (`RUN_LOOP_THRESHOLD=0.65`, `PERSIST_DIFF_THRESHOLD=0.85`, `HealingTier`, `tier_for`, `selector_matches`, `unified_diff`, `build_patch`, `HealingPatch`) + `tests/test_self_healing.py`.
- GAP (wave dev): ghi/đọc `healing_patches` qua `app/repository/repository.py` (bảng §4.1), `approval_status=PENDING_APPROVAL`, truy vấn theo `run_id`/`case_id`/`approval_status`; kèm `tests/test_healing_patch_persistence.py`.
- Thu thập ngữ cảnh lỗi §6.2 (action + expected + old locator + a11y compact + screenshot) trong luồng RunnerHealerAgent sẽ giao.

## Out of Scope

- UI Side-by-Side Diff + nút Approve/Reject (M-007 F-024 ScriptDiffViewer).
- `qa-runner-mcp` chạy test (M-005 F-017); sinh script (F-020).
- Tự áp diff vào mã nguồn khi chưa có duyệt — trừ khi auto-apply được cấu hình (mặc định MVP: chờ duyệt).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| RunnerHealerAgent | healer | Thu ngữ cảnh lỗi, chấm confidence, quyết tier (§5.4, §6.2) |
| User / QA | approver | Duyệt Approve/Reject diff qua UI (M-007) |
| Repository layer | writer | Ghi/đọc `healing_patches` (§4.1) |
| End user | none | Single local user, không auth/RBAC (Q-04) |

## Entities

- `HealingTier {REJECT, RUN_LOOP_065, PERSIST_DIFF_085}`.
- `HealingPatch {case_id, confidence, tier, old_selector, new_selector, unified_diff, file_path, approval_status}`.
- Bảng `healing_patches` (§4.1); `test_cases.last_run_status`/`heal_confidence` (§4.1).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-021-BR-1 | Dưới 0.65 không bao giờ tự sửa; case giữ `FAILED` + bằng chứng cho QA | tier_for / build_patch | §6.2 |
| F-021-BR-2 | Tier 0.65 không ghi đè file test vĩnh viễn — chỉ chạy trong phiên + cờ cảnh báo | build_patch | §6.2 |
| F-021-BR-3 | Tier 0.85 sinh diff `PENDING_APPROVAL` chờ duyệt, không tự áp trừ khi cấu hình bật | build_patch | §6.2 |
| F-021-BR-4 | Ứng viên phải khớp `role` + `accessible name` trước khi được tin | selector_matches | §7.2 |
| F-021-BR-5 | `test_type` nhạy cảm luôn yêu cầu duyệt | build_patch | §7.2 |

## Testing Strategy

(populated by qa stage)
