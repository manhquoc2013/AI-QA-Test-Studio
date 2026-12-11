---
id: F-072
name: Configuration Center
slug: configuration-center
module-id: M-020
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:49:23Z
last-updated: 2026-12-11T13:05:47Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - apps/desktop-ui/src/api/settings.ts
  - apps/desktop-ui/src/components/settings/ConfigurationCenter.tsx
  - apps/desktop-ui/src/components/settings/SchemaField.tsx
  - apps/desktop-ui/src/components/settings/sections.ts
  - apps/desktop-ui/src/components/settings/AuditLog.tsx
  - apps/desktop-ui/src/components/settings/themeStore.ts
  - apps/desktop-ui/src/components/settings/SettingsDialog.tsx
  - apps/desktop-ui/tests/configuration_center.test.ts
---
# Feature: Configuration Center

## Description

F-072 bind popup Cấu hình vào backend settings đã có: `services/agent-orchestrator/app/api/settings_router.py` phục vụ `GET /settings/schema` (`get_schema`) cùng `list / audit / explain / validate / put / delete`, nhưng UI **chưa** gọi endpoint nào — `apps/desktop-ui/src/shell/theme.ts:9-13` ghi rõ việc bind thuộc F-072. Tính năng gồm: năm mục sinh từ schema (Giao diện, Nhà cung cấp model, Mức suy nghĩ, MCP, Kỹ năng) thay cho danh sách trường hard-code; xử lý **hidden key** và **secret ref** (secret chỉ tồn tại dạng `{"$secret": "keyring://…" | "env://…"}`, hiển thị đã che, không bao giờ render plaintext); lưu theo compare-and-set với `if_revision`; dry-run `validate` trước khi lưu; và tab audit. Settings vẫn là popup theo ADR-014, không thành cột thứ tư.

## Business Intent

Người dùng phải cấu hình được model provider, MCP server, skill và giao diện ở một chỗ, thấy đúng giá trị đang có (kể cả khi khoá là bí mật), và biết mình vừa đổi cái gì — thay vì sửa file `.env` hay đoán giá trị mặc định. Đây là bề mặt mà bốn module P6.2–P6.4 (M-016..M-019) đăng ký key vào; nếu UI không sinh từ schema thì mỗi module mới lại phải sửa tay UI, và nguy cơ lộ secret tăng lên mỗi lần thêm trường.

## Flow Summary

Mở popup Cấu hình → UI gọi `GET /settings/schema` (một lần, cache trong phiên) → dựng năm mục từ prefix key và render từng trường theo `type`/`default`/`scopes`, đánh dấu trường `secret` và trường hidden. Người dùng sửa một trường → gọi `POST /settings/validate` (dry-run); `valid:false` thì chặn nút Lưu và hiện lỗi theo `key`. Bấm Lưu → `PUT /settings/{key}` kèm `if_revision` bằng revision vừa đọc; `409 stale_revision` thì hiện banner xung đột + nút tải lại; `422` thì hiện lỗi theo trường. Với trường secret, người dùng chỉ nhập được tham chiếu `keyring://…` hoặc `env://…`; giá trị trả về luôn ở dạng che `<scheme>://***`. Tab audit đọc `GET /settings/audit` (mới nhất trước, phân trang bằng `next_before`).

## Acceptance Criteria

- AC-11 (Must): Given popup Cấu hình mở lần đầu, when render, then danh sách mục và trường được sinh từ response `GET /settings/schema` (mỗi item có `key`, `type`, `default`, `scopes`, `secret`) và không có danh sách trường hard-code trong `src/components/settings/**` — quan sát: test render với fixture schema chứa một key lạ; key đó phải hiện ra mà không sửa UI. (Nguồn: "Configuration Center 5 mục sinh từ /settings/schema" — `module-brief.md` Purpose)
- AC-12 (Must): Given schema trả các prefix `ui.*`, `provider.*`, `reasoning.*`, `mcp.*`, `skills.*`, when dựng mục, then đúng năm mục theo thứ tự đó; key có prefix chưa ánh xạ rơi vào mục "Nâng cao" và không bị ẩn — quan sát: test render + snapshot tên mục. [derived: module brief nói "5 mục" nhưng không nêu tên; ánh xạ lấy theo prefix key mà registry và các module P6 đăng ký]
- AC-13 (Must): Given một key có `secret: true`, when hiển thị và khi lưu, then UI chỉ nhận `{"$secret": "keyring://<key>"}` hoặc `{"$secret": "env://<KEY>"}`, hiển thị dạng `<scheme>://***`, và không byte plaintext nào của giá trị xuất hiện trong DOM hay trong request body — quan sát: test render assert text đã che + assert body khớp `^\{"\$secret":"(keyring|env)://`; backend từ chối literal với `invalid_secret_ref` (`registry.py:143-160`). (Nguồn: "secret ref, không render plaintext" — `module-brief.md` Purpose; ADR-015)
- AC-14 (Must): Given người dùng bấm Lưu, when gọi `PUT /settings/{key}`, then request mang `if_revision` bằng revision vừa đọc; `409 stale_revision` hiện banner xung đột kèm nút tải lại, `422` hiện lỗi gắn đúng `key` — quan sát: test với mock 409 và 422; hợp đồng ở `settings_router.py` (put + `if_revision`). (Nguồn: "validate/put/delete" — `settings_router.py`)
- AC-15 (Must): Given người dùng sửa một trường, when giá trị không hợp lệ, then `POST /settings/validate` trả `valid:false` và nút Lưu bị vô hiệu kèm lỗi theo trường; khi hợp lệ thì nút Lưu bật — quan sát: test hai nhánh với mock validate.
- AC-16 (Must): Given lựa chọn giao diện, when người dùng đổi theme, then giá trị được ghi qua settings store (key `ui.theme`, một trong `system|light|dark`) thay cho `localStorage`, và `src/shell/theme.ts` đọc/ghi qua store với API `readTheme`/`writeTheme` giữ nguyên — quan sát: test theme (mock store) + grep `localStorage` trong `theme.ts` = 0. [derived: `theme.ts:9-13` nói F-072 thay `readTheme`/`writeTheme` bằng store call; key `ui.theme` chưa tồn tại trong registry M-015 → xem gap]
- AC-17 (Must): Given popup Cấu hình, when dùng bàn phím, then điều hướng được năm mục bằng Tab/Enter, Tab không thoát khỏi dialog, Esc đóng và trả focus, và dialog không chiếm thành cột thứ tư — quan sát: `apps/desktop-ui/tests/app_shell.test.ts` + test bàn phím của F-072. (Nguồn: ADR-014 "Settings là popup")
- AC-18 (Should): Given tab audit, when mở, then hiện các bản ghi từ `GET /settings/audit` mới nhất trước, mỗi dòng có key/scope/actor/thời điểm, và nút "Tải thêm" phân trang bằng `next_before`; hết trang thì nút ẩn — quan sát: test render fixture hai trang.

## In Scope

- Bind popup Cấu hình vào `GET /settings/schema`, `validate`, `put`, `delete`, `audit`.
- Năm mục sinh từ prefix key; mục "Nâng cao" cho prefix chưa ánh xạ.
- Hidden key + secret ref: chỉ nhận và hiển thị `$secret`, che giá trị.
- Compare-and-set với `if_revision`, xử lý 409/422, dry-run validate.
- Chuyển `ui.theme` từ `localStorage` sang settings store.

## Out of Scope

- Việc backend đăng ký key mới (provider/reasoning/mcp/skills) — thuộc M-016..M-019; F-072 chỉ đọc schema.
- Định nghĩa mức suy nghĩ cho người dùng chọn — ADR-016 chốt tự động; mục `reasoning` chỉ đọc.
- Lưu trữ/rotate secret trong keyring — thuộc M-015 (backend).
- Khung shell, palette, project switcher — F-071; trạng thái loading/empty/error tổng quát — F-073.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng desktop | read/write | Xem và sửa settings trong phạm vi của mình |
| Kỹ sư giao diện (dev) | read/write | Bind schema, không hard-code trường |

## Entities

| Entity | Ghi chú | Nguồn |
|---|---|---|
| SettingItem | `key`, `type`, `default`, `scopes`, `secret`, `hidden` — đọc từ `GET /settings/schema` | `registry.py:311-330` |
| SecretRef | `{"$secret": "<keyring|env>://<key>"}`; dạng hiển thị `<scheme>://***` | `registry.py:109-116` |
| AuditEntry | key, scope, scope_id, actor, revision, thời điểm | `settings_router.py` (audit) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-7 | Secret chỉ tồn tại dạng `$secret` ref; literal bị từ chối (`invalid_secret_ref`/`secret_literal`) và không bao giờ render plaintext | Trường `secret: true` | `registry.py:143-160,227-242`; ADR-015 |
| BR-8 | Ghi settings là compare-and-set: bắt buộc `if_revision`; thiếu → 422, lệch → 409 `stale_revision` | `PUT /settings/{key}` | `settings_router.py` |
| BR-9 | UI sinh trường từ schema, không hard-code; key lạ vẫn hiển thị (mục "Nâng cao") | `src/components/settings/**` | `module-brief.md` Purpose |
| BR-10 | Cấu hình là popup theo ADR-014; không thêm cột thứ tư | `src/App.tsx` | ADR-014 |
| BR-11 | Mức suy nghĩ là tự động (ADR-016); mục `reasoning` chỉ đọc, không có control chọn mức | Mục "Mức suy nghĩ" | ADR-016 |

## Testing Strategy

(populated by qa stage)
