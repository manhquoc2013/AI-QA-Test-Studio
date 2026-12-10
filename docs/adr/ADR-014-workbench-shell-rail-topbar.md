# ADR-014 — Shell workbench: rail 56px + topbar 48px + 3 pane, Settings là popup

**Status:** Accepted · **Module:** M-020 (F-071) · **Supersedes:** §8 câu "chia thành 3 cột rõ ràng" và F-023 AC-1

## Context

§8 của đặc tả và F-023 AC-1 khẳng định cửa sổ chỉ có đúng ba cột với chuỗi grid cứng
(`280px 1fr 340px`), và `apps/desktop-ui/tests/app_shell.test.ts` kiểm đúng chuỗi đó. P6 thêm năm
bề mặt cấu hình (system, model, reasoning, MCP, skill) và nhu cầu thấy project/health ở mọi màn hình.
Không có chỗ nào trong ba cột hiện tại để mở các bề mặt đó mà không biến workspace thành một trang
cuộn dài.

## Decision

1. Shell mới = **rail 56px** (Dự án · Lượt chạy · Hiện vật · Tiện ích · Cấu hình) + **topbar 48px**
   (tên app, project switcher, nút Cấu hình, health pill) + **đúng ba pane** giữ nguyên vai trò
   (Test Explorer 280 · Workspace 1fr · Agent Stream 340). Container khoá `100vh`, `overflow:hidden`,
   mỗi pane tự cuộn.
2. **Settings là popup**, không phải cột thứ tư và không phải route chiếm workspace: overlay + dialog
   tối đa 880×720, nav mục bên trái, nội dung bên phải, đóng bằng Esc/nút/backdrop, focus trap.
3. Token nằm một chỗ: `apps/desktop-ui/src/styles/tokens.css` (role màu, spacing 4px, radius, type ramp
   line-height 1.45 cho tiếng Việt). Component không dùng hex trực tiếp.
4. Responsive: ≤1200px pane 240/300; ≤1024px ẩn inspector; ≤760px ẩn rail + explorer, topbar phủ hết.
   Cửa sổ desktop tối thiểu 1100×720 (đặt trong `tauri.conf.json` ở M-020/F-071).
5. Test app shell được **viết lại** theo hợp đồng mới (AC-1'), không xoá: nó kiểm rail, topbar, ba pane,
   `100vh`, token được import, và popup settings.

## Consequences

- F-023 AC-1 được thay bằng AC-1'; các AC còn lại (pane độc lập, tab, stream, chat) giữ nguyên.
- M-020/F-070 chịu trách nhiệm chuyển các component pane hiện có sang token; đến lúc đó app chạy một
  theme sáng. Bật dark chỉ là thêm block `prefers-color-scheme` vào tokens.css sau khi component đã
  dùng token — cố tình chưa bật để không tạo màn hình chữ tối trên nền tối.
- Command palette (Ctrl/Cmd+K) và project switcher thật thuộc M-020/F-071, không phải P6.0.

## Alternatives rejected

- **Settings là modal nhưng vẫn giữ nguyên 3 cột tuyệt đối**: mở được nhưng mất rail/topbar nên không
  có chỗ hiển thị project/health; người dùng phải nhớ cấu hình nằm ở đâu.
- **Settings là cột thứ tư**: workspace còn ~500px ở 1440, không đủ cho bảng test/evidence.
- **Settings là route chiếm workspace**: đóng/mở làm mất ngữ cảnh đang xem, và không so sánh được
  giá trị kế thừa với màn hình đang chạy.
