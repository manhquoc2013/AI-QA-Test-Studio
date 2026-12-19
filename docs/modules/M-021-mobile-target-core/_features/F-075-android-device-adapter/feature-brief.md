---
id: F-075
name: Android Device Adapter
slug: android-device-adapter
module-id: M-021
status: proposed
classification: local
priority: high
created: 2026-12-19T02:49:54Z
last-updated: 2026-12-19T06:10:00Z
locked-fields: []
version: 5
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/targets/android.py
  - services/agent-orchestrator/app/targets/__init__.py
  - services/agent-orchestrator/app/targets/core.py
  - services/agent-orchestrator/tests/test/test_target_android.py
---
# Feature: Android Device Adapter

## Description

Adapter Android đặt trong `services/agent-orchestrator/app/targets/android.py` (`AndroidTargetAdapter`, `parse_uiautomator_xml`, `strip_diacritics`, `check_touch_target_48dp`, `check_no_name`), hiện thực hợp đồng `TargetAdapter` của F-074 bằng công cụ allowlist `adb` và lệnh `uiautomator dump`: lấy cây UI dạng XML của thiết bị/emulator, từ chối `<!DOCTYPE`/`<!ENTITY` (chống XXE), loại bỏ thẻ XML thô và chuẩn hoá thành envelope `target-snapshot/1` với `target_kind="android"`, trần 150 node, ref snapshot-qualified `@<sid>:eN`, mỗi node kèm `bounds_px` 4 số và `clickable`. Adapter thực hiện năm action `tap`, `type`, `swipe`, `back`, `launch` qua argv list `shell=False` (tiền tố `-s <serial>`); `type` chuyển chuỗi có dấu tiếng Việt về ASCII bằng `strip_diacritics` (NFD bỏ combining marks + `đ/Đ→d/D` + NFC) và ghi `lossy=true` khi input bị thay đổi. Feature cũng cung cấp hai check a11y thuần Python trên snapshot: `check_touch_target_48dp(snapshot, density_dpi)` (vùng chạm tối thiểu, tính theo `config.density_dpi`) và `check_no_name(snapshot)` (node tương tác thiếu accessible name). Mọi đường live đều sau opt-in `targets.enabled` và fail-closed bằng `TargetError`; thiếu opt-in → `TARGET_DISABLED`, thiếu `adb` → `TOOL_UNAVAILABLE`; replay fixture XML cho snapshot dưới 5 giây không cần thiết bị thật.

## Business Intent

Mở khả năng kiểm thử app Android thật qua Accessibility Tree đúng ADR-003 (không đưa XML/DOM thô vào LLM, không Appium runtime, không thêm dependency), để QA phát hiện lỗi dễ tiếp cận ngay trên snapshot (vùng chạm dưới 48dp, nút không có tên) và giữ tính tất định trong CI bằng replay fixture. Các hành động trên thiết bị chỉ chạy khi người dùng chủ động bật opt-in và có công cụ `adb`, nên mặc định hệ thống không chạm thiết bị ngoài.

## Flow Summary

Khi nhận `snapshot()` cho một `target_profile` kind `android`, adapter tiền kiểm theo thứ tự: `targets.enabled` (thiếu/false → `TARGET_DISABLED`), rồi `adb` có mặt (thiếu → `TOOL_UNAVAILABLE`), rồi `config.serial` hợp lệ (serial chứa ký tự shell → `INVALID_ARGS`); mọi lỗi tiền kiểm trả `TargetError` với 0 subprocess. Đường fixture (`fixture_xml=...`, replay) bỏ bước dò công cụ/spawn `adb` nhưng không bỏ kiểm tra opt-in. Đường live chạy chuỗi lệnh allowlist `adb -s <serial> shell uiautomator dump` để lấy XML cây UI. `parse_uiautomator_xml` từ chối `<!DOCTYPE`/`<!ENTITY`, chỉ giữ node a11y chuẩn hoá (`role`, `name`, `value`, `clickable`, `bounds_px`, `depth`, `parent_ref`), áp trần 150 node và gán ref `@<sid>:eN` để trả envelope `target-snapshot/1` đúng hợp đồng; text đi qua `SecretMasker` trước khi trả. Khi gọi `act(snapshot_id, ref, action)`, adapter xác nhận snapshot còn hiệu lực trước khi thực thi và tra node theo ref `@<sid>:eN`: bare ref → `INVALID_ARGS`; ref mang `sid` khác (`@<other-sid>:eN`) hoặc ref không có trong snapshot hiện tại (0 node khớp, vd `@<sid>:e99999`) → `STALE_REF`; ≥2 node khớp → `AMBIGUOUS_TARGET`, `action.type` lạ → `INVALID_ARGS`, text/app_ref chứa metacharacter shell (`;`, `|`, `&`, `$()`, dấu backtick, `>`, `"`, `'`, xuống dòng) → `INVALID_ARGS`; tất cả lỗi validation xảy ra trước khi spawn (0 subprocess). Lệnh allowlist: `input tap x y`, `input text <đã strip dấu>`, `input swipe x1 y1 x2 y2 [duration_ms]`, `keyevent 4` (back), `monkey -p <app_ref> -c android.intent.category.LAUNCHER 1` (launch); `back`/`launch` nhận `ref=None`. Kết quả action `{ok, lossy, action, ref, snapshot_id}` được mask trước khi trả. Hai check a11y `check_touch_target_48dp`/`check_no_name` chạy thuần Python trên snapshot đã chuẩn hoá, không spawn.

## Acceptance Criteria

- AC-9 (Must): Given fixture XML `uiautomator dump` (replay, không cần thiết bị thật), when gọi `snapshot()` qua `AndroidTargetAdapter` với `fixture_xml`, then hoàn tất dưới 5 giây, trả envelope `target-snapshot/1` với `target_kind="android"`, ≤150 node, mỗi node có `bounds_px` 4 phần tử, ref đúng dạng `@<sid>:eN`, mỗi node clickable có tên có ít nhất một ref; cây >150 node → `truncated=true`, `complete=false`; XML chứa `<!DOCTYPE`/`<!ENTITY` bị từ chối (không parse XXE). [nguồn: phụ lục P7 §D seed F-075 "(1) replay fixture XML → snapshot <5s, mỗi node clickable có tên có ≥1 ref"; triage brief "Android via `adb` + `uiautomator dump`; ... replay fixture XML → snapshot <5s"; QA wave 1 oracle AC-9 "rejects DOCTYPE/ENTITY"]
- AC-10 (Must): Given action `type` với chuỗi có dấu tiếng Việt, when thực thi (kể cả đường fixture), then `strip_diacritics` trả chuỗi ASCII không dấu kèm cờ lossy (`strip_diacritics("Đặt hàng") == ("Dat hang", True)`), chuỗi gửi tới thiết bị đã strip dấu và kết quả action ghi `lossy=true`; khi input ASCII thuần (`"Login 123"`), then chuỗi giữ nguyên và `lossy=false`. [nguồn: phụ lục P7 §D seed F-075 "(2) `type` chữ có dấu bị strip theo spec + ghi `lossy=true`"; triage brief "`type` strips diacritics per spec and records `lossy=true`."; design D-2 "`strip_diacritics(text) -> (text, lossy)` ... NFD minus combining marks, `đ/Đ→d/D`, NFC, `lossy = stripped != original`"]
- AC-11 (Must): Given hai fixture cây UI Android (một đạt, một vi phạm) và `density_dpi` từ profile, when chạy `check_touch_target_48dp(snapshot, density_dpi)`, then fixture đạt có 0 vi phạm, fixture vi phạm báo đúng node tương tác dưới 48dp; biên đúng tại 160 dpi (48px đạt, 47px/95px tại 320 dpi vi phạm, 96px đạt) và 320 dpi (96px đạt, 95px vi phạm); `check_no_name(snapshot)` trả ref của mọi node tương tác không có accessible name; cả hai check chạy thuần Python, 0 subprocess, không gọi mạng. [nguồn: phụ lục P7 §D seed F-075 "(3) check a11y 48dp khớp 2 fixture (1 đạt, 1 vi phạm)"; triage brief "a11y checks 48dp / no-name"; design D-5/Seams; QA wave 1 oracle AC-11]
- AC-12 (Must): Given Android adapter đã bật opt-in với thiết bị/fixture, when gọi `act(snapshot_id, ref, action)`, then adapter xác nhận snapshot còn hiệu lực trước khi thực thi; ref bare (không có tiền tố `@<sid>:`) → `INVALID_ARGS`; ref mang `sid` khác (`@<other-sid>:e1`) hoặc ref không có trong snapshot hiện tại (0 node khớp, vd `@<sid>:e99999`) → `STALE_REF`; ≥2 node khớp → `AMBIGUOUS_TARGET`; `action.type` lạ, text/app_ref chứa metacharacter shell, `config.serial` chứa ký tự shell → `INVALID_ARGS`; mọi lỗi validation xảy ra trước khi spawn (0 subprocess); đường hợp lệ gọi đúng argv allowlist `adb -s <serial> shell` + (`input tap x y` | `input text <text>` | `input swipe x1 y1 x2 y2 [duration]` | `keyevent 4` | `monkey -p <app_ref> -c android.intent.category.LAUNCHER 1`) với `shell=False`, trả `{ok, lossy, action, ref, snapshot_id}`, không fallback sang selector khác. [nguồn: ADR-018 §Decision 3 "Lỗi có kiểu, fail-closed: `STALE_REF` ... `AMBIGUOUS_TARGET` ... `INVALID_ARGS`. Không fallback im lặng sang selector khác."; triage brief "actions tap/type/swipe/back/launch"; ADR-018 §Decision 4 "Adapter ngoài qua allowlist + opt-in"; design D-3 "unknown/replaced sid or ref absent from snapshot → `STALE_REF`" (bare ref → `INVALID_ARGS`), D-4; QA wave 1 oracle AC-12 (ref `@<other-sid>:e1` → `STALE_REF`)]
- AC-13 (Must): Given `targets.enabled=false`/`None` (mặc định) hoặc máy không có `adb` (`shutil.which` trả `None`), when gọi `snapshot()`/`act()` của Android adapter, then `enabled` false/None → `TARGET_DISABLED`; thiếu `adb` → `TOOL_UNAVAILABLE`; cả hai trả `TargetError` và 0 subprocess `adb` được spawn (negative control, subprocess bị monkeypatch fail-nếu-gọi); không tự cài Appium, không thêm dependency runtime, không chạm thiết bị khi chưa opt-in. [nguồn: triage brief "Missing opt-in or missing external tool ⇒ typed error, zero external call. No vision (M-025), no Appium runtime, no new runtime dependency."; ADR-018 §Decision 4 "`targets.enabled` mặc định `false`; thiếu opt-in hoặc thiếu công cụ ⇒ lỗi typed, không gọi ra ngoài."; design D-1; QA wave 1 oracle AC-13]
- AC-14 (Must): Given màn hình hoặc log Android chứa secret (JWT, `password=...`, API key, connection string, private key), when snapshot/act trả kết quả hoặc lưu evidence, then mọi text đã đi qua `SecretMasker` trước khi ghi/trả, xuất hiện placeholder dạng `[REDACTED_*]` và 0 lần secret thô trong output/file (kể cả text trong action result). [nguồn: AGENTS.md "**`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound)."; kế hoạch P7 §6 "Zero-leak (KB-006, ADR-006)"; QA wave 1 oracle AC-14]

## In Scope

- `services/agent-orchestrator/app/targets/android.py`: `AndroidTargetAdapter`, `parse_uiautomator_xml` (từ chối `DOCTYPE`/`ENTITY`), `strip_diacritics`, `check_touch_target_48dp`, `check_no_name`.
- Adapter Android qua `adb` + `uiautomator dump` (allowlist, opt-in `targets.enabled`), argv list `shell=False`.
- Envelope `target-snapshot/1` (`target_kind="android"`, ≤150 node, `bounds_px`/`clickable`, ref `@<sid>:eN`), replay fixture XML <5s.
- Action `tap`, `type`, `swipe`, `back`, `launch` theo allowlist; `type` strip dấu + `lossy`; `back`/`launch` nhận `ref=None`.
- Tiền kiểm trước spawn: opt-in → `adb` → `serial` hợp lệ → snapshot/ref/action (lỗi typed `TARGET_DISABLED`/`TOOL_UNAVAILABLE`/`INVALID_ARGS`/`STALE_REF`/`AMBIGUOUS_TARGET`; bare ref → `INVALID_ARGS`, ref mang `sid` khác/vắng → `STALE_REF`).
- Mask text snapshot/action qua `SecretMasker` trước khi lưu/trả.
- Test `services/agent-orchestrator/tests/test/test_target_android.py`.
- Seam đọc: `app/targets/core.py` (hợp đồng `TargetAdapter`, `TargetError` của F-074), `app/security/secret_masker.py`, `app/settings/registry.py`.

## Out of Scope

- Không tự viết/cài Appium runtime hay thêm dependency runtime mới; chỉ `adb`/`uiautomator` có sẵn của máy người dùng.
- Không iOS (F-076), không desktop (M-022), không vision (M-025) hay fallback thị giác.
- Không đổi envelope/ref/lỗi typed của F-074; không đổi `ipc.schema.json`/Rust (`crates/**`, `apps/**`).
- Không đổi schema/migration (bảng đã do F-074 tạo trong v7); không chạm `migrations.py`.
- Không gọi mạng, không telemetry, không tải APK từ xa.
- Không sửa `app/agents/runtime.py`, `app/agents/**` mới (M-023), `app/extensions/skills/registry.py`, `app/skills/selection.py`, `app/evidence/report.py`, `app/evidence/campaign_report.py` (M-027); không copy mã `knowledges/` (D-10).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Local user / tester | execute | Bật `targets.enabled`, tạo `target_profiles` kind `android` (`config.serial`, `config.density_dpi`), chạy snapshot/act trên thiết bị/emulator của mình |
| CI operator / CLI caller | execute (local) | Chạy qua API loopback/CLI; replay fixture XML không cần `adb` nhưng vẫn cần opt-in |
| Agent runtime | read (snapshot), act | Nhận snapshot đã chuẩn hoá/đã mask; gửi action qua adapter; không tự ghép lệnh shell |
| adb process (external tool) | system (allowlist) | Chỉ spawn khi opt-in + `adb` có mặt; chỉ tiền tố lệnh allowlist, argv list `shell=False` |
| Anonymous network caller | none | Không có bề mặt mạng; adapter chạy local |

## Entities

- Dùng lại bảng v7 do F-074 tạo: `target_profiles` (`kind='android'`, `config_json` chứa `serial`, `density_dpi`), `target_snapshots` (`target_kind='android'`, `truncated`, `complete`, `evidence_path`), `target_bindings`.
- Không thêm bảng mới.
- Dữ liệu trong bộ nhớ: XML `uiautomator dump` (fixture/replay), node chuẩn hoá `{ref, role, name, value, clickable, bounds_px, depth, parent_ref}`, action result `{ok, lossy, action, ref, snapshot_id}`, kết quả check `48dp`/`no-name` (danh sách vi phạm kèm ref).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Android adapter chỉ dùng `adb` + `uiautomator dump` qua allowlist + opt-in; argv list `shell=False`; không Appium, không dep mới | AC-9, AC-12, AC-13 | ADR-018 §Decision 4; D-4; triage brief |
| BR-2 | Replay fixture XML → snapshot `target-snapshot/1` <5s, ≤150 node, `bounds_px`; từ chối `DOCTYPE`/`ENTITY`; mỗi node clickable có tên có ≥1 ref | AC-9 | phụ lục §D seed F-075; QA oracle AC-9 |
| BR-3 | `strip_diacritics` (D-2): NFD bỏ combining marks + `đ/Đ→d/D` + NFC, `lossy = stripped != original`; `type` gửi chuỗi đã strip + ghi `lossy` | AC-10 | phụ lục §D seed F-075; D-2 |
| BR-4 | `check_touch_target_48dp(snapshot, density_dpi)` + `check_no_name(snapshot)` chạy thuần Python trên snapshot, biên đúng theo dpi, 0 spawn | AC-11 | phụ lục §D seed F-075; D-5; QA oracle AC-11 |
| BR-5 | Ref snapshot-qualified được xác nhận trước `act`; bare ref → `INVALID_ARGS`, ref mang `sid` khác/ref vắng (0 khớp) → `STALE_REF`, ≥2 khớp → `AMBIGUOUS_TARGET`; action lạ/metacharacter/serial xấu → `INVALID_ARGS`; không fallback; 0 spawn khi validation lỗi; allowlist `input tap|text|swipe`, `keyevent 4`, `monkey -p <app_ref> -c android.intent.category.LAUNCHER 1` | AC-12 | ADR-018 §Decision 3; D-1/D-3; QA oracle AC-12 |
| BR-6 | Thiếu `targets.enabled=true` → `TARGET_DISABLED`; thiếu `adb` → `TOOL_UNAVAILABLE`; mọi trường hợp 0 subprocess spawn | AC-13 | ADR-018 §Decision 4; D-1; triage brief |
| BR-7 | Text snapshot/action đi qua `SecretMasker` trước khi lưu/trả; placeholder `[REDACTED_*]`; 0 secret thô | AC-14 | AGENTS.md KB-006/ADR-006 |

## Testing Strategy

Kế hoạch (QA wave 1 đã tạo oracle, xác nhận lại khi rework): `services/agent-orchestrator/tests/test/test_target_android.py`, chạy đúng file `python -m pytest tests/test/test_target_android.py -q` (cwd `services/agent-orchestrator`); ruff `python -m ruff check tests/test/test_target_android.py`; gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Fixture: các file XML `uiautomator dump` tĩnh trong test (cây chuẩn, cây vượt 150 node, cây vi phạm `48dp` tại 160/320 dpi, cây có node không tên, XML chứa `DOCTYPE`/`ENTITY`, cây chứa secret); `fixture_xml` cho replay và fake/stub `adb` (`tool_probe`/subprocess monkeypatch) để assert đúng argv allowlist `-s <serial> shell ...` và 0 lần spawn khi thiếu opt-in/công cụ/validation lỗi; đo thời gian replay khẳng định <5s; test `strip_diacritics("Đặt hàng") == ("Dat hang", True)`, `"Login 123"` lossy false; test metacharacter (`;`, `|`, `&`, `$()`, dấu backtick, `>`, `"`, `'`, xuống dòng) và serial xấu → `INVALID_ARGS`; test ref mang `sid` khác (`@<other-sid>:e1`) và ref vắng (`@<sid>:e99999`) → `STALE_REF` với 0 spawn. Không cần thiết bị thật, không gọi mạng.
