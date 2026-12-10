# ADR-003 — Không HTML/DOM thô đi qua biên giới mô hình

**Status:** Accepted
**Date:** 2026-12-10 (ghi nhận tệp); quyết định có hiệu lực từ đặc tả v2.0.0 §6.1, §7.1, landed ở M-004/F-011 và M-006
**Deciders:** project lead (§6.1 *"Thay vì gửi toàn bộ `outerHTML`…"*, §13 Q-06)
**Scope:** mọi điểm gửi chuỗi tới LLM trong `services/agent-orchestrator`; seam MCP `snapshot`; evidence.

## Context

ADR-001 chọn cây accessibility làm *biểu diễn*. Nhưng một quyết định về biểu diễn không tự cưỡng
chế được gì: bất kỳ ai thêm một field `html`, một `page.content()`, hay một chuỗi lỗi có markup vào
prompt đều phá vỡ nó. Cần một luật ở **biên giới tiết lộ** — luật mà một test đỏ lên khi bị vi phạm.

## Decision

**HTML/DOM thô không bao giờ đi qua biên giới mô hình.** Cụ thể:

1. Thứ duy nhất model đọc về trang là cây a11y đã rút gọn, render bằng `render_compact()`
   (`browser_coder.py:6` — *"the ONLY thing the model sees — 0 byte HTML"*).
2. **Seam MCP** trả dict đã rút gọn (`{"nodes": [...], "truncated": bool, "visited": n}`), không
   trả `outerHTML`; binding nào trả cây thô thì bị `flatten_snapshot` rút gọn ngay tại seam
   (`browser_coder.py:281-294`, `playwright_binding.py:443-446`).
3. **Chống buôn lậu markup qua văn bản tự do:** mọi trường free-text (tên phần tử, mô tả bước) đi
   qua `_HTML_TAG` (`browser_coder.py:52, 367-382`) — một accessible name chứa `<script>` cũng
   không vào prompt được.
4. **Bằng chứng cũng không lưu HTML cho LLM:** `a11y_snapshot.json` là cây rút gọn (§6.3); `html`
   không phải một phần của evidence contract.
5. **Điểm thất bại phải nhìn thấy được:** test `tests/test/test_mcp_runner_client_snapshot.py` khẳng
   định chỉ dict rút gọn được đi qua seam. Thêm một đường trả HTML là test đó đỏ, không phải một
   cuộc thảo luận.

## Consequences

- Ngân sách prompt ổn định và tái lập được (NFR-1); không có đường nào để một trang lớn làm nổ
  context window.
- Prompt injection qua markup trong DOM trở nên khó hơn: model không thấy thẻ, và thẻ bị lọc khỏi
  text.
- **Cái giá:** model mất khả năng đọc những thứ chỉ tồn tại trong markup — inline script, hidden
  input, cấu trúc CSS. Các luồng phụ thuộc chúng phải mô hình hoá bằng dữ liệu test (M-012) hoặc
  mở rộng cây a11y có kiểm soát, không bằng cách nới luật này.
- Người viết binding mới (browser khác Playwright) phải tự rút gọn về cùng schema trước khi trả về.

## Alternatives rejected

- **Cho phép HTML "chỉ khi cần debug":** không có cửa sổ nào kiểm soát được; một lần là đủ để log
  hoặc prompt giữ bí mật nằm trong markup.
- **Rút gọn bằng heuristic HTML (bỏ thẻ, giữ text):** mất role/name nên mất luôn khả năng sinh
  locator; kết quả là cây a11y nhưng tệ hơn.

## Sources

- `docs/MASTER_SPECIFICATION.md` §6.1, §6.3, §7.1 (masking ở cùng biên giới).
- `services/agent-orchestrator/app/browser/browser_coder.py:52, 281-294, 367-382`;
  `playwright_binding.py:443-446`; `a11y_snapshot.py:1-12`.
- `services/agent-orchestrator/tests/test/test_mcp_runner_client_snapshot.py`.
- ADR-001 (biểu diễn được chọn), ADR-006 (che bí mật trước cùng lời gọi).

## Ghi chú biên soạn

Không có bản gốc ADR-003 trên đĩa trước 2026-12-10; module docstring của `a11y_snapshot.py` đã trích
`ADR-003` từ trước. Tệp dựng lại từ code đang cưỡng chế luật. Nới luật này (ví dụ cho phép HTML có
kiểm soát) bắt buộc một ADR kế tiếp.
