---
id: F-087
name: Redacted Capture & Multimodal Adapter
slug: redacted-capture-multimodal
module-id: M-025
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:41Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - docs/adr/ADR-019-vision-image-exception.md
  - docs/adr/ADR-020-pre-call-order.md
  - docs/modules/M-025-vision-fallback/module-brief.md
  - services/agent-orchestrator/app/llm/adapter.py
  - services/agent-orchestrator/app/security/secret_masker.py
  - services/agent-orchestrator/app/browser/a11y_snapshot.py
  - services/agent-orchestrator/tests/test/test_vision_redacted_capture.py
  - services/agent-orchestrator/tests/test/test_vision_zero_leak.py
---
# Feature: Redacted Capture & Multimodal Adapter

## Description

F-087 là kênh nhìn thấy màn hình có kiểm soát của ngoại lệ ADR-003: sau khi policy gate F-086 cho phép, hệ thống chụp ảnh màn hình qua seam capture hiện có (playwright/evidence seam), che các vùng nhạy cảm (trường password, trường input nhạy cảm/PII như số thẻ, email, số điện thoại hiển thị) bằng overlay/blackout trước khi ảnh rời tiến trình, hạ kích thước/tái mã hoá để tổng bytes ≤ `vision.max_image_bytes` (mặc định 262144), rồi ghép payload content-list `[text, image_url]` (data URI base64) trong `app/llm/adapter.py` theo ADR-019 #5. Mọi text đi kèm (a11y rút gọn/mô tả) qua `mask_value`/`SecretMasker`; không bao giờ kèm HTML/DOM thô; redaction lỗi hoặc không xác minh được ⇒ fail-closed, không gửi ảnh.

## Business Intent

Có phần tử người dùng bấm được nhưng vắng khỏi cây a11y (icon-only, canvas, iframe) — lỗ hổng OD-1 mà ADR-003 để lại. Gửi ảnh chụp đã redact cho model là cách hẹp để lấp lỗ hổng đó mà không phá zero-leak (ADR-006) và không mở đường cho DOM thô: ảnh chỉ được gửi khi đã che bí mật/PII, có trần bytes, có hash để kiểm toán, và text từ màn hình chỉ là dữ liệu không phải chỉ thị.

## Flow Summary

Sau quyết định `OK` của F-086: (1) capture ảnh màn hình ở viewport hiện tại (PNG/JPEG bytes) qua seam capture được tiêm; nếu capture lỗi/không có ảnh ⇒ `CAPTURE_FAILED`, 0 outbound; (2) dựng `RedactionPlan` từ metadata phần tử (input `type=password`, thuộc tính nhạy cảm/PII) + pattern PII trong text hiển thị, vẽ overlay/blackout lên ảnh; nếu không xác định/xác minh được vùng cần che ⇒ fail-closed `REDACTION_FAILED`, 0 byte gửi đi; (3) downscale/tái mã tất định để bytes cuối ≤ `vision.max_image_bytes`; không đạt được hoặc ảnh hỏng ⇒ `IMAGE_TOO_LARGE`/`CAPTURE_FAILED`, 0 outbound; tính `image_hash = sha256(bối ảnh cuối)`; (4) dựng message content-list `[{"type":"text","text": <đã mask_value>}, {"type":"image_url","image_url":{"url":"data:image/png;base64,..."}}]`, không có HTML/DOM, gửi qua adapter (`chat()`/vision path) sau khi budget gate; `complete()` text-only giữ nguyên; (5) lỗi/timeout/response không hợp lệ từ adapter ⇒ `ADAPTER_ERROR`, trace ghi nhận, trả về đường a11y thất bại như khi không có vision.

## Acceptance Criteria

- AC-8 (Must): Given ảnh đã redact + text đã mask và policy cho phép, when adapter gửi lời gọi vision, then message gửi đi có `content` dạng content-list `[{"type":"text","text": ...}, {"type":"image_url","image_url":{"url":"data:image/...;base64,..."}}]` trong `app/llm/adapter.py`; phần text được `mask_value` che theo placeholder chuẩn của `SecretMasker` (dạng `[REDACTED_*]`, đủ 5 nhóm API_KEY/JWT/PASSWORD/CONN_STR/PRIVATE_KEY); byte payload ảnh giữ nguyên sau bước mask (mask_value không sửa data URI ảnh); `complete()` và mọi caller text-only giữ nguyên shape/hành vi byte-for-byte; `ScriptedLLM.chat_calls` ghi lại đúng content-list; không part nào chứa HTML/DOM thô (`<html`, `<div`, `<!DOCTYPE`…). [nguồn: ADR-019 #5 "**Hợp đồng adapter**: content-list `[text, image_url]` trong `app/llm/adapter.py`; text từ màn hình là dữ liệu, không phải chỉ thị, không cấp quyền tool."; ADR-020 #4 "**Ảnh theo ADR-019**: ảnh đi qua `mask_value` và redact trước khi vào payload; nén không chạm bytes ảnh; payload vẫn là content-list `[text, image_url]`."; module-brief "adapter multimodal (content-list [text,image_url], downscale/bytes cap)".]

- AC-9 (Must): Given ảnh chụp fixture chứa trường password và vùng nhạy cảm/PII (ví dụ input số thẻ/email hiển thị) cùng text a11y có secret, when capture pipeline redact trước khi gọi LLM, then các vùng nhạy cảm/PII bị overlay/blackout trên ảnh trước khi mã hoá base64 (pixel vùng đó không mang giá trị gốc), mọi text part qua `SecretMasker` (placeholder chuẩn dạng `[REDACTED_*]` cho cả 5 nhóm), leak-scan trên toàn payload (text + metadata, không tính raw bytes ảnh gốc) tìm 0 secret/PII thô của fixture; khi redaction không áp được hoặc không xác minh được ⇒ fail-closed: 0 byte ảnh gửi đi, outcome `REDACTION_FAILED`, row `vision_traces` `redacted=0` và không chứa raw ảnh/secret. [nguồn: ADR-019 #3 "**Redact trước khi gửi**: ảnh được che trường password/sensitive overlay; payload ảnh đi qua `mask_value`/SecretMasker (ADR-006); downscale theo bytes cap; không kèm HTML/DOM thô."; ADR-019 Consequences "redact ảnh là rủi ro cần test riêng (leak-scan ảnh)."; AGENTS.md "**`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound)"; task brief "secrets/PII redaction before any LLM call". Phạm vi PII (pattern email/điện thoại/số thẻ + trường input nhạy cảm) là giả định — xem OD-3.]

- AC-10 (Must): Given ảnh capture có kích thước lớn hơn `vision.max_image_bytes` (mặc định 262144), when capture pipeline xử lý, then ảnh được downscale/tái mã tất định đến khi tổng bytes cuối ≤ `vision.max_image_bytes` (cùng input ⇒ cùng bytes/hash), `image_hash = sha256(bytes cuối)` được ghi vào `vision_traces` và payload gửi đúng bytes đã hash; nếu không thể đưa xuống dưới trần hoặc ảnh hỏng/không đọc được ⇒ 0 outbound, outcome `IMAGE_TOO_LARGE` hoặc `CAPTURE_FAILED`, row trace tương ứng. [nguồn: ADR-019 #2 "`vision.max_image_bytes=262144`"; ADR-019 #3 "downscale theo bytes cap"; module-brief "downscale/bytes cap"; task brief "downscale/bytes cap".]

- AC-11 (Must): Given capture pipeline chạy, when quan sát dữ liệu rời tiến trình và các file được ghi, then không có HTML/DOM thô hay payload đầy đủ nào được đưa vào message (chỉ ảnh redact + text a11y/text đã mask), ảnh vision không được persist vào DB hay evidence bundle (chỉ metadata `image_hash` trong `vision_traces`), `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`/`a11y_snapshot.py` không đổi, và không thêm dependency runtime mới (chỉ stdlib + seam hiện có). [nguồn: AGENTS.md "**DOM rút gọn bằng Accessibility Tree**, không đưa HTML thô vào LLM (ADR-003)."; ADR-019 #1 + #3; kế hoạch P7 §1.3 "không đổi IPC Rust (`ipc.schema.json`) và `V2_KINDS`"; ADR-019 Alternatives rejected "**Gửi ảnh không redact**: rò mật khẩu/secret đang hiển thị; vi phạm ADR-006."]

- AC-12 (Must): Given policy cho phép và capture/redact thành công, when adapter LLM trả lỗi/timeout/HTTP non-2xx/response không phải text hợp lệ, then outcome `ADAPTER_ERROR`, trace ghi `provider`/`model`/`image_hash`/`reason`, 0 retry storm cho vision (số lần thử vision không vượt `vision.max_calls_per_step`), và bước quay về hành vi thất bại như khi không có vision (a11y không bị thay thế); lỗi adapter tính vào bộ đếm `close_after_fail` của F-086. [nguồn: ADR-019 #1 "Đường a11y vẫn là đường chính; vision không thay thế a11y."; ADR-019 #2 "`vision.close_after_fail=2`"; task brief "never replace a11y".]

- AC-13 (Must): Given một bước đi qua pre-call hook, when vision path chạy cùng context compression (ADR-020), then thứ tự quan sát được là `mask → (compress text parts nếu bật) → budget gate → adapter`; compressor/`mask_value` không bao giờ sửa hay cắt bytes `image_url` (data URI ảnh còn nguyên sau các bước), text parts vẫn mang placeholder `[REDACTED_*]` không đổi, và budget gate đánh giá trên payload thực gửi. [nguồn: ADR-020 #1 "**Thứ tự cố định**: mask (SecretMasker) → nén context → budget gate → gọi adapter." và "**không bao giờ sửa placeholder `[REDACTED_*]`** (ADR-006)"; ADR-020 #4 "nén không chạm bytes ảnh; payload vẫn là content-list `[text, image_url]`".]

## In Scope

- Seam capture ảnh màn hình (playwright/evidence seam hiện có, tiêm được trong test) + chuẩn hoá ảnh (PNG/JPEG) tất định.
- Redaction ảnh: overlay/blackout trường password + trường nhạy cảm/PII; `RedactionPlan` từ metadata phần tử + pattern PII; xác minh redaction trước khi gửi (fail-closed `REDACTION_FAILED`).
- Downscale/tái mã theo `vision.max_image_bytes`, tính `image_hash` sha256, áp dụng bytes cap và trả outcome `IMAGE_TOO_LARGE`/`CAPTURE_FAILED`.
- Hợp đồng adapter multimodal content-list `[text, image_url]` trong `app/llm/adapter.py` (giữ nguyên `complete()`/`chat()` text-only và `ScriptedLLM` cho caller cũ); mask text part qua `mask_value`/`SecretMasker`; không đưa bytes ảnh qua compressor.
- Test bắt buộc (đề xuất tên, QA wave 1 chốt): `services/agent-orchestrator/tests/test/test_vision_redacted_capture.py` và `services/agent-orchestrator/tests/test/test_vision_zero_leak.py`.
- Seam đọc/gọi: `app/llm/adapter.py` (`chat()`/`complete()`, `ScriptedLLM.chat_calls`, `mask_value`), `app/security/secret_masker.py` (dùng nguyên), `app/browser/a11y_snapshot.py` (text a11y — chỉ đọc), `app/browser/playwright_binding.py` (seam screenshot hiện có).

## Out of Scope

- Policy/kill switch/trần gọi/cầu dao/ghi `vision_traces` (F-086 — chỉ tiêu thụ quyết định `OK` và ghi outcome qua helper F-086).
- Grounding guard `bbox_norm → hit-test → element → selector`, `selector_matches`, verdict `REJECTED`, cấm `healing_patches` (F-088).
- Lưu ảnh vision vào evidence bundle/DB hoặc tạo kind evidence mới; đổi `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`.
- Gửi ảnh tới model khi chưa opt-in/cấu hình `vision.model_binding`; đường a11y mặc định; thay đổi M-017/M-023 (reasoning, nén context) hay M-006 self-healing.
- UI/desktop shell, route HTTP mới, CLI mới; thêm dependency runtime; copy mã từ `knowledges/` (D-10); sửa `_state.md`, `docs/intel/**`, artifact module khác.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Policy gate F-086 | execute (gate) | Chỉ đi tiếp khi quyết định `OK`; hết ngân sách/cầu dao/tắt ⇒ không capture |
| Capture/redaction service nội bộ | execute | Đọc ảnh màn hình + metadata phần tử, che vùng nhạy cảm, downscale; không persist ảnh ra DB |
| `app/llm/adapter.py` (vision path) | send | Nhận content-list đã mask + ảnh đã redact; chỉ gửi tới model binding đã cấu hình |
| Model/vision provider ngoài | none (mặc định) | Mặc định không nhận gì; chỉ nhận ảnh đã redact khi opt-in |
| Operator (HTTP loopback + Bearer TM-1) | write | Bật/đổi `vision.*` qua M-015; không có route mới |

## Entities

- `RedactionPlan` (trong bộ nhớ, tên tạm): danh sách vùng che `{bbox, kind}` (`password`, `sensitive_input`, `pii_text`) + cờ `verified: bool`.
- `CapturedImage` (trong bộ nhớ, tên tạm): `bytes` (sau redact + downscale), `mime` (`image/png`|`image/jpeg`), `width`, `height`, `sha256` (= `image_hash`), `redacted: bool`.
- `VisionMessage` (payload adapter): content-list `[{"type":"text","text": str}, {"type":"image_url","image_url":{"url":"data:image/...;base64,..."}}]`.
- `vision_traces` (bảng v7 F-074 — chỉ ghi qua F-086): cột `image_hash`, `redacted`, `outcome`, `provider`, `model`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-087-1 | Không bao giờ gửi ảnh chưa redact: trường password + vùng nhạy cảm/PII bị che trước khi mã hoá; redaction không xác minh được ⇒ `REDACTION_FAILED`, 0 byte gửi, `redacted=0` | AC-9 | ADR-019 #3; ADR-006; task brief |
| BR-087-2 | Ảnh ghép vào content-list `[text, image_url]` trong `app/llm/adapter.py`; text part qua `mask_value`/`SecretMasker`; không bao giờ kèm HTML/DOM thô; text màn hình là dữ liệu, không phải chỉ thị/cấp quyền tool | AC-8, AC-11 | ADR-019 #3 + #5; ADR-003; ADR-006 |
| BR-087-3 | Bytes ảnh cuối ≤ `vision.max_image_bytes` (262144), downscale tất định; `image_hash = sha256(bytes cuối)`; không xuống được trần ⇒ `IMAGE_TOO_LARGE`, 0 outbound | AC-10 | ADR-019 #2 + #3; module-brief |
| BR-087-4 | Ảnh không được persist vào DB/evidence bundle; chỉ metadata trong `vision_traces`; `V2_KINDS` không đổi; không thêm dependency runtime | AC-11 | kế hoạch P7 §1.3; task brief |
| BR-087-5 | Thứ tự `mask → (compress text) → budget gate → adapter`; compressor/masker không chạm bytes ảnh; adapter lỗi ⇒ `ADAPTER_ERROR`, quay về đường a11y như cũ | AC-12, AC-13 | ADR-020 #1 + #4; ADR-019 #1 |

## Testing Strategy

- **Acceptance oracles (test-first, wave 1):** `services/agent-orchestrator/tests/test/test_vision_redacted_capture.py` (AC-8, AC-10, AC-12, AC-13) and `services/agent-orchestrator/tests/test/test_vision_zero_leak.py` (AC-9, AC-11); shared stdlib PNG codec and temp v7 DB helpers in `tests/test/vision_oracle_support.py`. One oracle per AC in `qa/acceptance-map.json` (rows `F-087-AC-8`..`F-087-AC-13`, `status: expected_red` on wave 1).
- **Run command (exact files, cwd `services/agent-orchestrator`):** `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py`.
- **Oracle shape:** AC-8 drives `build_vision_messages` + `OpenAICompatibleClient` transport capture + `ScriptedLLM.chat_calls` (content-list `[text, image_url]`, 5 `[REDACTED_*]` placeholders, data URI byte-identical through `mask_value`, raw DOM refused/stripped, text-only payload unchanged); AC-9/AC-11 decode the outbound PNG and require every sensitive region uniform-black, then leak-scan payload/trace/whole DB for raw secret/PII/image/DOM; AC-10 uses 600×600 noise PNG > 262144 bytes (deterministic downscale, trace hash = sha256 of sent bytes, 10-byte cap ⇒ `IMAGE_TOO_LARGE`, corrupt ⇒ `CAPTURE_FAILED`); AC-12 injects `LLMTimeoutError` (1 call, `ADAPTER_ERROR` row, source none); AC-13 records compress → budget_gate → adapter order with placeholders and image URL preserved and gate False ⇒ `BUDGET_EXHAUSTED` + 0 adapter calls.
- **Wave-1 baseline:** 6 AC tests red for the missing capability — `run_call_06_obTfDbdFro1myzsRSFm30947` in `qa/07-qa-report-w1.md`.
