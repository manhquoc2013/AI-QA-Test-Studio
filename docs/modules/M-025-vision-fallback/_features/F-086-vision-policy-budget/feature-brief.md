---
id: F-086
name: Vision Policy & Budget
slug: vision-policy-budget
module-id: M-025
status: proposed
classification: local
priority: high
created: 2026-12-19T02:50:38Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - docs/adr/ADR-019-vision-image-exception.md
  - docs/adr/ADR-020-pre-call-order.md
  - docs/modules/M-025-vision-fallback/module-brief.md
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/storage/migrations.py
  - services/agent-orchestrator/tests/test/test_vision_policy_budget.py
---
# Feature: Vision Policy & Budget

## Description

F-086 là cửa vào và nút kill switch của toàn bộ Vision Locator Fallback: đăng ký các settings key `vision.enabled` (bool, mặc định `false`), `vision.max_calls_per_run` (mặc định `5`), `vision.max_calls_per_step` (mặc định `1`), `vision.max_image_bytes` (mặc định `262144`), `vision.close_after_fail` (mặc định `2`) và `vision.model_binding` (mặc định rỗng) qua tuple `VISION_SETTING_KEYS` ghép vào `SHIPPED_SETTING_KEYS` của M-015 (`app/api/server.py:118-131`, `create_app(settings_keys=...)`, `DEFAULT_SETTING_KEYS` giữ `()`). Policy gate đọc ladder M-015 theo `project → workspace → global`, fail-closed khi key vắng/lỗi đọc, chặn mọi lần gọi vision khi tắt hoặc hết ngân sách (`BUDGET_EXHAUSTED`) hoặc sau `close_after_fail` lỗi liên tiếp (`CIRCUIT_OPEN`), và ghi mỗi quyết định/lần thử vào bảng v7 `vision_traces` do F-074 tạo (M-025 không thêm migration, không chạm `migrations.py`, giữ `SCHEMA_VERSION = 7`).

## Business Intent

Vision là ngoại lệ có kiểm soát của ADR-003 và là đường tốn kém/rủi ro rò rỉ nhất của P7: một ảnh chụp gửi ra ngoài model có thể mang mật khẩu và tốn token. Mặc định tắt (`vision.enabled=false`) bảo đảm không có ảnh nào rời máy cho tới khi người dùng chủ động opt-in và cấu hình `vision.model_binding`; trần cứng theo run/step + cầu dao `close_after_fail` chặn lỗi lan rộng và chi phí không kiểm soát, mỗi lần quyết định đều đo được qua `vision_traces`.

## Flow Summary

Trước khi chụp ảnh hoặc gọi model vision, mọi nhánh gọi vision đi qua policy gate: (1) đọc `vision.enabled` từ M-015 theo ladder `global|workspace|project`; key vắng/catalog không khai báo/lỗi đọc ⇒ trả refusal `VISION_DISABLED`, 0 capture, 0 outbound, 0 row `vision_traces`; (2) `vision.model_binding` rỗng/không phân giải được ⇒ refusal `MODEL_UNAVAILABLE` (không gọi adapter); (3) đếm số lần gọi đã dùng của `(project_id, run_id)` và `(project_id, run_id, case_id, step_no)` từ `vision_traces` (chỉ các row `outcome='RESOLVED'|'REJECTED'|'ADAPTER_ERROR'|...` thực sự đã gọi) — chạm `vision.max_calls_per_step` hoặc `vision.max_calls_per_run` ⇒ `BUDGET_EXHAUSTED`, ghi row trace với `image_hash` NULL, 0 capture/outbound; (4) đếm lỗi liên tiếp trong run (outcome thuộc nhóm lỗi: `CAPTURE_FAILED`, `REDACTION_FAILED`, `IMAGE_TOO_LARGE`, `ADAPTER_ERROR`, `GUARD_ERROR`) đạt `vision.close_after_fail` ⇒ cầu dao mở tới hết run, các lần sau nhận `CIRCUIT_OPEN` với 0 capture/outbound, một lần `RESOLVED`/`REJECTED` thành công reset bộ đếm lỗi liên tiếp. Mỗi quyết định được ghi thành đúng một row `vision_traces` (`outcome`, `reason`, `provider`, `model`, `image_hash`, `redacted`).

## Acceptance Criteria

- AC-1 (Must): Given app dựng bằng `create_app(settings_keys=SHIPPED_SETTING_KEYS)`, when đọc `GET /settings/schema` và ghi qua `PUT /settings/<key>`, then registry khai báo `vision.enabled` (bool, default `false`, không secret), `vision.max_calls_per_step` (int, default `1`), `vision.max_calls_per_run` (int, default `5`), `vision.max_image_bytes` (int, default `262144`), `vision.close_after_fail` (int, default `2`), `vision.model_binding` (string, default `""`, không secret); giá trị sai kiểu hoặc số âm bị từ chối 422 (`invalid_type`/`out_of_range`) với 0 row ghi; `SHIPPED_SETTING_KEYS` giữ toàn bộ key hiện có (không mất key module khác), `DEFAULT_SETTING_KEYS` vẫn `()`, và `create_app()` không truyền key vẫn boot với vision tắt hoàn toàn. [nguồn: ADR-019 #2 "**Mặc định tắt + trần cứng**: `vision.enabled=false` là kill switch; `vision.max_calls_per_run=5`, `vision.max_calls_per_step=1`, `vision.max_image_bytes=262144`, `vision.close_after_fail=2`."; ADR-019 Consequences "Người dùng phải opt-in và cấu hình model binding (`vision.model_binding`); mặc định hệ thống không gửi ảnh đi đâu."; kế hoạch P7 §1.3 "mọi khả năng mới **opt-in mặc định tắt** (`targets.enabled`, `vision.enabled`, `security.scan.enabled`, `memory.enabled`)"; task brief "opt-in default off `vision.enabled=false`". Tên/default `vision.model_binding` và dạng kiểu int của các trần là giả định kỹ thuật — xem OD-2.]

- AC-2 (Must): Given `vision.enabled=false` (giá trị mặc định), hoặc key chưa set, hoặc app không khai báo key trong catalog, when một bước có nhu cầu fallback vision chạy policy gate, then gate trả refusal typed `VISION_DISABLED`; 0 screenshot capture, 0 byte ảnh đọc/gửi, 0 lời gọi adapter LLM cho vision, 0 row ghi vào `vision_traces`, và luồng a11y/step hiện có giữ nguyên hành vi byte-for-byte (negative control: chặn capture seam và transport fail nếu bị gọi). [nguồn: ADR-019 #1-2 "Đường a11y vẫn là đường chính; vision không thay thế a11y." và "`vision.enabled=false` là kill switch"; module-brief "vision.enabled=false mặc định"; task brief "opt-in default off".]

- AC-3 (Must): Given `vision.enabled=true`, when policy gate được gọi cho một bước, then số lần gọi vision đã dùng được đếm từ `vision_traces` của đúng `(project_id, run_id)` và `(project_id, run_id, case_id, step_no)`; bước vượt `vision.max_calls_per_step` (mặc định 1) hoặc run vượt `vision.max_calls_per_run` (mặc định 5) ⇒ trả refusal typed `BUDGET_EXHAUSTED`, ghi đúng một row `vision_traces` với `outcome='BUDGET_EXHAUSTED'`, `image_hash` NULL, `redacted=1`, 0 capture và 0 outbound; đổi trần trong settings (ví dụ `max_calls_per_run=1`) có hiệu lực ngay ở gate kế tiếp. [nguồn: ADR-019 #2 "Hết ngân sách ⇒ `BUDGET_EXHAUSTED`, ghi vào `vision_traces` (bảng v7, F-074)."; module-brief "trần gọi (vision.enabled=false mặc định, max_calls_per_run/step)"; `migrations.py:485-497` bảng `vision_traces`.]

- AC-4 (Must): Given `vision.enabled=true` và `vision.close_after_fail=2` (mặc định), when một run có 2 lần gọi vision thất bại liên tiếp (outcome thuộc nhóm lỗi `CAPTURE_FAILED`/`REDACTION_FAILED`/`IMAGE_TOO_LARGE`/`ADAPTER_ERROR`/`GUARD_ERROR`), then cầu dao mở cho phần còn lại của run đó: mọi lần gọi vision tiếp theo trong run nhận `CIRCUIT_OPEN` với 0 capture/0 outbound và row `vision_traces` `outcome='CIRCUIT_OPEN'`; một lần `RESOLVED` hoặc `REJECTED` (đã gọi được model) reset bộ đếm lỗi liên tiếp; run mới bắt đầu lại bộ đếm 0. [nguồn: ADR-019 #2 "`vision.close_after_fail=2`"; module-brief "policy + kill switch + trần gọi". Ngưỡng đếm lỗi liên tiếp theo run và tập outcome nhóm lỗi là giả định — xem OD-2/OD-3.]

- AC-5 (Must): Given settings M-015 có nhiều lớp `global|workspace|project`, when policy gate đọc `vision.*` cho một bước, then ladder M-015 áp đúng (`project` thắng `workspace` thắng `global`); lỗi đọc settings, key không có trong catalog, hoặc giá trị sai kiểu được coi là vision tắt (fail-closed); ghi `vision.enabled=false` ở lớp thắng có hiệu lực ngay ở lần kiểm tra kế tiếp (kill switch giữa run) và không cần restart. [nguồn: task brief "vision policy + kill switch (`vision.enabled=false` default)"; ADR-019 #2 "`vision.enabled=false` là kill switch"; `app/settings/registry.py` ladder M-015.]

- AC-6 (Must): Given mọi lần gọi vision đã qua gate (gọi model, bị từ chối ngân sách, cầu dao mở, lỗi bắt/redact/adapter), when lần thử kết thúc, then đúng một row được append vào `vision_traces` với các cột v7 (`id`, `project_id`, `run_id`, `case_id`, `step_no`, `provider`, `model`, `image_hash`, `redacted`, `outcome`, `reason`, `created_at`): `outcome` thuộc tập đóng `RESOLVED|REJECTED|BUDGET_EXHAUSTED|CIRCUIT_OPEN|CAPTURE_FAILED|REDACTION_FAILED|IMAGE_TOO_LARGE|MODEL_UNAVAILABLE|ADAPTER_ERROR|GUARD_ERROR`; `image_hash` = sha256 của đúng bytes ảnh đã gửi (NULL khi không gửi ảnh); `redacted=1` chỉ khi redaction đã được xác minh, ngược lại `redacted=0`; row không chứa raw secret, raw ảnh hay DOM; xoá project xoá cascade row qua FK `project_id`; M-025 không sửa `app/storage/migrations.py` (`SCHEMA_VERSION` vẫn `7`, `_LADDER` không có entry ≥ 8), không đổi `ipc.schema.json`/Rust IPC/`V2_KINDS`. [nguồn: ADR-019 #2 "ghi vào `vision_traces` (bảng v7, F-074)"; kế hoạch P7 §1.3 "**một bước migration `v6→v7` duy nhất** ... do F-074 land trước ... không đổi IPC Rust (`ipc.schema.json`) và `V2_KINDS`"; `migrations.py:485-497` DDL `vision_traces`; kế hoạch P7 §1.3 "D-10 không copy mã khỏi `knowledges/`".]

- AC-7 (Must): Given policy gate gặp lỗi nội bộ bất kỳ (exception khi đọc settings/đếm ngân sách/ghi trace) hoặc `vision.model_binding` rỗng/không phân giải được, when bước yêu cầu fallback vision, then gate fail-closed: trả refusal typed tương ứng (`MODEL_UNAVAILABLE` khi thiếu binding, lỗi khác coi như `VISION_DISABLED`/`GUARD_ERROR` — không raise làm chết step), 0 capture, 0 outbound, không bao giờ cho ảnh đi ra ngoài; lỗi ghi trace không chặn đường a11y và không đổi verdict của step hiện có. [nguồn: ADR-019 Consequences "Người dùng phải opt-in và cấu hình model binding (`vision.model_binding`); mặc định hệ thống không gửi ảnh đi đâu."; task brief "never replace a11y"; ADR-006 zero-leak outbound.]

## In Scope

- Tuple settings key module `VISION_SETTING_KEYS` (`vision.enabled`, `vision.max_calls_per_step`, `vision.max_calls_per_run`, `vision.max_image_bytes`, `vision.close_after_fail`, `vision.model_binding`) đặt trong package module mới (đề xuất `app/vision/`) và ghép vào `SHIPPED_SETTING_KEYS` tại `app/api/server.py`; tái dùng `SettingKey`/`RegistryCatalog`/`SettingsStore` M-015 — không sửa logic M-015.
- Policy gate: đọc ladder `global|workspace|project`, kill switch, đếm ngân sách theo bước/run từ `vision_traces`, cầu dao `close_after_fail`, fail-closed khi key vắng/lỗi đọc/thiếu `vision.model_binding`.
- Ghi `vision_traces` (bảng v7 F-074 tạo — chỉ INSERT/SELECT, không đổi DDL) với tập outcome đóng, `redacted`, `image_hash`, `outcome`, `reason`, `provider`, `model`; cascade theo `project_id`.
- Kiểu refusal/outcome typed dùng chung cho F-087/F-088 (`VISION_DISABLED`, `BUDGET_EXHAUSTED`, `CIRCUIT_OPEN`, `MODEL_UNAVAILABLE`, ...).
- Test bắt buộc (đề xuất tên, QA wave 1 chốt): `services/agent-orchestrator/tests/test/test_vision_policy_budget.py`.
- Seam đọc: `app/settings/registry.py` (`SettingKey`, pattern `TARGET_SETTING_KEYS`/`SECURITY_SETTING_KEYS`), `app/api/server.py` (`SHIPPED_SETTING_KEYS`, `create_app(settings_keys=...)`), `app/storage/migrations.py:485-497` (`vision_traces` DDL), `app/api/targets_router.py` (mẫu body lỗi `{"detail":{"code","message","details"}}`).

## Out of Scope

- Chụp ảnh, redact ảnh, downscale/bytes cap và adapter multimodal content-list (F-087).
- Grounding guard `bbox_norm → hit-test → element → selector`, `selector_matches`, verdict `REJECTED` (F-088).
- Migration/sửa schema: không chạm `app/storage/migrations.py` (`SCHEMA_VERSION` giữ 7); không thêm bảng/cột; không đổi `ipc.schema.json`/Rust IPC/`V2_KINDS`.
- UI/desktop shell, route HTTP mới, CLI mới; thêm dependency runtime; copy mã từ `knowledges/` (D-10).
- Thay đổi đường a11y hiện có (`app/browser/a11y_snapshot.py`, `app/browser/self_healing.py`), hành vi M-004/M-006/M-013/M-017/M-023 khi vision tắt.
- Sửa `_state.md`, `docs/intel/**`, artifact của module khác (M-021/M-023/M-024...).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator (HTTP loopback + Bearer TM-1) | write | Ghi `vision.*` qua `PUT /settings/<key>` của M-015 (audit/CAS, 422); đọc `/settings/schema`; token thiếu/sai → 401 trước khi đọc body |
| Service nội bộ (`VisionPolicy`/policy gate) | execute | Đọc ladder M-015, kiểm kill switch/ngân sách/cầu dao, ghi `vision_traces`; không tự bật `vision.enabled` thay người dùng |
| Người dùng cục bộ (Q-04) | read | Mặc định `vision.enabled=false`; không RBAC nhiều người |
| Vision adapter / model ngoài | none (mặc định) | Khi tắt/hết ngân sách/cầu dao mở: 0 capture, 0 outbound |

## Entities

- Settings key (M-015 typed, không phải bảng): `vision.enabled` bool `false`; `vision.max_calls_per_step` int `1`; `vision.max_calls_per_run` int `5`; `vision.max_image_bytes` int `262144`; `vision.close_after_fail` int `2`; `vision.model_binding` string `""`.
- `vision_traces` (đã có trong v7, F-074 tạo DDL — không đổi): `id` PK, `project_id` FK `projects(id) ON DELETE CASCADE` (nullable), `run_id`, `case_id`, `step_no` INTEGER, `provider`, `model`, `image_hash`, `redacted` INTEGER NOT NULL DEFAULT 1, `outcome`, `reason`, `created_at` TEXT NOT NULL DEFAULT `''`.
- Đối tượng trong bộ nhớ: `VisionPolicyDecision` (`allowed: bool`, `code` ∈ `VISION_DISABLED|MODEL_UNAVAILABLE|BUDGET_EXHAUSTED|CIRCUIT_OPEN|OK`, `reason`); `VisionBudget` (`calls_used_run`, `calls_used_step`, `consecutive_failures`).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-086-1 | Mọi cờ module mặc định tắt: `vision.enabled=false` là kill switch; key vắng/catalog không khai báo/lỗi đọc ⇒ `VISION_DISABLED`, 0 capture, 0 outbound, 0 row `vision_traces`; `vision.model_binding` rỗng ⇒ `MODEL_UNAVAILABLE` | AC-1, AC-2, AC-5, AC-7 | ADR-019 #2 + Consequences; kế hoạch P7 §1.3; module-brief |
| BR-086-2 | Trần cứng theo bước và run: `vision.max_calls_per_step=1`, `vision.max_calls_per_run=5`; đếm từ `vision_traces` của đúng run/step; vượt ⇒ `BUDGET_EXHAUSTED` + row trace `image_hash=NULL`, 0 capture/outbound | AC-3 | ADR-019 #2; module-brief "max_calls_per_run/step" |
| BR-086-3 | Cầu dao `vision.close_after_fail=2`: 2 lỗi liên tiếp trong run ⇒ `CIRCUIT_OPEN` cho phần còn lại của run; `RESOLVED`/`REJECTED` reset bộ đếm; run mới reset | AC-4 | ADR-019 #2; giả định OD-2 |
| BR-086-4 | Mỗi lần thử ghi đúng 1 row `vision_traces` v7 với outcome thuộc tập đóng; `image_hash` = sha256 ảnh thực gửi hoặc NULL; `redacted=1` chỉ khi redaction đã xác minh; không lưu raw secret/ảnh/DOM; cascade theo project | AC-6 | ADR-019 #2; `migrations.py:485-497`; ADR-006 |
| BR-086-5 | Không thêm migration/schema: `SCHEMA_VERSION = 7`, `_LADDER` chỉ entry 7 của F-074; không đổi `ipc.schema.json`/Rust/`V2_KINDS`; không copy mã `knowledges/` (D-10); không thêm dependency runtime | AC-6 | kế hoạch P7 §1.3; task brief |

## Testing Strategy

- **Acceptance oracles (test-first, wave 1):** `services/agent-orchestrator/tests/test/test_vision_policy_budget.py` — `test_f086_ac1_...` .. `test_f086_ac7_...` plus supporting `test_f086_budget_failures_count_toward_circuit_after_repeated_adapter_errors`; shared helpers in `tests/test/vision_oracle_support.py`. One oracle per AC in `qa/acceptance-map.json` (rows `F-086-AC-1`..`F-086-AC-7`, `status: expected_red` on the wave-1 baseline).
- **Run command (exact files, cwd `services/agent-orchestrator`):** `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py`.
- **Oracle shape:** HTTP/registry oracle for AC-1 (6 `vision.*` keys/defaults, 422 `invalid_type`/`out_of_range` with 0 rows, `SHIPPED_SETTING_KEYS` merge, `DEFAULT_SETTING_KEYS == ()`); negative-control spies for AC-2/AC-7 (0 capture/LLM/hit-test/network, 0 rows on disabled, typed refusal never raises); trace-seeded decision table for AC-3/AC-4 (step/run ceilings, refusal rows do not consume budget, consecutive failure-group threshold, RESOLVED resets, new-run reset, configurable `close_after_fail`); ladder oracle for AC-5 (project > workspace > global, live kill switch, bad/absent/raising settings fail closed); schema/IPC oracle for AC-6 (v7 columns, closed outcomes, cascade delete, frozen `SCHEMA_VERSION`/`V2_KINDS`/`ipc.schema.json`).
- **Wave-1 baseline:** 7 AC tests red for the missing vision capability — `run_call_06_obTfDbdFro1myzsRSFm30947` in `qa/07-qa-report-w1.md`.
- **Cross-module note:** merging `VISION_SETTING_KEYS` into `SHIPPED_SETTING_KEYS` requires reconciling M-023's exact-set test `test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression` (owner: development wave; M-023 not touched here).
