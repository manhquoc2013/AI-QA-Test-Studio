---
id: F-078
name: Desktop Target Adapter
slug: desktop-target-adapter
module-id: M-022
status: proposed
classification: local
priority: high
created: 2026-12-19T03:04:23Z
last-updated: 2026-12-21T00:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/targets/desktop.py
  - services/agent-orchestrator/app/targets/core.py
  - services/agent-orchestrator/app/targets/envelope.py
  - services/agent-orchestrator/app/targets/errors.py
  - services/agent-orchestrator/app/targets/store.py
  - services/agent-orchestrator/app/settings/registry.py
  - services/agent-orchestrator/tests/test/test_target_desktop.py
---
# Feature: Desktop Target Adapter

## Description

Thêm adapter desktop mới `services/agent-orchestrator/app/targets/desktop.py` — `DesktopTargetAdapter` — bọc `agent-desktop` CLI/MCP (KB-134) để snapshot và act ứng dụng desktop (Windows/macOS/Linux) headless qua Accessibility Tree, tái dùng đúng hợp đồng của M-021: envelope `target-snapshot/1` (`snapshot_id`, `nodes` ≤ 150, `truncated`, `complete`), ref dạng `@<sid>:eN` snapshot-qualified, và tập mã lỗi typed đóng của `app/targets/errors.py` (`INVALID_ARGS`/`STALE_REF`/`AMBIGUOUS_TARGET`/`TARGET_DISABLED`/`TOOL_UNAVAILABLE`/`UNSUPPORTED_PLATFORM`/`NOT_FOUND`/`CONFLICT`/`TARGET_ERROR`). `TargetCore` được nối nhánh `kind="desktop"` (`_adapter_for` và `snapshot`, thay chỗ hiện đang ném `UNSUPPORTED_PLATFORM "desktop adapter is not installed"`), với cổng opt-in `targets.enabled=false` mặc định kiểm trước mọi lần spawn; thiếu binary/agent-desktop không chạy được → `TOOL_UNAVAILABLE`; mã `STALE_REF`/`AMBIGUOUS_TARGET` từ agent-desktop được pass-through nguyên mã, không retry mù; khi resolve ra 3 window ứng viên → `AMBIGUOUS_TARGET` kèm danh sách candidate ids. Không viết UI Automation bằng Rust, không đổi IPC, không vision, không thêm dependency runtime.

## Business Intent

Cho phép kiểm thử ứng dụng desktop thật bằng cùng hợp đồng target/ref/evidence đã có của M-021 thay vì dựng driver riêng: dùng `agent-desktop` (KB-134) làm driver ngoài duy nhất, giữ ADR-003 (chỉ cây Accessibility, không screenshot/vision làm nguồn quyết định) và zero-leak (KB-006/ADR-006), đồng thời mặc định tắt để không đổi hành vi hiện tại và không buộc người dùng cài công cụ ngoài. Mã lỗi typed pass-through giúp caller phân biệt ref cũ (snapshot mới) với đích mơ hồ và không lặp lại thao tác mù trên ứng dụng thật.

## Flow Summary

Main: người dùng bật `targets.enabled=true` cho project → tạo profile `kind="desktop"` (hoặc gọi snapshot với `target_kind="desktop"`) → `TargetCore.snapshot` kiểm opt-in → nạp `DesktopTargetAdapter` (`app/targets/desktop.py`) → adapter gọi `agent-desktop` headless, chuẩn hoá cây a11y thành envelope `target-snapshot/1` (giữ `snapshot_id`, ref `@<sid>:eN` sinh từ `snapshot_id`, cắt ≤ 150 node với `truncated`/`complete` đúng fixture), persist `target_snapshots` + evidence `ui_tree.json` như mobile → `act(snapshot_id, ref, action)` kiểm ref thuộc đúng snapshot rồi chuyển action tới `agent-desktop`. Alternate: cây vượt trần 150 node → `truncated=true`, `complete=false`, cắt đuôi; snapshot đã ghi trùng unique key → idempotent; fixture/replay envelope cho phép chạy test không cần ứng dụng thật (vẫn qua cổng opt-in). Error: `targets.enabled` vắng/false → `TARGET_DISABLED` (403) trước mọi spawn (0 subprocess/0 outbound); thiếu binary hoặc `agent-desktop` không chạy được → `TOOL_UNAVAILABLE` (503); `agent-desktop` trả `STALE_REF`/`AMBIGUOUS_TARGET` → pass-through nguyên mã (409), đúng 1 lần gọi, 0 retry mù; resolve ra 3 window → `AMBIGUOUS_TARGET` (409) kèm `details.candidates` 3 id ổn định; ref thuộc snapshot khác/vắng hoặc snapshot lạ → `STALE_REF` (409) 0 spawn; ref sai định dạng/action ngoài tập đóng/args bẩn → `INVALID_ARGS` (422) 0 spawn; nền không hỗ trợ adapter → `UNSUPPORTED_PLATFORM` (501); body lỗi `{"detail":{"code","message","details"}}`; zero-leak: cây đi qua `SecretMasker`/`assert_clean_text` trước khi lưu/trả LLM, không raw snapshot trong app log.

## Acceptance Criteria

- AC-1 (Must): Given cấu hình mặc định (`targets.enabled` vắng hoặc `false`) và request snapshot/act cho target `desktop`, when `TargetCore.snapshot`/`TargetCore.act` xử lý, then trả `TargetError("TARGET_DISABLED")` HTTP 403 trước khi spawn `agent-desktop` (0 subprocess, 0 outbound), và key `targets.enabled` vẫn mặc định `false` trong `TARGET_SETTING_KEYS`. [nguồn: module-brief Purpose — "adapter ngoài opt-in mặc định tắt (targets.enabled=false)"; `app/settings/registry.py:421-427`; `app/targets/core.py:150-154`]
- AC-2 (Must): Given `targets.enabled=true` nhưng binary `agent-desktop` thiếu hoặc không chạy được, when snapshot/act target `desktop`, then trả `TOOL_UNAVAILABLE` HTTP 503 typed (mã trong tập đóng `ERROR_CODES`), 0 node/cây rác, không fallback sang driver khác hay vision. [derived: nguồn không nêu tên mã cho desktop; dùng mã đóng hiện có `TOOL_UNAVAILABLE` (`app/targets/errors.py:12`) và tiền lệ Android/iOS M-021; module-brief "bằng agent-desktop CLI/MCP"]
- AC-3 (Must): Given `targets.enabled=true` và `agent-desktop` chạy được với fixture envelope, when snapshot ứng dụng desktop, then trả envelope `target-snapshot/1` giữ nguyên `snapshot_id`, `nodes` ≤ 150 (`MAX_NODES`), cờ `truncated`/`complete` đúng như fixture (vượt trần → `truncated=true`, `complete=false`), và mọi node có `ref` dạng `@<sid>:eN` khớp đúng `snapshot_id` hiện tại. [nguồn: phụ lục P7 §C F-078 — "(1) envelope fixture giữ `snapshot_id/complete/truncated`"; module-brief — "cùng hợp đồng target-snapshot/1 của M-021 ... ref snapshot-qualified"]
- AC-4 (Must): Given `agent-desktop` trả lỗi `STALE_REF` hoặc `AMBIGUOUS_TARGET` khi act/resolve, when adapter chuyển tiếp, then `TargetCore`/router trả đúng mã typed đó (HTTP 409) không đổi sang mã khác, không tự thử lại — đúng 1 lần gọi `agent-desktop` cho mỗi request (0 retry mù) — và message/details chỉ chứa dữ liệu an toàn (không raw tree/secret). [nguồn: phụ lục P7 §C F-078 — "(2) `STALE_REF`/`AMBIGUOUS_TARGET` pass-through nguyên mã, không retry mù"; `app/targets/errors.py:7-17`]
- AC-5 (Must): Given `agent-desktop` resolve ra 3 window/ứng dụng ứng viên, when snapshot/act, then trả `AMBIGUOUS_TARGET` HTTP 409 kèm `details.candidates` chứa đúng 3 candidate id ổn định (không lẫn raw tree/secret), không tự chọn window nào. [nguồn: phụ lục P7 §C F-078 — "(3) 3 window → `AMBIGUOUS_TARGET` kèm candidate ids"; module-brief — "(3 window → AMBIGUOUS_TARGET kèm candidate ids)"]
- AC-6 (Must): Given ref mang `sid` khác snapshot (`@<other-sid>:e1`), snapshot không còn trong registry, hoặc snapshot thuộc project khác, when `act`/`snapshot` với `root_ref`, then trả `STALE_REF` (409) với 0 spawn `agent-desktop`; ref sai định dạng/action ngoài tập đóng/args bẩn → `INVALID_ARGS` (422) với 0 spawn; snapshot không bao giờ vượt ranh giới project. [nguồn: module-brief — "ref snapshot-qualified"; `app/targets/core.py:267-285` (kiểm `ref_snapshot != snapshot_id`, quyền sở hữu project, `parse_ref`); M-021 F-074 contract]
- AC-7 (Must): Given nhánh `desktop` được nối vào `TargetCore`, when `_adapter_for("desktop")`/snapshot chạy và kiểm các bất biến, then `TargetCore` nạp `DesktopTargetAdapter` trong `app/targets/desktop.py` (không còn ném `UNSUPPORTED_PLATFORM` khi module có mặt), envelope/ref/mã lỗi của web/android/ios không đổi, `ipc.schema.json` byte-identical (không sửa Rust/UI Automation), không thêm dependency runtime, không vision/screenshot làm nguồn dữ liệu (ADR-003), và dữ liệu cây được `SecretMasker`/`assert_clean_text` xử lý trước khi lưu evidence/trả LLM với 0 raw snapshot trong app log; không copy mã `knowledges/` (D-10). [nguồn: scope brief — "wire into TargetCore desktop kind"; "Non-goals: no Rust UI Automation or IPC change (ipc.schema.json byte-identical), no vision, no new runtime deps, ADR-003 a11y tree only, zero-leak SecretMasker, D-10"; AGENTS.md KB-006/ADR-006]

## In Scope

- Module mới `services/agent-orchestrator/app/targets/desktop.py`: `DesktopTargetAdapter` snapshot/act headless qua `agent-desktop` CLI/MCP, chuẩn hoá envelope `target-snapshot/1` (giữ `snapshot_id`, cắt ≤ 150 node, cờ `truncated`/`complete`), ref `@<sid>:eN`, mapping lỗi typed.
- Nối nhánh `desktop` trong `TargetCore` (`app/targets/core.py:100-117`, `149-171`, `207-211`): nạp `DesktopTargetAdapter` thay `UNSUPPORTED_PLATFORM "desktop adapter is not installed"`; snapshot vẫn yêu cầu `targets.enabled` (`TARGET_DISABLED` trước spawn) và persist `target_snapshots` + evidence `ui_tree.json` như mobile.
- Pass-through `STALE_REF`/`AMBIGUOUS_TARGET` nguyên mã, 0 retry mù, đúng 1 lần gọi `agent-desktop` mỗi request; 3 window → `AMBIGUOUS_TARGET` kèm `details.candidates`.
- Kiểm ref snapshot-qualified và ranh giới project trước mọi spawn; args/action sai → `INVALID_ARGS`.
- Zero-leak: `SecretMasker`/`assert_clean_text` trước khi lưu/trả LLM; không ghi raw snapshot vào app log.
- Test `services/agent-orchestrator/tests/test/test_target_desktop.py`.
- Seam đọc/dùng nguyên: `app/targets/envelope.py` (`make_ref`, `parse_ref`, `MAX_NODES`), `app/targets/errors.py` (`TargetError`, `HTTP_STATUS`, `ERROR_CODES`), `app/targets/store.py`, `app/settings/registry.py` (`TARGET_SETTING_KEYS`, key `targets.enabled` đã có — không thêm key), `app/api/targets_router.py` (không đổi hợp đồng route), `app/storage/migrations.py` (bảng v7 `target_profiles`/`target_snapshots`/`target_bindings` đã có `desktop` trong CHECK — chỉ đọc).

## Out of Scope

- Không viết UI Automation/accessibility bằng Rust; không sửa `crates/**`, `apps/**`, `ipc.schema.json` (byte-identical) hay hợp đồng IPC.
- Không vision/OCR; screenshot không phải nguồn dữ liệu quyết định (M-025) — `screenshot` chỉ là evidence.
- Không thêm dependency runtime (chỉ stdlib Python) và không copy mã từ `knowledges/` (D-10).
- Không dùng driver khác ngoài `agent-desktop` (không Appium/UIA library mới), không fallback khi thiếu tool.
- Không đổi envelope/ref/error vocabulary của web/android/ios; không sửa `app/targets/mobile_evidence.py`, `app/targets/android.py`, `app/targets/ios.py`, `app/targets/web.py`, `app/browser/a11y_snapshot.py`, `app/security/secret_masker.py`.
- Không thêm migration/bảng/cột (`SCHEMA_VERSION = 7`, không entry `_LADDER` ≥ 8); không sửa `app/storage/migrations.py`.
- Không sửa phạm vi F-079 (`_evidence_profile`, `DESKTOP_TARGET_KINDS`), artifact module khác, `_state.md`, `docs/intel/**`; không sửa tài liệu/state ngoài phần mô tả feature này.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Local user / tester | execute (local) | Bật `targets.enabled` cho project, tạo profile `desktop`, gọi snapshot/act qua loopback `/targets/*` hoặc CLI `python -m app.targets.cli` |
| Agent runtime / caller | invoke (local) | Gọi snapshot/act qua `TargetCore`; nhận envelope đã chuẩn hoá/đã mask; không tự spawn `agent-desktop` |
| `agent-desktop` CLI/MCP | external driver (opt-in) | Tiến trình ngoài được adapter gọi headless; chỉ chạy sau cổng opt-in, nhận tham số allowlist, không nhận raw secret |
| Anonymous network caller | none | Route `/targets/*` đặt sau token TM-1 (401 trước khi đọc body) |

## Entities

- `target_profiles` (`kind='desktop'`, `config_json`), `target_snapshots` (`target_kind='desktop'`, `snapshot_id`, `truncated`, `complete`, `evidence_path`) — bảng v7 đã tồn tại, không thêm bảng/cột.
- Envelope `target-snapshot/1`: `snapshot_id`, `nodes` (≤ 150 node; `ref`, `role`, `name`, `value`, `enabled`, `bounds_px`…), `truncated`, `complete`, `app_ref`, `device_ref`.
- Ref `@<snapshot_id>:eN` (snapshot-qualified); action `{type, ...}`; kết quả `{ok, action, ref, snapshot_id, ...}`.
- `AMBIGUOUS_TARGET.details.candidates`: danh sách id ứng viên (window/app) ổn định, không raw tree/secret (shape chốt ở OD-3).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Opt-in mặc định tắt: `targets.enabled=false`; vắng/false ⇒ `TARGET_DISABLED` 403 trước mọi spawn (0 subprocess/0 outbound) | F-078 | module-brief Purpose; `app/settings/registry.py:421-427`; `app/targets/core.py:150-154` |
| BR-2 | Cùng hợp đồng M-021: envelope `target-snapshot/1` (`snapshot_id`, ≤150 node, `truncated`, `complete`), ref `@<sid>:eN` snapshot-qualified, mã lỗi chỉ trong tập đóng `ERROR_CODES`; `STALE_REF`/`AMBIGUOUS_TARGET` pass-through nguyên mã, 0 retry mù | F-078 | phụ lục P7 §C F-078; `app/targets/errors.py:7-20`; `app/targets/envelope.py` |
| BR-3 | ≥2/3 window khớp ⇒ `AMBIGUOUS_TARGET` 409 kèm `details.candidates` (3 id ổn định), không tự chọn window | F-078 | phụ lục P7 §C F-078 "(3)"; module-brief |
| BR-4 | Driver ngoài duy nhất `agent-desktop` CLI/MCP, chạy headless; thiếu tool ⇒ `TOOL_UNAVAILABLE` 503, không fallback | F-078 | module-brief; ADR-018; `app/targets/errors.py:12` |
| BR-5 | ADR-003 chỉ cây a11y (không vision/screenshot làm nguồn quyết định); `SecretMasker`/`assert_clean_text` trước khi lưu/trả LLM; không raw snapshot trong app log (KB-006/ADR-006) | F-078 | scope brief; AGENTS.md KB-006/ADR-006; ADR-003 |
| BR-6 | Bất biến: không Rust/UI Automation, `ipc.schema.json` byte-identical, không thêm dependency runtime, không migration mới, không copy `knowledges/` (D-10) | F-078 | scope brief Non-goals; AGENTS.md; `app/storage/migrations.py:413-444` |

## Testing Strategy

`services/agent-orchestrator/tests/test/test_target_desktop.py` (phụ lục P7 §G): fixture envelope kiểm giữ `snapshot_id`/`complete`/`truncated`, cắt trần 150 node, ref `@<sid>:eN`; `agent-desktop` giả lập (stub subprocess/MCP) trả `STALE_REF`/`AMBIGUOUS_TARGET` → pass-through nguyên mã, đúng 1 lần gọi, 0 retry; 3 window → `AMBIGUOUS_TARGET` + `details.candidates` 3 id; opt-in tắt → `TARGET_DISABLED` 0 spawn; thiếu binary → `TOOL_UNAVAILABLE` 0 spawn; ref `sid` khác/vắng → `STALE_REF` 0 spawn; args/action sai → `INVALID_ARGS` 422; leak-scan 0 secret thô/raw snapshot trong log; test không cần ứng dụng desktop thật, không gọi mạng. Lệnh: `python -m pytest tests/test/test_target_desktop.py -q` (cwd `services/agent-orchestrator`); expected red until developer wave ships `app/targets/desktop.py` + wiring `TargetCore`.

## Sources

- `docs/modules/M-022-desktop-target/module-brief.md` §Purpose, §Scope.
- `reports/AI-QA-Test-Studio-6748236e4895/phu-luc-P7-dang-ky-module-feature.md` §A (đăng ký module/feature), §C (F-078), §D (seed), §G (test file `test_target_desktop.py`).
- `reports/AI-QA-Test-Studio-6748236e4895/ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md` §1.1 (KB-134 agent-desktop).
- `docs/modules/M-021-mobile-target-core/ba/00-lean-spec.md` (hợp đồng envelope/ref/error), `docs/adr/ADR-018-target-adapter.md`.
- `services/agent-orchestrator/app/targets/core.py:100-117,149-171,207-211,258-285`, `app/targets/errors.py:7-20`, `app/targets/envelope.py`, `app/targets/store.py`, `app/settings/registry.py:421-427`, `app/storage/migrations.py:413-444`, AGENTS.md (D-10, KB-006/ADR-006, ADR-003).
