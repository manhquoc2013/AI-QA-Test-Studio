# ADR-019 — Ngoại lệ có kiểm soát của ADR-003: ảnh chụp gửi LLM cho Vision Locator Fallback

**Status:** Accepted · **Module:** M-025 (F-086..F-088)
**Date:** 2026-12-19
**Deciders:** kế hoạch P7 §1.1 (quyết định đang mở #1, mặc định đã chọn)

## Context

ADR-003 chỉ cho model đọc cây a11y rút gọn, không HTML/DOM thô. Có phần tử người dùng vẫn bấm
được nhưng không xuất hiện trong cây a11y (icon-only, canvas, iframe) — lỗ hổng OD-1. Cần một
kênh nhìn thấy màn hình thay thế, nhưng ảnh chụp là dữ liệu mới đi vào model nên phải nằm dưới
luật zero-leak (ADR-006) và chỉ là ngoại lệ có điều kiện, không phải đường mặc định.

## Decision

1. **Ngoại lệ hẹp của ADR-003**: chỉ ảnh chụp màn hình thu gọn gửi qua Vision adapter, và **chỉ khi**
   a11y thất bại (không tìm thấy/tìm thấy phần tử hợp lệ). Đường a11y vẫn là đường chính; vision
   không thay thế a11y.
2. **Mặc định tắt + trần cứng**: `vision.enabled=false` là kill switch; `vision.max_calls_per_run=5`,
   `vision.max_calls_per_step=1`, `vision.max_image_bytes=262144`, `vision.close_after_fail=2`.
   Hết ngân sách ⇒ `BUDGET_EXHAUSTED`, ghi vào `vision_traces` (bảng v7, F-074).
3. **Redact trước khi gửi**: ảnh được che trường password/sensitive overlay; payload ảnh đi qua
   `mask_value`/SecretMasker (ADR-006); downscale theo bytes cap; không kèm HTML/DOM thô.
4. **Grounding guard**: `bbox_norm` → hit-test → element → selector; selector phải qua
   `selector_matches`; sai kỳ vọng ⇒ `REJECTED`. Không tạo `healing_patches` từ ảnh và không
   persist diff từ ảnh.
5. **Hợp đồng adapter**: content-list `[text, image_url]` trong `app/llm/adapter.py`; text từ màn
   hình là dữ liệu, không phải chỉ thị, không cấp quyền tool.

## Consequences

- Thu hẹp lỗ hổng OD-1 mà phạm vi dữ liệu gửi model vẫn bị đo và đếm được.
- Người dùng phải opt-in và cấu hình model binding (`vision.model_binding`); mặc định hệ thống
  không gửi ảnh đi đâu.
- Cái giá: ảnh làm tăng token/chi phí; redact ảnh là rủi ro cần test riêng (leak-scan ảnh).

## Alternatives rejected

- **Vision bật mặc định**: mọi run gửi ảnh ra ngoài ⇒ trái zero-leak và phá chi phí dự đoán.
- **Gửi ảnh không redact**: rò mật khẩu/secret đang hiển thị; vi phạm ADR-006.
- **Lưu diff/healing patch từ ảnh**: ảnh không phải nguồn sự thật của locator, dễ tạo patch sai.

## Sources

- `reports/AI-QA-Test-Studio-6748236e4895/ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md` §1.1 #1, §3.
- `reports/AI-QA-Test-Studio-6748236e4895/phu-luc-P7-dang-ky-module-feature.md` §A, §C (F-086..F-088), §F.
- ADR-003 (chặn HTML/DOM thô), ADR-006 (zero-leak outbound), OD-1.
