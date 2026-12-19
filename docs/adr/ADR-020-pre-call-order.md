# ADR-020 — Thứ tự pre-call: SecretMasker → nén context → budget gate → adapter

**Status:** Accepted · **Module:** M-023 (F-080), biên giới với M-025/M-029
**Date:** 2026-12-19
**Deciders:** kế hoạch P7 (`reports/AI-QA-Test-Studio-6748236e4895/ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md` §1.1, §2)

## Context

`AgentRuntime` hiện chạy pre-call theo thứ tự: SecretMasker → skill gate → budget gate → adapter
(`services/agent-orchestrator/app/agents/runtime.py:652-763`). P7 thêm hai thứ đặt cùng biên giới:
nén context lossless (F-080) và ảnh đã redact (ADR-019). Thứ tự quyết định bí mật có thể lọt ra
(nếu nén trước mask), placeholder `[REDACTED_*]` có bị sửa không, và budget gate đo trên gì.

## Decision

1. **Thứ tự cố định**: mask (SecretMasker) → nén context → budget gate → gọi adapter. Nén chỉ nhìn
   thấy text đã mask; **không bao giờ sửa placeholder `[REDACTED_*]`** (ADR-006).
2. **Nén là lossless, mặc định tắt**: `context_compression.mode` = `off | lossless`, mặc định `off`;
   không có lossy trong P7. Tắt/thiếu opt-in ⇒ 0 tác dụng (negative control trong test).
3. **Đo được**: mỗi lần nén ghi metrics `tokens_before` / `tokens_after` / `tokens_saved`; budget
   gate đánh giá **sau** nén (trên token thực sự gửi đi), không đánh giá lại trên text gốc.
4. **Ảnh theo ADR-019**: ảnh đi qua `mask_value` và redact trước khi vào payload; nén không chạm
   bytes ảnh; payload vẫn là content-list `[text, image_url]`.
5. **Seam**: module nén nằm trong `app/agents/`; hook pre-call tại `runtime.py`; không đổi
   `reasoning_decisions` (M-017) hay shape call của ScriptedLLM.

## Consequences

- Bí mật đã mask không thể xuất hiện lại qua nén; placeholder giữ nguyên nên leak-scan vẫn đúng.
- Ngân sách token phản ánh chi phí thật sau nén; số đo giải thích được vì sao tiết kiệm.
- Cái giá: nén chạy trong đường nóng mỗi lời gọi — phải tất định và rẻ (không gọi model).

## Alternatives rejected

- **Nén trước mask**: text gốc (có secret) đi qua bộ nén rồi mới mask ⇒ rủi ro rò rỉ qua log/metrics.
- **Tóm tắt lossy**: mất chi tiết điều kiện test, khó kiểm chứng tất định.
- **Budget gate trước nén**: đo token gốc nên từ chối oan các run đã được nén dưới ngưỡng.

## Sources

- `reports/AI-QA-Test-Studio-6748236e4895/ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md` §1.1, §2.
- `reports/AI-QA-Test-Studio-6748236e4895/phu-luc-P7-dang-ky-module-feature.md` §A #4, §C (F-080), §F.
- ADR-006 (SecretMasker zero-leak), ADR-019 (ảnh redact).
