---
id: F-070
name: Design Tokens & Primitives
slug: design-tokens-primitives
module-id: M-020
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:49:18Z
last-updated: 2026-12-11T13:05:46Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - apps/desktop-ui/src/styles/tokens.css
  - apps/desktop-ui/src/ui/index.ts
  - apps/desktop-ui/src/ui/StateView.tsx
  - apps/desktop-ui/tests/design_tokens_contract.test.ts
  - apps/desktop-ui/tests/f070_f071_contract.test.ts
---
# Feature: Design Tokens & Primitives

## Description

F-070 chuẩn hoá giao diện desktop thành **một** tầng theme token `--theme-*` khai duy nhất trong `apps/desktop-ui/src/styles/tokens.css`; light và dark chỉ là hai tập giá trị của cùng một bộ tên, không còn alias tên cũ (`--surface-*`, `--accent`, `--text-1`…). Đi kèm là mười hai primitive dùng chung trong `apps/desktop-ui/src/ui/` (Button, IconButton, TextInput, Select, Switch, Field, Badge, Card, Tabs, Dialog, Table, StateView), export qua barrel `src/ui/index.ts`, để màn hình mới không tự vẽ màu hay tự định nghĩa lại form control. Trạng thái: **đã giao trước pipeline** ở commit `c3b46c56e` (xem `docs/MODULE_PLAN.md:91-101`); F-070 chỉ còn là bề mặt để các feature sau dựng lên.

## Business Intent

Người dùng cuối phải đọc được workbench ở cả nền sáng và tối mà không mất tương phản, và bốn module P6 còn lại (M-016..M-019) phải dựng màn hình từ cùng một bộ primitive — để một thay đổi token áp cho toàn app thay vì sửa từng file, và để "theme" là một lựa chọn của người dùng chứ không phải một bản fork giao diện.

## Flow Summary

Một component tiêu thụ màu qua class trong `src/ui/*.css` hoặc `var(--theme-*)`; không file `.tsx/.ts/.css` nào ngoài `tokens.css` được chứa hex/rgb/hsl. Theme được chọn ở popup Cấu hình (`system | light | dark`); lựa chọn chỉ ghi hoặc bỏ `data-theme` trên `<html>`, không ghi màu từ JS, nên hai tập giá trị trong `tokens.css` tự quyết định kết quả hiển thị. Khi cần control mới, người viết import từ barrel `src/ui/index.ts` thay vì tự dựng, và mọi trạng thái loading/empty/error đi qua `StateView` (chi tiết ở F-073).

## Acceptance Criteria

- AC-1 (Must): Given `src/styles/tokens.css` là nguồn token duy nhất, when chạy `node scripts/check-tokens.mjs` từ repo root, then exit 0, script báo 0 colour literal ngoài `tokens.css` và mọi cặp màu đo được ≥ 4.5:1 ở cả hai theme — quan sát: exit code của script + bảng tỉ lệ nó in (đo được gần nhất: 4.88–17.63:1). (Nguồn: "không hạ chuẩn tương phản" — `design/00-token-contract.md:16-17`)
- AC-2 (Must): Given barrel `apps/desktop-ui/src/ui/index.ts`, when liệt kê export component, then đủ đúng 12 primitive kể trên và mỗi primitive có ít nhất một consumer trong `src/` — quan sát: đếm export của barrel + grep import trên `src/`; oracle `apps/desktop-ui/tests/f070_f071_contract.test.ts`. (Nguồn: "F-070 đủ 12 primitive" — `docs/MODULE_PLAN.md:92-94`)
- AC-3 (Must): Given popup Cấu hình đang mở, when chọn "Sáng" / "Tối" / "Theo hệ thống", then `<html>` mang `data-theme="light"` / `"dark"` / không có attribute, và lựa chọn còn nguyên sau khi khởi động lại app — quan sát: `apps/desktop-ui/tests/f070_f071_contract.test.ts`; mã áp dụng `src/shell/theme.ts` (hàm `applyTheme`), control ở `src/components/settings/SettingsDialog.tsx` (mục chọn giao diện).
- AC-4 (Must): Given toàn bộ `apps/desktop-ui/src`, when grep các token tên cũ (`--surface-`, `--border-1`, `--text-1`, `--accent(`, `--focus-ring`), then 0 match ngoài ghi chú ánh xạ — quan sát: grep + `node scripts/check-tokens.mjs`. (Nguồn: "Không giữ alias tên cũ: mỗi khái niệm có đúng một tên" — `design/00-token-contract.md:23-25`)

## In Scope

- Một tầng token `--theme-*` trong `tokens.css` và màu của cả hai theme.
- Mười hai primitive `src/ui/*` + barrel export; `StateView` như primitive trạng thái.
- Ánh xạ 6 component cũ sang primitive (đã xong ở `c3b46c56e`).
- Lựa chọn theme `system | light | dark` áp lên `<html data-theme>`.

## Out of Scope

- Bố cục rail/topbar/3 pane và điều hướng — thuộc F-071.
- Việc bind control vào `/settings/schema`, gồm cả nơi lưu `ui.theme` — thuộc F-072.
- Màn hình loading/empty/error và số đo UX — thuộc F-073.
- Bảng màu mới, icon set mới, hoặc token cho màn hình chưa tồn tại.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng desktop | read/write | Chọn theme trong popup Cấu hình |
| Kỹ sư giao diện (dev) | read/write | Thêm token/primitive; chỉ `tokens.css` được khai màu |

## Entities

Không có entity nghiệp vụ; token là CSS custom property, theme là một preference vô hướng.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Mỗi khái niệm màu/khoảng cách/cỡ chữ có đúng một tên `--theme-*`; không alias tên cũ, không literal màu ngoài `tokens.css` | Toàn bộ `src/` | `design/00-token-contract.md:19-62` |
| BR-2 | Theme chỉ ghi/bỏ `data-theme` trên `<html>`; JS không ghi màu | `src/shell/theme.ts` | `design/00-token-contract.md:15-17` |
| BR-3 | Control mới phải import từ `src/ui` barrel, không tự định nghĩa lại | `src/components/**` | `design/00-token-contract.md:62` |

## Testing Strategy

(populated by qa stage)
