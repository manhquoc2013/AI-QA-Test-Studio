# ADR-018 — TargetAdapter và snapshot-qualified ref cho target phi-web

**Status:** Accepted · **Module:** M-021 (F-074..F-077), M-022 (F-078..F-079)
**Date:** 2026-12-19
**Deciders:** kế hoạch P7 (`reports/AI-QA-Test-Studio-6748236e4895/ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md` §1.1, §3)

## Context

App hiện chỉ kiểm thử web: mọi snapshot là cây a11y của trang web, ref dạng `[eN]` gắn với một
trang đang mở. Mobile (Android/iOS) và desktop app cần cùng khả năng đó nhưng ở nguồn cây khác
(`uiautomator dump`, axe, agent-desktop). ADR-003 cấm HTML/DOM thô đi qua biên giới mô hình; cây
a11y là biểu diễn duy nhất. Đồng thời `ipc.schema.json` và Rust M-005 phải giữ nguyên, không có
phụ thuộc runtime mới (stdlib + SQLite).

## Decision

1. **Port `TargetAdapter` đặt ở Python, `app/targets/`**: `snapshot()`, `act()`, `profiles()`. Web
   là một adapter bọc lại đường a11y hiện có (`app/browser/a11y_snapshot.py`) — không đổi hành vi web.
2. **Envelope `target-snapshot/1`**: cây node rút gọn + `snapshot_id`, `target_kind`, `truncated`,
   `complete`, `app_ref`, `device_ref`. Ref có dạng `@<sid>:eN` — **snapshot-qualified**; adapter
   xác nhận snapshot còn hiệu lực trước khi `act()`.
3. **Lỗi có kiểu, fail-closed**: `STALE_REF` (ref thuộc snapshot cũ/không còn hiệu lực),
   `AMBIGUOUS_TARGET` (nhiều node khớp), `INVALID_ARGS`. Không fallback im lặng sang selector khác.
4. **Adapter ngoài qua allowlist + opt-in**: Android (`adb` + `uiautomator dump`), iOS (`axe`, hoãn
   cuối vì cần runner macOS), Desktop (agent-desktop CLI/MCP, M-022). `targets.enabled` mặc định
   `false`; thiếu opt-in hoặc thiếu công cụ ⇒ lỗi typed, không gọi ra ngoài.
5. **Lưu trữ & bằng chứng**: bảng `target_profiles`, `target_snapshots`, `target_bindings` nằm trong
   **một bước migration `v6→v7` duy nhất** do F-074 land; evidence thêm profile target mới nhưng
   `V2_KINDS` giữ nguyên. Không vision (ADR-019), không Appium runtime.
6. **Không đổi IPC Rust** (`ipc.schema.json` byte-identical) và không thêm phụ thuộc runtime mới.

## Consequences

- Cùng một hợp đồng snapshot/ref cho web, Android, desktop; đổi target không đổi vòng lặp agent.
- Ref gắn snapshot làm lỗi stale hiện rõ và kiểm chứng được thay vì trượt sang phần tử khác.
- Adapter ngoài thất bại là lỗi typed, không phải crash; nhưng người dùng phải bật opt-in và cài
  công cụ tương ứng.
- Cái giá: một lớp Python mới phải giữ envelope ổn định; iOS chờ runner macOS.

## Alternatives rejected

- **Appium runtime đầy đủ**: nặng, thêm phụ thuộc runtime và tiến trình ngoài; P7 chỉ cần adapter mỏng.
- **Ref toàn cục không có snapshot_id**: không phân biệt được ref cũ/mới, không phát hiện stale.
- **Đưa target vào Rust IPC**: phá `ipc.schema.json` byte-identical và mở rộng M-005 ngoài phạm vi.

## Sources

- `reports/AI-QA-Test-Studio-6748236e4895/ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md` §1.1, §2, §3.
- `reports/AI-QA-Test-Studio-6748236e4895/phu-luc-P7-dang-ky-module-feature.md` §A, §C, §E (schema v7).
- ADR-001, ADR-003 (biểu diễn a11y), ADR-006 (mask trước biên giới model).
