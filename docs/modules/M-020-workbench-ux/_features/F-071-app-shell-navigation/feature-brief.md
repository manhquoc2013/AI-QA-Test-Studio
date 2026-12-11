---
id: F-071
name: App Shell & Navigation
slug: app-shell-navigation
module-id: M-020
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:49:20Z
last-updated: 2026-12-11T13:05:46Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - apps/desktop-ui/src/App.tsx
  - apps/desktop-ui/src/shell/theme.ts
  - apps/desktop-ui/tests/app_shell.test.ts
  - apps/desktop-ui/tests/f070_f071_contract.test.ts
---
# Feature: App Shell & Navigation

## Description

F-071 dựng khung workbench theo ADR-014: rail điều hướng 56px + topbar 48px nằm trên ba pane (Test Explorer 280px / Workspace `1fr` / Agent Stream 340px), chiều cao khoá 100vh với mỗi pane tự cuộn, rail đứng trước topbar trong DOM. Đi kèm là điều hướng thật: Ctrl/Cmd+K mở command palette, project switcher trên topbar đọc `GET /projects`, và Cấu hình **là popup** (dialog có focus trap + Esc) chứ không phải cột thứ tư. Trạng thái: **đã giao trước pipeline** ở commit `c3b46c56e` (shell, palette, switcher, theme, cửa số tối thiểu 1100×720) và `4fba74078` (responsive 390×760, không tràn ngang).

## Business Intent

Người dùng phải mở được workbench trên cửa sổ nhỏ nhất mà sản phẩm hỗ trợ mà không mất pane hay mất điều hướng, và phải tới mọi khu vực bằng bàn phím trong một lần gõ. Shell là bề mặt dùng chung: nếu rail/topbar/pane lệch chuẩn, mọi màn hình P6.2–P6.4 dựng trên nó đều lệch theo, và người dùng không có đường trở lại màn hình làm việc chính.

## Flow Summary

App khởi động vào khu vực `projects` (Workbench). Người dùng bấm icon trên rail để đổi khu vực (`Dự án / Lượt chạy / Hiện vật / Tiện ích`), hoặc gõ Ctrl/Cmd+K để mở palette rồi chọn lệnh "Mở …" hay "Mở Cấu hình"; Esc đóng palette. Rail có nút bánh răng ở đáy và topbar có nút "Cấu hình" — cả hai mở cùng một dialog popup. Khu vực chưa có màn hình hiển thị một trạng thái rỗng có nút "Quay lại Workbench". Project switcher trên topbar đọc dự án đang chọn từ `GET /projects` (token-gated) và hiện "Chưa chọn dự án" khi chưa có.

## Acceptance Criteria

- AC-5 (Must): Given app đã render, when đo shell, then rail cao 100vh rộng 56px, topbar cao 48px, ba pane rộng 280px / `1fr` / 340px, và rail đứng trước topbar trong thứ tự DOM — quan sát: `apps/desktop-ui/tests/app_shell.test.ts`. (Nguồn: "Shell workbench: rail 56px + topbar 48px + 3 pane, Settings là popup" — `docs/adr/ADR-014-workbench-shell-rail-topbar.md:1`)
- AC-6 (Must): Given app chạy trên desktop, when mở cửa sổ và thu nhỏ, then không thu được dưới 1100×720 — khai trong `apps/desktop-ui/src-tauri/tauri.conf.json` mục `app.windows[0].minWidth/minHeight` — quan sát: đọc file cấu hình + `app_shell.test.ts`. (Nguồn: "min window 1100x720" — baseline `c3b46c56e`, `docs/MODULE_PLAN.md:96-97`)
- AC-7 (Must): Given app đang mở, when bấm Ctrl (hoặc Cmd) + K, then palette mở và focus vào ô tìm; gõ tên lệnh rồi Enter thì chạy lệnh đó (đổi khu vực rail hoặc mở Cấu hình); bấm Esc thì palette đóng và focus trả về nơi trước đó — quan sát: `apps/desktop-ui/tests/f070_f071_contract.test.ts`; cài đặt `src/App.tsx` (khối phím tắt Ctrl/Cmd+K), `src/shell/CommandPalette.tsx`.
- AC-8 (Must): Given project switcher trên topbar, when có dự án đang chọn, then hiện tên dự án đó; khi chưa có, then hiện đúng chuỗi "Chưa chọn dự án" và không bịa tên — quan sát: `src/shell/ProjectSwitcher.tsx` + `f070_f071_contract.test.ts`. (Nguồn: "project switcher thật (đang là `<span>` \"Chưa chọn dự án\")" — `docs/MODULE_PLAN.md:97-98`)
- AC-9 (Must): Given viewport 390×760, when render shell, then không xuất hiện scrollbar ngang ở bất kỳ pane nào và mỗi pane cuộn dọc độc lập — quan sát: `apps/desktop-ui/tests/f070_f071_contract.test.ts` (baseline `4fba74078`).
- AC-10 (Must): Given người dùng mở Cấu hình từ rail hoặc topbar, when dialog hiện ra, then nó là popup `role="dialog"` `aria-modal="true"` có focus trap, Esc đóng và trả focus về nút đã mở; không có cột thứ tư nào xuất hiện — quan sát: `app_shell.test.ts`; cài đặt `src/components/settings/SettingsDialog.tsx` (khối dialog + focus trap). (Nguồn: ADR-014, "Settings là popup")

## In Scope

- Khung shell rail 56 / topbar 48 / 3 pane 280-1fr-340, cuộn độc lập.
- Cửa sổ tối thiểu 1100×720 và responsive 390×760 không tràn ngang.
- Command palette Ctrl/Cmd+K với lệnh điều hướng + mở Cấu hình.
- Project switcher đọc `GET /projects`; trạng thái chưa chọn dự án.
- Cấu hình là popup dialog có focus trap + Esc (hành vi shell).

## Out of Scope

- Nội dung và việc bind dữ liệu của popup Cấu hình — thuộc F-072.
- Màn hình riêng cho `Lượt chạy / Hiện vật / Tiện ích` (hiện là trạng thái rỗng) — chưa thuộc P6.
- Điện ảnh chuyển cảnh, theme token (F-070) và số đo UX (F-073).
- Đa cửa sổ/tab trình duyệt; app desktop chỉ một cửa sổ.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng desktop | read/write | Điều hướng rail/palette, chọn dự án, mở Cấu hình |
| Kỹ sư giao diện (dev) | read/write | Giữ shell đúng ADR-014 |

## Entities

Không có entity mới; project switcher đọc danh sách dự án qua `GET /projects` (thuộc M-014/M-015).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-4 | Shell là rail + topbar + đúng ba pane; Settings là popup, không phải cột | `src/App.tsx` | ADR-014 |
| BR-5 | Mọi khu vực trên rail phải tới được bằng bàn phím và có nhãn tiếng Việt | `src/App.tsx` (khối rail) | ADR-014 |
| BR-6 | Cửa sổ tối thiểu 1100×720; ở 390×760 không có cuộn ngang | `tauri.conf.json`, `src/styles/*` | Baseline `c3b46c56e`, `4fba74078` |

## Testing Strategy

(populated by qa stage)
