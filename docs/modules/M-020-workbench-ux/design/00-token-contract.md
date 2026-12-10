---
title: "F-070 — Theme token contract (approved, v2)"
module: M-020
feature: F-070
status: approved
approved-by: user
approved-at: 2026-12-10
revision: 2
revision-note: "Chuẩn hoá toàn bộ design token thành một tầng theme token duy nhất (namespace --theme-*), light/dark chỉ là hai tập giá trị của cùng một bộ tên."
source: "phu-luc-p6-dang-ky-module-feature.md §C F-070 + ke-hoach-sdlc-p6-cau-hinh-va-ux.md §P6.1"
---

# F-070 — Hợp đồng theme token & primitive (đã duyệt, v2)

Quyết định này chốt **trước** khi stage F-070 chạy. Người viết không được đổi tên token,
không thêm màu ngoài danh sách, không hạ chuẩn tương phản. Nếu một cặp màu trượt ngưỡng,
chỉnh **giá trị** (không đổi tên) và ghi lại tỉ lệ đo được.

## 0. Chuẩn hoá v2: chỉ có MỘT tầng tên, tiền tố `--theme-`

Toàn bộ token cũ (`--surface-*`, `--border-*`, `--text-*`, `--accent*`, `--danger`,
`--warning`, `--success`, `--focus-ring`, `--overlay`, `--shadow-2`, `--space-*`,
`--radius-*`, `--font-*`, `--text-xs|sm|md|lg|xl`, `--line-body`) được **đổi tên** vào
namespace `--theme-*`. Không giữ alias tên cũ: mỗi khái niệm có đúng một tên, light/dark
là hai tập giá trị của cùng bộ tên đó.

Quy ước: `--theme-<nhóm>-<vai trò>`

| Nhóm | Token |
|---|---|
| Nền | `--theme-bg-canvas`, `--theme-bg-panel`, `--theme-bg-inset`, `--theme-bg-overlay` |
| Đường kẻ | `--theme-line-1` (viền chuẩn 1px), `--theme-line-2` (phân cách nhẹ) |
| Chữ | `--theme-fg-1` (chính), `--theme-fg-2` (phụ), `--theme-fg-3` (mờ) |
| Nhấn | `--theme-accent`, `--theme-accent-soft`, `--theme-accent-fg` (chữ trên nền accent) |
| Trạng thái | `--theme-danger`, `--theme-danger-soft`, `--theme-warning`, `--theme-warning-soft`, `--theme-success`, `--theme-success-soft` |
| Tương tác | `--theme-focus`, `--theme-shadow-floating` |
| Khoảng cách | `--theme-space-1..6` = 4/8/12/16/20/24 |
| Bo góc | `--theme-radius-sm` (6), `--theme-radius-md` (10), `--theme-radius-pill` (999) |
| Chữ | `--theme-font-sans`, `--theme-font-mono`, `--theme-text-xs|sm|md|lg|xl` = 12/13/14/16/20, `--theme-line-body` (1.45) |

Ánh xạ cơ học từ bản v1 (dùng khi chuyển mã cũ):

```text
--surface-canvas → --theme-bg-canvas      --border-1 → --theme-line-1
--surface-panel  → --theme-bg-panel       --border-2 → --theme-line-2
--surface-inset  → --theme-bg-inset       --text-1   → --theme-fg-1
--overlay        → --theme-bg-overlay     --text-2   → --theme-fg-2
--accent         → --theme-accent         --text-3   → --theme-fg-3
--accent-soft    → --theme-accent-soft    --focus-ring → --theme-focus
--accent-contrast→ --theme-accent-fg      --shadow-2 → --theme-shadow-floating
--radius-1 → --theme-radius-sm   --radius-2 → --theme-radius-md   --radius-pill → --theme-radius-pill
--space-N → --theme-space-N      --font-sans → --theme-font-sans  --font-mono → --theme-font-mono
--text-xs|sm|md|lg|xl → --theme-text-xs|sm|md|lg|xl                --line-body → --theme-line-body
```

## 1. Nguồn duy nhất: `apps/desktop-ui/src/styles/tokens.css`

- Mọi màu, khoảng cách, bo góc, cỡ chữ, line-height là CSS custom property **`--theme-*`** khai trong file này.
- **Không** custom property nào ngoài namespace `--theme-` được khai trong `tokens.css` (không tầng palette thứ hai).
- **Không** hex/rgb/hsl literal ở bất kỳ file `.tsx`, `.ts`, `.css` nào khác trong `apps/desktop-ui/src`.
  Ngoại lệ duy nhất: chính `tokens.css`. Cưỡng chế bằng script (§5).
- Component chỉ dùng `var(--theme-*)` hoặc class trong `src/ui/*.css`; không inline `style={{ color: ... }}`.

## 2. Giá trị theo theme (bắt buộc giữ nguyên tên)

| Token | Light | Dark |
|---|---|---|
| `--theme-bg-canvas` | `#f6f7f8` | `#0d1014` |
| `--theme-bg-panel` | `#ffffff` | `#14181d` |
| `--theme-bg-inset` | `#f0f2f4` | `#1b2027` |
| `--theme-bg-overlay` | `rgba(13,17,23,0.45)` | `rgba(0,0,0,0.6)` |
| `--theme-line-1` | `#d8dde3` | `#2c333c` |
| `--theme-line-2` | `#e6eaee` | `#232a32` |
| `--theme-fg-1` | `#16191d` | `#e8ecf1` |
| `--theme-fg-2` | `#4a5058` | `#a9b3bf` |
| `--theme-fg-3` | `#6b7280` | `#8a94a1` |
| `--theme-accent` | `#0f766e` | `#2dd4bf` |
| `--theme-accent-soft` | `#e6f4f1` | `#123431` |
| `--theme-accent-fg` | `#ffffff` | `#04211e` |
| `--theme-danger` | `#b42318` | `#ff7b72` |
| `--theme-danger-soft` | `#fdecea` | `#3a1512` |
| `--theme-warning` | `#b54708` | `#e3a008` |
| `--theme-warning-soft` | `#fdf1e3` | `#3a2a0a` |
| `--theme-success` | `#067647` | `#3fb950` |
| `--theme-success-soft` | `#e7f6ee` | `#0f2e1c` |
| `--theme-focus` | `#2563eb` | `#7aa2ff` |
| `--theme-shadow-floating` | `0 12px 32px rgba(13,17,23,0.18)` | `0 12px 32px rgba(0,0,0,0.55)` |
| spacing / radius / font / cỡ chữ / `--theme-line-body` | như §0 | giữ nguyên |

Cơ chế theme trong **cùng một file**:

```css
:root { color-scheme: light; /* toàn bộ theme token light */ }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { color-scheme: dark; /* toàn bộ theme token dark */ }
}
[data-theme="dark"] { color-scheme: dark; /* toàn bộ theme token dark */ }
[data-theme="light"] { color-scheme: light; /* toàn bộ theme token light */ }
```

Mọi token **phi-màu** (space/radius/font/cỡ chữ/line-body) khai đúng một lần ở `:root`;
mọi token **màu** phải có mặt ở **cả ba** khối theme — thiếu một là lỗi, không phải "kế thừa".
`color-scheme` bắt buộc đi cùng mỗi khối để control native (scrollbar, select, caret) đổi theo.

## 3. Mười hai primitive (`apps/desktop-ui/src/ui/`)

`Button`, `IconButton`, `TextInput`, `Select`, `Switch`, `Field` (label + hint + error),
`Badge`, `Card`, `Tabs`, `Dialog`, `Table`, `StateView` (loading / empty / error trong một API).

Bắt buộc chung:
- Cao 32 px cho control một dòng (28 px cho biến thể `sm`), cùng `--theme-radius-sm`, cùng border 1 px
  → **sibling geometry parity**: control đứng cạnh nhau trong một hàng phải cùng chiều cao, cùng bo góc.
- `:focus-visible` dùng `outline: 2px solid var(--theme-focus); outline-offset: 2px`.
- `disabled` giảm opacity 0.55, giữ nguyên kích thước (không nhảy layout).
- Motion chỉ trên `transform`/`opacity`, tự tắt dưới `prefers-reduced-motion`.
- Chữ tiếng Việt: `line-height: var(--theme-line-body)` (1.45) ở mọi primitive có text nhiều dòng;
  không đặt line-height < 1.35 ở bất kỳ đâu.
- Chuỗi dài: cột text dùng `min-width: 0` + truncate; control/badge cuối hàng đặt `flex-shrink: 0`
  để tiêu đề nhiều từ không bị ép thành cột một chữ.

## 4. Phạm vi chuyển đổi bắt buộc

Các component hiện có còn hex literal phải chuyển sang theme token/primitive, **không đổi hành vi**:
`src/components/agents/AgentStreamPanel.tsx`, `src/components/agents/QuickChatBox.tsx`,
`src/components/workspace/EvidenceTab.tsx`, `src/components/workspace/IsoCaseForm.tsx`,
`src/components/workspace/ScriptDiffViewer.tsx`, `src/components/explorer/TestTree.tsx`.
Mọi chỗ đang dùng tên cũ (`var(--surface-canvas)`…) phải đổi sang `--theme-*` theo bảng ánh xạ §0.

## 5. Cổng kiểm chứng của F-070

1. `npm run typecheck` và `npm run build` trong `apps/desktop-ui` — xanh.
2. `node scripts/check-tokens.mjs` (script mới, trong `apps/desktop-ui`):
   - quét `src/**/*.{ts,tsx,css}` trừ `src/styles/tokens.css`, fail nếu gặp `#hex`, `rgb(`, `hsl(`;
   - fail nếu bất kỳ custom property nào bắt đầu bằng `--` nhưng **không** phải `--theme-`
     (ở mọi file trong `src/`), và fail nếu `var(--…)` nào không phải tên `--theme-*`;
   - parse `tokens.css`, xác nhận đủ **mọi** token màu ở §2 trong cả ba khối theme, và mỗi token
     phi-màu có đúng một định nghĩa ở `:root`;
   - tính tương phản WCAG và fail nếu < 4.5:1 cho: `fg-1|fg-2` trên `bg-canvas|bg-panel|bg-inset`;
     `fg-1` trên `accent-soft`; `accent-fg` trên `accent`; `danger|warning|success` trên `bg-panel`
     (và trên nền `*-soft` tương ứng) — ở **cả light và dark**;
   - in bảng tỉ lệ đo được để dán vào báo cáo.
3. Bằng chứng hình: ảnh chụp 1440 px và 1024 px, cả light và dark, của màn hình dùng primitive
   (Settings dialog là màn hình đại diện). Nếu không render được, báo cáo ghi rõ "visual unverified".

## 6. Ngoài phạm vi F-070

Shell rail/topbar, route settings, Ctrl/Cmd+K, Configuration Center 5 mục, đo UX trước–sau
thuộc F-071/F-072/F-073 — các đợt P6.2–P6.4. F-070 chỉ giao theme token + primitive + chuyển hoá
component hiện có, giữ nguyên bố cục và hành vi 3 pane (ADR-014).
