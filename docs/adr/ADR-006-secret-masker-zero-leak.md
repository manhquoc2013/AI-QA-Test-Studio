# ADR-006 — `SecretMasker` ở biên giới outbound: zero-leak trước mọi lời gọi LLM

**Status:** Accepted
**Date:** 2026-12-10 (ghi nhận tệp); quyết định có hiệu lực từ đặc tả v2.0.0 §7.1, landed ở M-003/F-005 và hook D-05
**Deciders:** project lead (§7.1, §13 D-05 *pre-call hook bắt buộc*)
**Scope:** `app/security/secret_masker.py`, pre-call hook của `AgentRuntime`, adapter LLM, evidence/artifact/log writer.

## Context

Test target thật được cấu hình bằng secrets: API key, JWT, mật khẩu DB, connection string, private
key. Những chuỗi đó xuất hiện đúng ở những chỗ ta cần gửi cho model: nội dung tài liệu, config, log
lỗi, prompt sinh test, thông báo lỗi transport. Một lần lọt là vĩnh viễn — prompt đã đi, nhà cung
cấp đã nhận. §7.1 vì thế không đặt masking như một tính năng mà như một **điều kiện tiên quyết của
mọi lời gọi**.

## Decision

1. **Masking là một bước bắt buộc trong pre-call hook**, chạy trước gate ngân sách và trước adapter:
   `mask(system)` và `mask(user)` (`runtime.py:146-148`). Hook là đường duy nhất tới model, nên
   "quên mask" không phải một biến thể hợp lệ.
2. **Mask cả ở chỗ thu thập, không chỉ ở chỗ gửi (DD-3).** Văn bản lỗi được mask ngay khi append vào
   danh sách lỗi: lỗi transport (`runtime.py:190-191`), JSON không hợp lệ (`:196`), và cả
   `ValidationError` — nó echo lại input, tức là có thể echo cả secret model vừa copy ra
   (`:200-204`). Retry suffix vì thế cũng đã sạch trước khi được nối vào prompt (`:154-157`).
3. **Năm tên placeholder có định danh, chín họ mẫu.** Tên theo mẫu `REDACTED_<LOẠI>`, in trong ngoặc
   vuông khi xuất hiện trong văn bản: `REDACTED_API_KEY`, `REDACTED_JWT`, `REDACTED_PASSWORD`,
   `REDACTED_CONN_STR`, `REDACTED_PRIVATE_KEY`. Bảng mẫu ở `secret_masker.py:6-14` phủ PEM private
   key, JWT 3 phần, `Bearer`, `sk-`/`ghp_`/`AIza`, chuỗi `Password=`/`Server=`, URL
   `postgres://`/`mysql://`/`mongodb+srv://`, `password|passwd|pwd=`, `secret=`,
   `token|api_key|access_token=`.
4. **Placeholder được tạo ở một chỗ** (`_redacted`, `secret_masker.py:33-34`) — không có chuỗi
   placeholder viết tay rải rác. Mẫu mới **phải** ánh xạ vào một trong năm tên; thêm tên thứ sáu là
   thay đổi contract (test, tài liệu, UI đọc theo tên).
5. **Mask cấu trúc, không chỉ chuỗi:** `mask_value()` đệ quy dict/list/tuple
   (`secret_masker.py:130-141`) cho payload evidence và artifact.
6. **Bí mật không cần đi qua prompt để dùng được.** Tham chiếu gián tiếp (`keyring://`, `env://`)
   được resolve tại lúc dùng (M-012 account/test data), nên transcript chỉ cần một id, không cần
   giá trị. Đây là cách "zero-leak" vẫn giữ được khả năng chạy test thật.

## Consequences

- Không có đường gửi văn bản thô tới provider: mọi entry point (chat, chunk, a11y, log, lỗi) đều
  qua `mask()`.
- Giữ tên placeholder mang lại khả năng chẩn đoán: người đọc vẫn biết "chỗ này là API key" mà không
  biết khoá nào.
- **Cái giá:** regex có false positive — một chuỗi trông giống token bị che, làm log/prompt khó đọc
  hơn; chấp nhận, vì che nhầm rẻ hơn lọt. Định dạng secret mới (ví dụ token của một SaaS lạ) không
  bị che cho tới khi thêm mẫu + test; đó là việc bảo trì định kỳ, không phải việc runtime.
- Văn bản đã mask không replay được vào ứng dụng đích; mọi thứ cần giá trị thật phải đi qua tham
  chiếu (mục 6), không qua transcript.
- Chi phí hiệu năng không đáng kể so với một lời gọi model.

## Alternatives rejected

- **Dựa vào việc nhà cung cấp model "không lưu":** không kiểm chứng được, và log/evidence cục bộ
  vẫn giữ secret.
- **Mask chỉ ở adapter (một chỗ cuối):** bỏ sót mọi thứ được ghi trước đó (log, evidence, patch) và
  bỏ sót vòng retry — chính là khe DD-3.
- **Cho phép secret trong prompt nhưng đánh dấu "sensitive":** provider vẫn nhận chuỗi thô.

## Sources

- `docs/MASTER_SPECIFICATION.md` §7.1, §7.2 (ma trận rủi ro), §13 D-05 (pre-call/post-call hook).
- `services/agent-orchestrator/app/security/secret_masker.py:6-14, 33-34, 121-141`;
  `app/agents/runtime.py:1-10, 146-157, 190-204`.
- `services/agent-orchestrator/tests/test/test_secret_masker.py`.
- ADR-003 (cùng biên giới: cái gì được rời máy), ADR-004 (bằng chứng có thể chứa văn bản đã mask).

## Ghi chú biên soạn

Không có bản gốc ADR-006 trước 2026-12-10 (`AGENTS.md` và `KB-006` đã trích nó). Tệp dựng lại từ
§7.1 và code đang chạy; không có quyết định mới. Thêm placeholder thứ sáu, hoặc đổi ngữ nghĩa
placeholder, cần một ADR kế tiếp.
