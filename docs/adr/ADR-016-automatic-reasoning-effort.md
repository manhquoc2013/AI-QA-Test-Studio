# ADR-016 — Mức suy nghĩ do hệ thống tự chọn theo độ phức tạp của task, người dùng không cấu hình

**Status:** Accepted · **Module:** M-017 (F-061..F-063)

## Context

Adapter hiện chỉ gửi `temperature: 0.0` và `max_tokens`; không có tham số effort. Người dùng không nên
phải hiểu "reasoning effort" để chạy một test; chọn sai làm tăng chi phí hoặc giảm chất lượng. Cần một
quyết định tất định, giải thích được, không phát sinh thêm lời gọi model.

## Decision

1. Mỗi step được chấm điểm phức tạp **cục bộ** từ tín hiệu rẻ: độ dài prompt, số item ngữ cảnh, số tool
   bắt buộc, loại artifact, dấu hiệu mơ hồ, task class (quick/generation/analysis/healing), số lần retry.
   Không gọi model để phân loại.
2. Điểm 0..100 map sang `minimal | low | medium | high`; mức này thành `reasoning_effort` nếu provider
   khai báo hỗ trợ (adapter `supports_reasoning_effort`), ngược lại chỉ dùng `max_tokens` multiplier.
3. **Không có lựa chọn người dùng** (không auto/fixed/off trong UI). UI chỉ hiển thị một dòng thông tin
   "Tự động theo độ phức tạp của task". Biến môi trường `QA_REASONING_DISABLED` chỉ là kill switch vận hành.
4. Escalation tối đa một bậc khi retry; không hạ mức giữa task; quyết định ghi vào
   `AgentRuntime.reasoning_decisions` để giải thích.
5. Thực thi P6.0: module `app/agents/complexity.py` + adapter nhận `reasoning_effort`; ScriptedLLM giữ
   nguyên shape call để test cũ không đổi.

## Consequences

- Cùng input → cùng mức (test được); chi phí biên tăng ở bước dài/retry nhưng có trần.
- Provider không hỗ trợ effort vẫn chạy được, chỉ mất phần điều chỉnh sâu.
- Ngưỡng có thể tinh chỉnh bằng dữ liệu vận hành ở M-017 mà không đổi API.

## Alternatives rejected

- **Người dùng chọn mức**: trái yêu cầu và buộc người dùng hiểu khái niệm nội bộ.
- **LLM tự phân loại**: thêm một lời gọi và không tất định.
- **Đổi temperature theo mức**: phá tính tất định 0.0 mà Q-03 và test đang dựa vào.
