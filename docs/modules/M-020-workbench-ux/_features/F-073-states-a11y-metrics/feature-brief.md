---
id: F-073
name: States, A11y & UX Metrics
slug: states-a11y-metrics
module-id: M-020
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:49:26Z
last-updated: 2026-12-11T13:05:47Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - apps/desktop-ui/src/App.tsx
  - apps/desktop-ui/src/ui/StateView.tsx
  - apps/desktop-ui/tests/workbench_states.test.ts
  - apps/desktop-ui/tests/workbench_a11y.test.ts
---
# Feature: States, A11y & UX Metrics

## Description

F-073 đóng phần "dùng được thực sự" còn lại của workbench: mọi pane phải thể hiện **loading / empty / error** qua primitive `StateView` (`apps/desktop-ui/src/ui/StateView.tsx`) thay vì markup tự viết, kèm ngữ nghĩa trợ năng (`role="status"` cho loading/empty, `role="alert"` cho error, `aria-busy`, `aria-live`) và một bộ số đo UX **trước–sau** để chứng minh cải thiện. Hiện `StateView` đã dùng ở 6 chỗ (TestTree, ScriptDiffViewer, EvidenceTab, IsoCaseForm, AgentStreamPanel, McpConnections) nhưng **chưa** dùng ở `App.tsx` (nhánh khu vực trống) và `SettingsDialog.tsx` (khối rỗng) — đó là gap phải đóng, không được coi là ngoài phạm vi.

## Business Intent

Người dùng phải hiểu app đang tải, không có dữ liệu, hay vừa lỗi — và luôn có một hành động để đi tiếp (Thử lại, Xoá lọc, Quay lại Workbench). Người dùng bàn phím và trình đọc màn hình phải dùng được cùng luồng đó. Số đo UX trước–sau là cách duy nhất để biết P6 thực sự làm workbench dễ dùng hơn, thay vì chỉ đẹp hơn trong ảnh chụp.

## Flow Summary

Một pane gọi API → đang chờ thì render `StateView state="loading"` (có `aria-busy="true"`, không nhấp nháy layout) → thành công nhưng rỗng thì `state="empty"` kèm hướng dẫn và nút hành động → thất bại thì `state="error"` với `role="alert"`, thông điệp nêu nguyên nhân và nút "Thử lại" gọi lại đúng request. Người dùng bàn phím đi qua toàn bộ shell/popup bằng Tab, thấy focus ring, Esc đóng popup và focus trở về nút đã mở. Cuối đợt, nhóm đo ghi lại bảng số trước–sau (số thao tác để mở Cấu hình, số màn hình còn markup trạng thái tự viết, số vi phạm tương phản, sự xuất hiện scrollbar ngang ở 390×760).

## Acceptance Criteria

- AC-19 (Must): Given mọi pane và popup trong `apps/desktop-ui/src`, when một vùng ở trạng thái loading/empty/error, then nó được render bằng `StateView` (không còn markup trạng thái tự viết); hôm nay `App.tsx` (khu vực chưa có màn hình) và `SettingsDialog.tsx` (khối rỗng) còn tự viết → phải chuyển — quan sát: grep `<p` / khối rỗng trong hai file = 0, và test render theo từng pane. (Nguồn: "trạng thái loading/empty/error" — `module-brief.md` Purpose)
- AC-20 (Must): Given `StateView state="loading"`, when render, then phần tử gốc có `role="status"`, `aria-live="polite"`, `aria-busy="true"`, và spinner/biểu tượng là `aria-hidden="true"` — quan sát: test render assert attribute (`StateView.tsx:20-31` khai `DEFAULT_ROLE`).
- AC-21 (Must): Given `StateView state="error"`, when render, then `role="alert"`, thông điệp nêu nguyên nhân nhìn thấy được, và có control khôi phục (ví dụ "Thử lại") gọi lại đúng request đã lỗi — quan sát: test render + test hành động (click gọi lại handler).
- AC-22 (Must): Given `StateView state="empty"`, when render, then `role="status"` và có hướng dẫn hành động kế tiếp (nút hoặc câu chỉ dẫn), không chỉ một dòng "Không có dữ liệu" — quan sát: test render.
- AC-23 (Must): Given người dùng chỉ dùng bàn phím, when đi qua shell, palette và popup Cấu hình, then mọi control tới được bằng Tab theo thứ tự đọc, focus ring hiển thị rõ ở cả hai theme, Esc đóng popup/palette và trả focus về nút đã mở, không có bẫy focus ngoài dialog — quan sát: `apps/desktop-ui/tests/app_shell.test.ts` + kịch bản `focus_walk` trên bản chạy thật.
- AC-24 (Must): Given cả hai theme, when đo tương phản, then chữ ≥ 4.5:1 và viền/icon/biểu tượng trạng thái ≥ 3:1; không cặp nào dưới ngưỡng — quan sát: `node scripts/check-tokens.mjs` (báo cáo gần nhất 4.88–17.63:1) + review control mới của F-072.
- AC-25 (Must): Given cuối đợt P6, when lập bảng số đo, then mỗi số có giá trị trước và sau, đo được bằng cùng một kịch bản: (a) số thao tác để mở Cấu hình ≤ 2 (rail gear, hoặc 1 phím tắt + gõ tên), (b) số màn hình còn markup trạng thái tự viết = 0, (c) scrollbar ngang ở 390×760 = 0, (d) số vi phạm tương phản = 0 — quan sát: bảng đo kèm lệnh/kịch bản sinh ra từng số, lưu cạnh spec. [derived: module brief yêu cầu "số đo UX đo được trước–sau" nhưng không nêu chỉ số; bộ chỉ số lấy từ các mục tiêu F-070..F-072]

## In Scope

- Dùng `StateView` cho mọi trạng thái loading/empty/error ở pane và popup (gồm hai gap `App.tsx`, `SettingsDialog.tsx`).
- Ngữ nghĩa trợ năng của ba trạng thái: role, aria-live, aria-busy, nhãn.
- Bàn phím: thứ tự Tab, focus ring, Esc + trả focus, focus trap trong dialog.
- Tương phản hai theme cho control mới (F-072).
- Bảng số đo UX trước–sau với kịch bản đo cho từng chỉ số.

## Out of Scope

- Screen reader thật trên macOS/Windows như một hạng mục release (chỉ kiểm bằng role/aria + keyboard).
- i18n đa ngôn ngữ ngoài tiếng Việt.
- Token/primitive mới (F-070) và bind schema (F-072).
- Đo hiệu năng runtime (thời gian API server) — thuộc module backend tương ứng.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng desktop | read | Thấy trạng thái và hành động khôi phục |
| Người dùng bàn phím / trình đọc màn hình | read | Cùng luồng, không cần chuột |
| Kỹ sư giao diện (dev) | read/write | Thay markup tự viết bằng `StateView` |

## Entities

Không có entity mới; trạng thái là state cục bộ của component (`loading | empty | error`).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-12 | Loading/empty dùng `role="status"` + `aria-live="polite"`; error dùng `role="alert"` | `src/ui/StateView.tsx` | `StateView.tsx:20-27` |
| BR-13 | Mọi trạng thái lỗi phải có hành động khôi phục; trạng thái rỗng phải có hướng dẫn kế tiếp | Pane, popup | `module-brief.md` Purpose |
| BR-14 | Focus không được thoát khỏi dialog đang mở; Esc đóng và trả focus | Popup Cấu hình, palette | ADR-014 |
| BR-15 | Số đo UX phải có giá trị trước và sau, cùng kịch bản đo | Báo cáo đợt P6 | `module-brief.md` Purpose |

## Testing Strategy

(populated by qa stage)
