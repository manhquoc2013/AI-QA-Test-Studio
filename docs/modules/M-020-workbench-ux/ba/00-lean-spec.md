---
title: "Lean spec — M-020 Workbench UX & Configuration Center"
module: M-020
stage: business-analyst
verdict: Pass
requirements-source:
  - docs/MODULE_PLAN.md §1.2 (dòng 55-103)
  - docs/adr/ADR-014-workbench-shell-rail-topbar.md
  - docs/adr/ADR-015-typed-settings-and-secrets.md
  - docs/adr/ADR-016-automatic-reasoning-effort.md
  - docs/modules/M-020-workbench-ux/module-brief.md (Purpose)
  - docs/modules/M-020-workbench-ux/design/00-token-contract.md
---

# Lean spec — M-020 Workbench UX & Configuration Center

## Phạm vi và ngoài phạm vi

- Trong phạm vi: theme token + 12 primitive (F-070); shell rail 56/topbar 48/3 pane 280-1fr-340 + palette + switcher (F-071); Configuration Center bind `/settings/schema` (F-072); loading/empty/error + a11y + số đo UX (F-073).
- **Đã giao trước pipeline, spec như baseline:** F-070 và F-071 (`c3b46c56e`: min window 1100×720, Ctrl/Cmd+K palette, project switcher, theme choice, primitive adoption; `4fba74078`: 390×760 không tràn ngang).
- **Còn phải làm:** F-072 — UI chưa gọi `/settings/schema` nào (`settings_router.py` đã sẵn `get_schema` + list/audit/explain/validate/put/delete); F-073 — `StateView` có ở 6 chỗ nhưng `App.tsx` và `SettingsDialog.tsx` vẫn tự viết markup trạng thái, chưa có bảng số đo UX.
- Ngoài phạm vi: đăng ký key settings mới (M-016..M-019), lưu/rotate secret trong keyring (M-015), màn hình riêng cho Lượt chạy/Hiện vật/Tiện ích, đa cửa sổ.

## Actor và luồng

Actor: người dùng desktop (một người, máy cục bộ, token per-launch); dev giữ tầng token.

- **Chính:** khởi động → Workbench (rail 56 + topbar 48 + 3 pane) → điều hướng bằng rail hoặc Ctrl/Cmd+K → mở Cấu hình (popup) → sửa setting → validate (dry-run) → `PUT` kèm `if_revision`.
- **Thay thế:** đổi theme (system/light/dark, chỉ ghi/bỏ `data-theme`); chọn dự án ở switcher (`GET /projects`); mở palette rồi Esc.
- **Lỗi:** `409 stale_revision` → banner xung đột + tải lại; `422` → lỗi theo trường; API của pane lỗi → `StateView state="error"` + "Thử lại"; rỗng → `state="empty"` + hành động kế tiếp.

## Chỉ mục chấp nhận

- F-070: AC-1..AC-4; F-071: AC-5..AC-10 — tất cả Must (delivered baseline).
- F-072: AC-11..AC-17 Must; AC-18 Should.
- F-073: AC-19..AC-25 — tất cả Must.
- Taxonomy unhappy-path: AC-3 (storage bị chặn), AC-8 (chưa chọn dự án), AC-9 (390×760 tràn ngang), AC-13 (secret literal), AC-14 (409/422), AC-15 (giá trị không hợp lệ), AC-21 (lỗi + retry), AC-22 (rỗng), AC-23 (bẫy focus bàn phím).

## BR và NFR

Chi tiết quy tắc trong từng feature brief: BR-1..BR-3 (F-070), BR-4..BR-6 (F-071), BR-7..BR-11 (F-072), BR-12..BR-15 (F-073).

- **NFR-1 Accessibility** — chữ ≥ 4.5:1, viền/icon ≥ 3:1 cả hai theme; loading/empty `role="status"` + `aria-live`, error `role="alert"`; focus trap trong dialog. Nguồn: `module-brief.md` Purpose + ADR-014; đo bằng `node scripts/check-tokens.mjs`.
- **NFR-2 Usability & layout** — mở Cấu hình ≤ 2 thao tác (hoặc 1 phím tắt + gõ tên); mọi khu vực tới được bằng bàn phím; không cuộn ngang ở 390×760, không thu nhỏ dưới 1100×720. Nguồn: "số đo UX đo được trước–sau", baseline `c3b46c56e`/`4fba74078`.
- **NFR-3 Security** — 0 plaintext secret trong DOM/request body; chỉ `{"$secret": "keyring://…" | "env://…"}`. Nguồn: ADR-015, `registry.py:143-160,227-242`.

## Ràng buộc và ranh giới dữ liệu/quyền

- Mọi request settings đi qua token per-launch đã gate `/settings` và `/projects` (`apps/desktop-ui/src/api/http.ts`).
- Secret chỉ là tham chiếu `keyring://` / `env://`; backend từ chối literal (`invalid_secret_ref`, `secret_literal`). Không log/không render giá trị thật.
- Ghi settings là compare-and-set bắt buộc `if_revision`; xoá cần `If-Match`.
- Giao diện chỉ đọc: không đổi API backend, không đổi schema; key mới do M-015..M-019 đăng ký.
- Trạng thái: settings/audit thuộc người dùng hiện tại; không có quyền đa người dùng trong phạm vi module.

## Quyết định mở

- **OD-1** — Key `ui.theme` chưa tồn tại trong registry M-015, nên AC-16 chưa thực thi được; owner: design/backend M-015, BA giữ nguyên AC.
- **OD-2** — Nhãn mục "Nâng cao" cho prefix key chưa ánh xạ (AC-12) cần người dùng chốt; owner: user/BA.
- **OD-3** — Mục `reasoning` chỉ đọc vì ADR-016 chốt mức tự động; muốn có control chọn mức phải mở lại ADR. Owner: user.
- **OD-4** — Số đo "trước" của AC-25 cần baseline P6 (chưa có trong checkout này); owner: qa-engineer.
