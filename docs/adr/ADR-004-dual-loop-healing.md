# ADR-004 — Dual-loop self-healing với hai ngưỡng tin cậy 0.65 / 0.85

**Status:** Accepted
**Date:** 2026-12-10 (ghi nhận tệp); quyết định có hiệu lực từ đặc tả v2.0.0 §6.2, landed ở M-006/F-021 và M-013
**Deciders:** project lead (sơ đồ §6.2: *LOOP 1 RUN RECOVERY* / *LOOP 2 PERSIST DIFF PROPOSAL*)
**Scope:** `app/browser/self_healing.py`, `app/agents/runner_healer.py`, bảng `healing_patches`, UI diff.

## Context

Khi locator gãy vì giao diện đổi, hai kiểu sửa có hậu quả rất khác nhau: sửa **trong phiên chạy**
(chạy tiếp, không đụng file) và sửa **mã nguồn** (file test/POM đổi vĩnh viễn). Gộp chúng thành một
cơ chế là cách nhanh nhất để một phỏng đoán xấu của model trở thành mã nguồn sai, hoặc để một ca
kiểm thử "xanh" mà thực ra đã bị bẻ cong để khớp UI mới.

## Decision

Hai vòng, hai ngưỡng, một bất biến: **healer không bao giờ sửa file nguồn.**

1. **`confidence < 0.65`** — từ chối heal (`HealingRejected`), ca giữ `FAILED`, xuất bằng chứng cho
   QA (`self_healing.py:23, 103-107`).
2. **`0.65 ≤ confidence < 0.85` — LOOP 1 (run recovery):** chạy tiếp phần còn lại của luồng với
   locator ứng viên trong phiên hiện tại; nếu phần còn lại PASS thì ca ghi `HEALED`, lưu bằng chứng,
   **không** ghi đè file test; gắn cờ cảnh báo để QA xem lại.
3. **`confidence ≥ 0.85` — LOOP 2 (persist diff proposal):** làm như LOOP 1 **đồng thời** sinh unified
   diff cho file Page Object/Test Script và lưu vào `healing_patches` trạng thái `PENDING_APPROVAL`;
   người dùng xem side-by-side trên UI rồi Approve/Reject. Auto-apply chỉ được bật bằng cấu hình và
   **chưa** là mặc định (`PERSIST_DIFF_THRESHOLD = 0.85`, `self_healing.py:24`).
4. **Chỉ heal lỗi locator:** chỉ khi payload nói `error_kind=locator`; lỗi logic/assert không heal.
   Số lần thử bị chặn bởi `max_attempts` (`runner_healer.py:6-10`).
5. **Guard ngữ nghĩa bắt buộc:** ứng viên đã heal còn phải khớp `role` + accessible name mong đợi
   trước khi được chấp nhận — tin cậy cao mà sai semantics vẫn bị từ chối.
6. **Bất biến:** `runner_healer` chỉ *đề xuất* patch; ghi file nằm ngoài nó (BR-13/BR-14). Không có
   đường nào trong heal loop ghi vào workspace.

## Consequences

- Không có "test tự sửa mình" im lặng: mọi thay đổi mã nguồn đều là một diff con người duyệt, nên
  lịch sử git vẫn là bản ghi trung thực của hành vi test.
- Mỗi lần heal để lại bằng chứng tái lập được (`a11y_snapshot.json`, screenshot, diff) — cần cho
  đóng release và cho truy vết "vì sao ca này xanh".
- **Cái giá:** ca `HEALED` cần QA rà lại; patch `PENDING_APPROVAL` cần UI render diff và một quyết
  định của người (M-007 `ScriptDiffViewer`/`EvidenceTab`). Hai ngưỡng cố định là tham số chính sách:
  hạ 0.85 để bớt việc duyệt là đánh đổi chất lượng mã nguồn.
- Điểm số tin cậy là heuristic; confidence không phải xác suất hiệu chuẩn. Vì thế guard ngữ nghĩa
  tồn tại độc lập với ngưỡng.

## Alternatives rejected

- **Một ngưỡng duy nhất, tự sửa file khi ≥ X:** đúng loại sai lầm mà §6.2 được viết để tránh.
- **Không heal, chỉ báo lỗi:** QA phải sửa tay mọi lần giao diện đổi; bỏ mất giá trị cốt lõi của
  sản phẩm.
- **Auto-apply mặc định:** biến một phỏng đoán của model thành commit không ai đọc.

## Sources

- `docs/MASTER_SPECIFICATION.md` §6.2 (sơ đồ hai vòng), §6.3 (bằng chứng kèm patch).
- `services/agent-orchestrator/app/browser/self_healing.py:1-24, 103-107`;
  `app/agents/runner_healer.py:1-10`.
- `docs/MODULE_PLAN.md` §3 (GĐ3: `≥ 0.65` tự phục hồi lượt chạy, `≥ 0.85` sinh diff để duyệt) và M-013 feature briefs.
- ADR-001 (cây a11y dùng để chấm ứng viên), ADR-003 (không HTML thô vào bước heal).

## Ghi chú biên soạn

Không có bản gốc ADR-004 trước 2026-12-10. Tệp dựng lại từ §6.2 và hai module đang chạy; không có
quyết định mới. Đổi ngưỡng, bật auto-apply, hay cho healer ghi file cần một ADR kế tiếp.
