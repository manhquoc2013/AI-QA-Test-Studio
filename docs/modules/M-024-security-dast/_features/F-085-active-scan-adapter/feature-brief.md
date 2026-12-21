---
id: F-085
name: Active Scan Adapter
slug: active-scan-adapter
module-id: M-024
status: proposed
classification: local
priority: low
created: 2026-12-19T02:50:32Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/app/security/secret_masker.py
  - services/agent-orchestrator/tests/test/test_active_scan_adapter.py
---
# Feature: Active Scan Adapter

## Description

F-085 là **adapter quét chủ động có khoá kép**, không phải engine nhúng: module chỉ định nghĩa hợp đồng adapter mỏng (`ActiveScanAdapter` + mặc định `NullActiveScanAdapter` vô hiệu) để nối một engine bên ngoài đã được duyệt và xác minh giấy phép ở P7.4, và mọi đường vào active đều bị khoá bởi `security.scan.enabled` **và** `security.scan.active_enabled` (cả hai mặc định `false`), cộng thêm điều kiện công khai/duyệt engine (`ENGINE_UNAVAILABLE`/`ACTIVE_NOT_APPROVED` khi chưa có). Không nhúng proxy MITM, không nhúng scanner, không thêm dependency runtime, không copy mã từ `knowledges/` (D-10 — chỉ tham khảo mẫu, Open Suite AGPL không được copy). Khi bật hợp lệ, active run dùng chung scope include/exclude, `budget`, dedupe, `security_findings`, cổng `fail_on` và evidence `scan_report` như passive.

## Business Intent

Chuẩn bị sẵn một đường nối có kiểm soát cho quét chủ động sau khi có quyết định phê duyệt và xác minh giấy phép engine ở P7.4, mà vẫn bảo đảm mặc định tuyệt đối an toàn: chưa duyệt thì không có tiến trình, không có request, không có row `scan_runs.mode='active'`. Thiết kế khoá kép tách quyết định kinh doanh/pháp lý (duyệt + licence) khỏi mã nguồn, để mở khoá chỉ cần cấu hình có chủ đích thay vì sửa code.

## Flow Summary

Mặc định (`security.scan.enabled=false`, `security.scan.active_enabled=false`) mọi yêu cầu active bị chặn ngay tại cổng kiểm tra theo thứ tự: (1) `security.scan.enabled` phải `true`, thiếu ⇒ `SCAN_DISABLED` (403); (2) `security.scan.active_enabled` phải `true`, thiếu ⇒ `ACTIVE_SCAN_DISABLED` (403); cả hai nhánh đều 0 row `scan_runs`, 0 finding, 0 subprocess, 0 outbound. Khi cả hai `true`, adapter phải được cấu hình/truyền vào tường minh và đã qua điều kiện phê duyệt + xác minh giấy phép engine (P7.4; cờ/cấu hình do design chốt — xem OD-2); chưa có ⇒ `ENGINE_UNAVAILABLE` (503) hoặc `ACTIVE_NOT_APPROVED` (403) trước khi spawn bất cứ gì. Khi hợp lệ, service tạo `scan_runs` (`mode='active'`, `scope_id` của scope `opt_in=1`, `budget`), lọc ứng viên bằng đúng bộ lọc origin + include/exclude của F-082 (exclude thắng include; path bị loại không bao giờ gửi engine), gọi `adapter.run(scope, candidates, budget)` trên dữ liệu đã mask, chuẩn hoá kết quả về cùng hợp đồng `Finding` của F-083 (severity × confidence, dedupe), ghi `security_findings`, rồi đi qua cổng `fail_on` + evidence `scan_report` của F-084. Lỗi/timeout từ engine ⇒ `status='failed'`, không bao giờ `PASS`; không retry vô hạn. Không có engine nhúng/proxy MITM nào được khởi tạo trong bất kỳ nhánh nào.

## Acceptance Criteria

- AC-1 (Must): Given giá trị mặc định `security.scan.enabled=false` và/hoặc `security.scan.active_enabled=false` (kể cả khi chỉ một trong hai `true`, và cả khi key vắng/app không khai báo), when gọi bắt đầu scan với `mode="active"` (API hoặc service), then trả lỗi typed fail-closed — `SCAN_DISABLED` (403) nếu `security.scan.enabled=false`; `ACTIVE_SCAN_DISABLED` (403) nếu `enabled=true` nhưng `active_enabled=false` — kèm 0 row `scan_runs` (`mode='active'`), 0 row `security_findings`, 0 subprocess được spawn và 0 kết nối outbound (negative control: guard subprocess/socket fail nếu có). [nguồn: module-brief "adapter active opt-in kép khoá tới P7.4" và "mặc định security.scan.enabled=false, security.scan.active_enabled=false."; task brief "active adapter double-locked"; kế hoạch P7 §1.3 "active scan F-085 khoá tới P7.4 sau duyệt + xác minh license engine".]

- AC-2 (Must): Given mã nguồn module sau triển khai, when kiểm tra hợp đồng adapter và dependency, then module chỉ có giao diện adapter (protocol/callable `name`, `version`, `available()`, `run(scope, candidates, budget) -> findings`) cùng mặc định vô hiệu (`NullActiveScanAdapter`/tương đương) không làm gì; không có proxy MITM, không có scanner/engine nhúng, không thêm dependency runtime (`pyproject` dependencies không đổi), không copy mã từ `knowledges/` (D-10); khi cờ tắt, adapter mặc định không import/spawn/khởi tạo tài nguyên ngoài nào. [nguồn: module-brief "Không nhúng proxy MITM/engine, không copy Open Suite (AGPL — chỉ học mẫu D-10)"; kế hoạch P7 §1.3 "D-10 không copy mã khỏi `knowledges/`"; task brief "design F-085 as a gated adapter/opt-in double lock, not an embedded engine/MITM proxy".]

- AC-3 (Must): Given cả `security.scan.enabled=true` và `security.scan.active_enabled=true`, when chưa có engine ngoài được cấu hình/truyền vào tường minh hoặc engine chưa qua phê duyệt + xác minh giấy phép (điều kiện P7.4), then yêu cầu active bị từ chối typed `ENGINE_UNAVAILABLE` (503) hoặc `ACTIVE_NOT_APPROVED` (403) TRƯỚC khi tạo `scan_runs`/spawn/outbound; module không tự dò/tìm binary engine trên máy, không chạy shell; chỉ khi điều kiện phê duyệt + licence + adapter khả dụng được đáp ứng tường minh mới đi tiếp. [nguồn: module-brief "adapter active opt-in kép khoá tới P7.4"; kế hoạch P7 §1.3 "active scan F-085 khoá tới P7.4 sau duyệt + xác minh license engine". Cơ chế biểu diễn phê duyệt/licence cụ thể là giả định — xem OD-2.]

- AC-4 (Must): Given một scope `opt_in=1` (origin + include/exclude F-082), when một active run được phép chạy với adapter engine (thật hoặc adapter tiêm trong test), then service tạo đúng 1 row `scan_runs` (`mode='active'`, `scope_id`, `status` thuộc tập đóng, `budget`, `created_at`, `finished_at`), chỉ gửi engine các ứng viên trong phạm vi (path ngoài origin/include hoặc khớp exclude không bao giờ tới engine), tôn trọng `budget`, chuẩn hoá finding về cùng hợp đồng `security_findings` (`rule_id`, `title`, `severity` ∈ tập đóng, `confidence` ∈ tập đóng, `target_url` đã mask, `dedupe_key` tất định, khử trùng trong run) rồi đi qua cổng `fail_on` + evidence `scan_report` của F-084 như passive; engine lỗi/timeout ⇒ `status='failed'`, 0 finding được coi là hoàn tất, verdict không thể `PASS`; không retry vô hạn. [nguồn: module-brief "adapter active opt-in kép khoá tới P7.4"; `migrations.py:465-484` DDL `scan_runs`/`security_findings`; task brief "active scan adapter".]

- AC-5 (Must): Given active run hợp lệ với ứng viên chứa secret thô (API key/JWT/password/connection string/private key trong query/header/mô tả), when gửi dữ liệu cho engine, ghi finding/`scan_report` và trả API, then secret không được gửi nguyên văn cho engine (mask bằng `[REDACTED_*]` qua `SecretMasker` hoặc loại bỏ header/query nhạy cảm) và 0 secret thô xuất hiện trong finding, `scan_report.json`, manifest, response hay log (leak-scan 0); mọi text ra/vào engine đi qua masker. [nguồn: AGENTS.md "**`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound)."; task brief "secret never echoed raw"; module-brief "mặc định security.scan.enabled=false, security.scan.active_enabled=false.".]

- AC-6 (Must): Given bản phát hành P7, when kiểm tra mặc định và bất biến hệ thống, then F-085 tồn tại ở trạng thái **khoá** (mặc định mọi đường active bị từ chối như AC-1/AC-3; test chỉ dùng adapter tiêm, không cần engine thật); không đổi `SCHEMA_VERSION = 7`/không chạm `migrations.py`, không đổi `ipc.schema.json`/Rust IPC/`V2_KINDS`; mở khoá ngoài phạm vi mã nguồn này chỉ xảy ra khi có quyết định phê duyệt + xác minh giấy phép engine P7.4 được ghi nhận. [nguồn: kế hoạch P7 §1.3 "active scan F-085 khoá tới P7.4 sau duyệt + xác minh license engine" và "không đổi IPC Rust (`ipc.schema.json`) và `V2_KINDS`"; task brief "locked to P7.4 after approval + licence verification".]

## In Scope

- Hợp đồng adapter mỏng (`ActiveScanAdapter`) + adapter mặc định vô hiệu (`NullActiveScanAdapter`) trong package module mới (`app/security_scan/`, tên do design chốt — xem OD-1); **không** nhúng engine/proxy, **không** thêm dependency runtime, **không** copy `knowledges/` (D-10).
- Khoá kép + khoá thứ ba: kiểm `security.scan.enabled` → `security.scan.active_enabled` → engine ngoài được cấu hình/truyền tường minh và đã qua phê duyệt + xác minh giấy phép (P7.4) trước mọi tác dụng phụ; lỗi typed đóng (`SCAN_DISABLED` 403, `ACTIVE_SCAN_DISABLED` 403, `ACTIVE_NOT_APPROVED` 403, `ENGINE_UNAVAILABLE` 503, `INVALID_ARGS` 422, `NOT_FOUND` 404).
- Đường chạy active dùng lại bộ lọc scope F-082 (origin + include/exclude, exclude thắng include), `budget`, dedupe/ma trận severity×confidence F-083, ghi `security_findings`/`scan_runs` (`mode='active'`), cổng `fail_on` + evidence `scan_report` F-084; input cho adapter đã mask.
- Test bắt buộc (đề xuất tên, QA wave 1 chốt): `services/agent-orchestrator/tests/test/test_active_scan_adapter.py` (dùng adapter tiêm trong test; không cần engine thật; guard subprocess/socket cho nhánh khoá).
- Seam đọc (read-only): `app/settings/registry.py`, `app/storage/migrations.py` (v7), `app/security/secret_masker.py`, `app/evidence/store.py` (F-084), `app/campaigns/verdict.py`.

## Out of Scope

- Nhúng proxy MITM, scanner, engine DAST hoặc thêm dependency runtime; gọi binary ngoài chưa được duyệt; cài đặt/đóng gói engine (việc của P7.4 sau quyết định phê duyệt + xác minh licence).
- Passive engine/rule/dedupe (F-083); scope API/settings (F-082); cổng verdict/evidence `scan_report` (F-084 — F-085 chỉ tái dùng qua active run).
- Mở khoá mặc định hoặc thay đổi default `false` của `security.scan.enabled`/`security.scan.active_enabled`; đổi bất kỳ key settings nào khác.
- Migration/schema mới (`SCHEMA_VERSION` giữ 7), đổi `V2_KINDS`/`ipc.schema.json`/Rust IPC, UI/CLI mới, copy mã `knowledges/` (D-10), sửa `_state.md`/`docs/intel/**`/artifact module khác.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator (HTTP loopback + Bearer TM-1) | write (cấp cao nhất) | Bật `security.scan.enabled` VÀ `security.scan.active_enabled` qua `/settings/*` M-015 (audit/CAS); chỉ operator có thể mở khoá, mặc định tắt |
| `SecurityScanService` (nội bộ) | execute (có điều kiện) | Chỉ gọi adapter active khi cả hai cờ `true` + engine được duyệt/licence + adapter khả dụng; nếu thiếu ⇒ từ chối trước side effect |
| `ActiveScanAdapter` (engine ngoài, sau P7.4) | external (allowlist) | Chỉ được gọi tường minh sau phê duyệt; nhận ứng viên đã lọc + mask, trả finding; không tự khởi chạy |
| Người dùng cục bộ (Q-04) | read | Mặc định tắt; xem finding/report; không RBAC nhiều người |
| Anonymous network caller | none | Route sau `_require_settings_token`: 401 trước khi đọc body |

## Entities

- `scan_runs` (v7, không đổi): `id`, `project_id` FK CASCADE, `scope_id` FK `scan_scopes(id) ON DELETE CASCADE`, `mode` CHECK `('passive','active')`, `status` (tập đóng của module), `budget` INTEGER NOT NULL DEFAULT 0, `created_at`, `finished_at` — active run ghi `mode='active'`.
- `security_findings` (v7, không đổi): `id`, `scan_run_id` FK CASCADE, `project_id` FK CASCADE, `rule_id`, `title`, `severity`, `confidence`, `target_url`, `dedupe_key`, `created_at` — cùng hợp đồng với F-083.
- `scan_scopes` (v7, không đổi): `id`, `project_id`, `origin`, `opt_in`, `created_at`, `updated_at` — active run dùng chung điều kiện `opt_in=1` + include/exclude (F-082).
- `ActiveScanAdapter` (hợp đồng in-memory): `name`, `version`, `available() -> bool`, `run(scope, candidates, budget) -> list[Finding]`; mặc định `NullActiveScanAdapter` vô hiệu.
- Settings key (M-015, không phải bảng): `security.scan.enabled` bool `false`, `security.scan.active_enabled` bool `false` (cơ chế phê duyệt/licence engine là cấu hình tường minh do design chốt — xem OD-2).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-085-1 | Khoá kép mặc định: active chỉ chạy khi `security.scan.enabled=true` VÀ `security.scan.active_enabled=true`; thiếu ⇒ `SCAN_DISABLED`/`ACTIVE_SCAN_DISABLED` (403), 0 row active, 0 subprocess, 0 outbound | AC-1 | module-brief; task brief "active adapter double-locked"; kế hoạch P7 §1.3 |
| BR-085-2 | Không nhúng proxy MITM/engine/scanner, không thêm dependency runtime, không copy `knowledges/` (D-10); chỉ có adapter mỏng + mặc định vô hiệu | AC-2 | module-brief "Không nhúng proxy MITM/engine, không copy Open Suite (AGPL — chỉ học mẫu D-10)"; task brief |
| BR-085-3 | Khoá thứ ba: engine ngoài phải được cấu hình/truyền tường minh + phê duyệt + xác minh giấy phép (P7.4) trước mọi side effect; thiếu ⇒ `ACTIVE_NOT_APPROVED`/`ENGINE_UNAVAILABLE`; không tự dò binary, không shell | AC-3, AC-6 | kế hoạch P7 §1.3 "active scan F-085 khoá tới P7.4 sau duyệt + xác minh license engine"; module-brief |
| BR-085-4 | Active run tái dùng đúng scope include/exclude, budget, dedupe, ma trận severity×confidence, cổng `fail_on` + evidence `scan_report` như passive; lỗi engine ⇒ `status='failed'`, không `PASS` | AC-4 | module-brief "adapter active opt-in kép khoá tới P7.4"; `migrations.py:465-484`; F-084 |
| BR-085-5 | Zero-leak: input cho engine và mọi output finding/report đều qua `SecretMasker` (`[REDACTED_*]`), 0 secret thô gửi đi/echo lại/lưu/log | AC-5 | AGENTS.md KB-006/ADR-006; task brief "secret never echoed raw" |
| BR-085-6 | Bất biến hệ thống: `SCHEMA_VERSION = 7` (không migration), `ipc.schema.json`/Rust/`V2_KINDS` không đổi; F-085 ship ở trạng thái khoá tới khi có quyết định P7.4 | AC-6 | kế hoạch P7 §1.3; task brief |

## Testing Strategy

(populated by qa stage)
