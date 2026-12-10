# ADR-001 — Accessibility tree là biểu diễn trang duy nhất cho agent

**Status:** Accepted
**Date:** 2026-12-10 (ghi nhận tệp); quyết định có hiệu lực từ đặc tả v2.0.0 §6.1 và landed ở M-006/F-019
**Deciders:** project lead (§13 quyết định *giới hạn `max_nodes ≤ 150`*); thực thi bởi M-006, M-010
**Scope:** `services/agent-orchestrator/app/browser/a11y_snapshot.py`; mọi tool MCP trả cấu trúc trang; evidence snapshot.

## Context

Agent phải "nhìn" trang để sinh và sửa test. `outerHTML` của một trang SPA điển hình phình lên hàng
chục nghìn token, chứa `script`/`style`/node ẩn và toàn bộ layout noise; gửi nó vào LLM vừa đắt vừa
làm loãng tín hiệu. Mặt khác các bước test và bộ self-healing (ADR-004) cần **tham chiếu ổn định**
tới từng phần tử để mô tả hành động và so sánh locator cũ/mới.

Đặc tả §6.1 chốt hướng: chỉ trích các node tương tác hoặc có ngữ nghĩa, gán mã `[e1]`, `[e2]`, …;
§13 bổ sung giới hạn `max_nodes ≤ 150` và quy tắc chỉ mở Iframe/Shadow DOM khi bước test nhắm đúng
vùng.

## Decision

1. **Nguồn sự thật là Playwright accessibility snapshot.** Không tồn tại serializer DOM nào khác
   trong đường đi tới prompt; `flatten_snapshot()` (`a11y_snapshot.py:70`) là cửa duy nhất biến cây
   thô thành thứ agent đọc.
2. **Schema node cố định:** `A11yNode{ref, role, name, value, depth, parent_ref}`
   (`a11y_snapshot.py:29-36`). `ref` gán theo DFS pre-order trong **một** snapshot — ổn định trong
   phạm vi snapshot đó, không phải định danh toàn cục.
3. **Chỉ giữ node có thông tin:** `if role or name or value` (`a11y_snapshot.py:115`). Chuỗi wrapper
   không tên với role `generic`/`none`/`presentation`/`group` bị collapse, nên một `<div>` bọc
   không tốn node nào (`PASS_THROUGH_ROLES`, dòng 26).
4. **Trần 150 node** (`DEFAULT_MAX_NODES = 150`, dòng 19). Khi vượt, trả `truncated: true` (dòng
   116-118) và `render_compact()` in `[truncated at N nodes]` (dòng 141-142) — **không bao giờ cắt
   im lặng**, vì agent phải biết nó đang thiếu phần cuối trang.
5. **Vùng đục (iframe/shadowroot) đóng mặc định** (`OPAQUE_SCOPE_ROLES`, dòng 22), chỉ mở khi caller
   truyền `include_iframes` hoặc `target_roles` (§13).
6. **Cùng một dạng rút gọn** được dùng cho ba đích: prompt của agent, `a11y_snapshot.json` trong gói
   bằng chứng (§6.3), và đầu vào chấm điểm ứng viên locator của heal loop (§6.2).

## Consequences

- Ngân sách token mỗi snapshot có trần xác định; prompt không còn phụ thuộc kích thước DOM thật.
- `ref` ổn định cho phép mô tả hành động (`click [e12]`) và đối chiếu trước/sau khi heal mà không
  cần HTML.
- **Cái giá:** phần tử bấm được nhưng không có role/name/value (div gắn `onclick`, canvas, icon
  không aria-label) **không xuất hiện** trong snapshot. Đây là lý do accessibility của ứng dụng
  đích là điều kiện chất lượng của chính công cụ: thiếu accessible name ⇒ test không sinh được.
- UI dựng bằng canvas/webgl không biểu diễn được bằng a11y tree; phải xử lý bằng đường khác
  (vision/screenshot) và hiện **ngoài** phạm vi quyết định này.

## Alternatives rejected

- **Gửi `outerHTML` đầy đủ:** token không giới hạn, node ẩn gây nhiễu, và không có tham chiếu ổn
  định để heal.
- **Chỉ ảnh chụp + vision:** không có `ref` để chấm điểm locator, không tái lập được, chi phí cao
  hơn trên mỗi bước.

## Sources

- `docs/MASTER_SPECIFICATION.md` §6.1 (cây a11y), §6.3 (evidence store), §13 (`max_nodes ≤ 150`).
- `services/agent-orchestrator/app/browser/a11y_snapshot.py:1-26, 70-131`.
- `services/agent-orchestrator/tests/test_a11y_snapshot.py`.
- ADR-003 (biên giới: không HTML thô vào LLM), ADR-004 (heal dùng chính cây này).

## Ghi chú biên soạn

Không có bản gốc ADR-001 trên đĩa trước 2026-12-10. Tệp này được dựng lại từ đặc tả §6.1/§13 và
code đang cưỡng chế quyết định; **không có quyết định kỹ thuật mới nào được đưa ra ở đây**. Nếu
sau này đổi trần 150, đổi schema node hoặc mở iframe mặc định, sửa tệp này bằng một ADR kế tiếp.
