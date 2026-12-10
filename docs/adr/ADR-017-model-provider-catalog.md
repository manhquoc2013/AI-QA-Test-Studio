# ADR-017 — Danh mục nhà cung cấp model: preset dropdown + endpoint tùy chỉnh, cùng một bản ghi

**Status:** Accepted · **Module:** M-016 (F-057/F-058)

## Context

Adapter OpenAI-compatible đã chạy được với OpenAI, DeepSeek, Claude gateway và Ollama qua cấu hình
(Q-03). Người dùng cần chọn nhà cung cấp mà không phải nhớ base URL, nhưng vẫn phải thêm được gateway
nội bộ hoặc endpoint tự dựng. Không được lưu API key thô.

## Decision

1. Một catalog preset: OpenAI, Anthropic, Google Gemini, Azure OpenAI, OpenRouter, Ollama (local) và
   **Tùy chỉnh (OpenAI-compatible)**. Preset chỉ điền trước form; lưu xuống là cùng một record
   `{name, baseUrl, model, secret_ref, timeout, retry}`.
2. Chọn qua dropdown; model là free text kèm gợi ý của preset; base URL sửa được.
3. Validate trước khi lưu: URL hợp lệ, **https bắt buộc** trừ localhost/127.0.0.1/`*.local`; không
   nhúng user:password, query hay fragment; phải có path API (thường `/v1`); preset hosted bắt buộc API
   key, Ollama local thì không.
4. API key đi qua `$secret` (ADR-015): `keyring://` mặc định, `env://` cho CI. "Kiểm tra kết nối" là
   one-shot bounded (5 s) trả taxonomy AUTH/HTTP_4xx/TIMEOUT/TLS/DNS, không echo key.
5. Map role → provider/model (5 role hiện có) là dữ liệu của M-016/F-059; runtime dựng client qua factory
   (F-060), không đọc env trực tiếp.

## Consequences

- P6.0 giao catalog + validate + form trong popup; lưu/kiểm tra thật thuộc M-015/M-016 (nút bị vô hiệu
  kèm giải thích cho đến lúc đó).
- Preset chỉ là gợi ý model; danh sách model không phải nguồn chân lý, người dùng luôn nhập được tên khác.

## Alternatives rejected

- **Chỉ nhập base URL thô**: dễ sai path/thiếu `/v1`, không có gợi ý model.
- **Danh sách provider đóng**: không thêm được gateway nội bộ.
