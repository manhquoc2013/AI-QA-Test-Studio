---
id: F-076
name: iOS Simulator Adapter
slug: ios-simulator-adapter
module-id: M-021
status: proposed
classification: local
priority: low
created: 2026-12-19T02:50:00Z
last-updated: 2026-12-19T06:10:00Z
locked-fields: []
version: 5
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/targets/ios.py
  - services/agent-orchestrator/app/targets/__init__.py
  - services/agent-orchestrator/app/targets/core.py
  - services/agent-orchestrator/tests/test/test_target_ios.py
---
# Feature: iOS Simulator Adapter

## Description

Adapter iOS Simulator đặt trong `services/agent-orchestrator/app/targets/ios.py` (`IosTargetAdapter`, `parse_axe_json`, `check_touch_target_44pt`), hiện thực hợp đồng `TargetAdapter` của F-074 bằng `axe describe-ui` (JSON) và `xcrun simctl` theo allowlist, sau opt-in `targets.enabled`. `parse_axe_json(payload, snapshot_id)` thuần Python (nhận dict/list/chuỗi JSON, loại markup) chuyển JSON mô tả cây UI của `axe` thành envelope `target-snapshot/1` với `target_kind="ios"`, trần 150 node, `truncated`/`complete` đúng, mỗi node kèm `frame` và ref snapshot-qualified `@<sid>:eN`; hàm này chạy trên mọi HĐH với 0 subprocess. Trước khi spawn bất kỳ tiến trình nào, adapter tiền kiểm theo đúng thứ tự: `targets.enabled` (`TARGET_DISABLED`) → `config.udid` hợp lệ (`INVALID_ARGS`) → `sys.platform == "darwin"` (`UNSUPPORTED_PLATFORM`) → `axe`/`simctl` có mặt (`TOOL_UNAVAILABLE`); thiếu điều kiện nào trả `TargetError` ngay, 0 subprocess. Đường live dùng allowlist `axe describe-ui --udid <UDID>`, `axe tap --udid <UDID> x y`, `axe swipe --udid <UDID> x1 y1 x2 y2`, `xcrun simctl launch <UDID> <app_ref>` (argv list, `shell=False`); `type`/`back` không được hỗ trợ trên iOS → `INVALID_ARGS`. Feature cung cấp check a11y `check_touch_target_44pt(snapshot, scale)` (biên 44pt theo scale 1.0/2.0). Đây là feature ưu tiên `low`, hoãn land cuối cùng theo kế hoạch P7 §1.1 vì đường live cần runner macOS.

## Business Intent

Hoàn tất hợp đồng target đa nền tảng của ADR-018 cho iOS Simulator mà không buộc CI Linux/Windows phải có máy Mac: phần parse fixture axe JSON và check `44pt` kiểm thử được ở mọi HĐH, còn đường live fail-closed rõ ràng trước khi gọi công cụ ngoài nên không bao giờ spawn `axe`/`simctl` trên môi trường không phải macOS hay profile thiếu `UDID`. Việc xếp ưu tiên thấp cho phép land F-074/F-075/F-077 trước mà không chặn P7.2.

## Flow Summary

Main: khi nhận `snapshot()` cho `target_profile` kind `ios`, adapter tiền kiểm theo thứ tự cố định (D-1): (1) opt-in `targets.enabled` — false/thiếu → `TARGET_DISABLED`; (2) `config.udid` rỗng/sai mẫu (`^[0-9A-Fa-f-]{8,}$`) → `INVALID_ARGS` (kiểm trước cả nền tảng); (3) `sys.platform != "darwin"` → `UNSUPPORTED_PLATFORM`; (4) thiếu `axe`/`simctl` → `TOOL_UNAVAILABLE`. Mọi lỗi tiền kiểm trả `TargetError` trước khi spawn (0 subprocess). Khi tiền kiểm đạt, đường live chạy lệnh allowlist `axe describe-ui --udid <UDID>`, đọc stdout JSON và parse bằng `parse_axe_json` thành node a11y chuẩn hoá (loại markup, kèm `frame`), áp trần 150 node, gán ref `@<sid>:eN`, mask secret và trả envelope `target-snapshot/1`; snapshot lưu vào `target_snapshots` của v7. Alternate: `parse_axe_json(fixture)` chạy thuần Python trên mọi HĐH không spawn gì, phục vụ replay fixture trong test (kể cả khi `fixture_json` được truyền cùng `enabled=True, platform="darwin"`). `act(snapshot_id, ref, action)` xác nhận snapshot còn hiệu lực trước khi thực thi rồi dùng lệnh allowlist `axe tap --udid <UDID> x y`, `axe swipe --udid <UDID> x1 y1 x2 y2`, `xcrun simctl launch <UDID> <app_ref>` (argv list, `shell=False`); `launch` nhận `ref=None`. Error: `type`/`back`/action lạ → `INVALID_ARGS`; ref bare → `INVALID_ARGS`, ref mang `sid` khác (`@deadbeefdeadbeef:e1`) hoặc ref vắng trong snapshot (`@<sid>:e99999`) → `STALE_REF`, ≥2 khớp → `AMBIGUOUS_TARGET` theo hợp đồng F-074; text trả/lưu đi qua `SecretMasker`.

## Acceptance Criteria

- AC-15 (Must): Given fixture JSON `axe describe-ui` (dict, list hoặc chuỗi JSON), when gọi `parse_axe_json(payload, snapshot_id)` / `snapshot()` qua iOS adapter, then trả envelope `target-snapshot/1` với `target_kind="ios"`, đủ 7 khoá hợp đồng, ≤150 node, `truncated`/`complete` đúng khi vượt trần, mỗi node kèm `frame` và ref đúng dạng `@<sid>:eN`; markup/XML thô bị loại; hàm parse thuần Python chạy trên mọi HĐH với 0 subprocess. [nguồn: phụ lục P7 §D seed F-076 "(1) parse fixture axe JSON → snapshot"; triage brief "iOS Simulator via `axe describe-ui` / `simctl`; parse axe JSON fixture"; QA wave 1 oracle AC-15]
- AC-16 (Must): Given profile iOS hoặc môi trường chạy, when gọi `snapshot()`/`act()` của iOS adapter với tiền kiểm sai, then thứ tự kiểm là opt-in → UDID → nền tảng → công cụ: `enabled` false/None → `TARGET_DISABLED` (kể cả khi platform sai); `config.udid` thiếu/rỗng/sai mẫu → `INVALID_ARGS` (kể cả khi platform không phải macOS); platform không phải `darwin` → `UNSUPPORTED_PLATFORM`; thiếu `axe`/`simctl` → `TOOL_UNAVAILABLE`; tất cả trả `TargetError` TRƯỚC khi spawn — 0 lần gọi `axe`/`simctl` (xác nhận bằng spy/monkeypatch subprocess); `parse_axe_json` vẫn chạy được trên mọi HĐH với 0 spawn. [nguồn: phụ lục P7 §D seed F-076 "(2) thiếu `UDID` hoặc máy không phải macOS → lỗi typed trước khi spawn"; triage brief "missing UDID or non-macOS ⇒ typed error BEFORE spawning"; design D-1 precheck order; QA wave 1 oracle AC-16]
- AC-17 (Must): Given hai fixture axe JSON (một đạt, một vi phạm) và `scale` màn hình, when chạy `check_touch_target_44pt(snapshot, scale)`, then fixture đạt có 0 vi phạm và fixture vi phạm báo đúng ref node tương tác dưới 44pt; biên đúng tại scale 1.0 (44x44 đạt, 43x44 vi phạm) và scale 2.0 (88px đạt, 87px vi phạm); check chạy thuần Python trên snapshot, 0 subprocess, không gọi thiết bị/mạng. [nguồn: phụ lục P7 §D seed F-076 "(3) check 44pt có/không đúng 2 fixture"; triage brief "44pt check"; QA wave 1 oracle AC-17]
- AC-18 (Must): Given iOS adapter đã qua tiền kiểm, when gọi `act(snapshot_id, ref, action)` hoặc gọi khi thiếu opt-in/công cụ, then đường live spawn đúng argv allowlist: snapshot `[axe, "describe-ui", "--udid", UDID]`, tap `[axe, "tap", "--udid", UDID, x, y]`, swipe `[axe, "swipe", "--udid", UDID, x1, y1, x2, y2]`, launch `[xcrun, "simctl", "launch", UDID, app_ref]` (argv list, `shell=False`); `type`/`back`/action lạ → `INVALID_ARGS`; ref bare → `INVALID_ARGS`; ref mang `sid` khác (`@deadbeefdeadbeef:e1`) hoặc ref vắng trong snapshot (`@<sid>:e99999`) → `STALE_REF`; ≥2 khớp → `AMBIGUOUS_TARGET`; không fallback; `enabled=False` → `TARGET_DISABLED`; thiếu `axe`/`simctl` → `TOOL_UNAVAILABLE`; cả hai 0 subprocess (negative control). [nguồn: triage brief "Missing opt-in or missing external tool ⇒ typed error, zero external call."; ADR-018 §Decision 4 "`targets.enabled` mặc định `false`; thiếu opt-in hoặc thiếu công cụ ⇒ lỗi typed, không gọi ra ngoài."; ADR-018 §Decision 3; design D-3 "unknown/replaced sid or ref absent from snapshot → `STALE_REF`", D-4; QA wave 1 oracle AC-18 (wrong sid `@deadbeefdeadbeef:e1` → `STALE_REF`)]
- AC-19 (Must): Given màn hình hoặc log iOS chứa secret (JWT, `password=...`, API key, connection string, private key), when snapshot/act trả kết quả hoặc lưu evidence, then mọi text đã đi qua `SecretMasker` trước khi ghi/trả, xuất hiện placeholder dạng `[REDACTED_*]` và 0 lần secret thô trong output/file. [nguồn: AGENTS.md "**`SecretMasker` chạy trước mọi lời gọi LLM** (KB-006 / ADR-006 — zero-leak outbound)."; kế hoạch P7 §6 "Zero-leak (KB-006, ADR-006)"; QA wave 1 oracle AC-19]

## In Scope

- `services/agent-orchestrator/app/targets/ios.py`: `IosTargetAdapter`, `parse_axe_json` (thuần Python, nhận dict/list/str, loại markup), `check_touch_target_44pt`.
- Adapter iOS Simulator qua `axe describe-ui` / `axe tap|swipe` / `xcrun simctl launch` (allowlist, argv list `shell=False`, opt-in `targets.enabled`).
- Tiền kiểm đúng thứ tự trước spawn: `targets.enabled` (`TARGET_DISABLED`) → `config.udid` (`INVALID_ARGS`) → `sys.platform == "darwin"` (`UNSUPPORTED_PLATFORM`) → `axe`/`simctl` (`TOOL_UNAVAILABLE`).
- `act()` cho iOS: tap/swipe/launch; `type`/`back`/action lạ → `INVALID_ARGS`; ref bare → `INVALID_ARGS`, ref mang `sid` khác/vắng → `STALE_REF`, ≥2 khớp → `AMBIGUOUS_TARGET`.
- Check a11y `44pt` trên snapshot theo `scale` (1.0/2.0).
- Mask text qua `SecretMasker` trước khi lưu/trả.
- Test `services/agent-orchestrator/tests/test/test_target_ios.py`.
- Seam đọc: `app/targets/core.py` (hợp đồng `TargetAdapter`, `TargetError` của F-074), `app/security/secret_masker.py`, `app/settings/registry.py`.

## Out of Scope

- Không chạy thiết bị iOS thật (chỉ Simulator) và không đảm bảo đường live chạy được ngoài macOS; CI Linux/Windows chỉ kiểm tra parse fixture + tiền kiểm + check 44pt.
- Không Appium, không WebDriverAgent, không XCTest runner, không thêm dependency runtime.
- Không Android (F-075), không desktop (M-022), không vision (M-025).
- Không đổi envelope/ref/lỗi typed của F-074; không đổi `ipc.schema.json`/Rust (`crates/**`, `apps/**`).
- Không đổi schema/migration (bảng đã do F-074 tạo trong v7); không chạm `migrations.py`.
- Không gọi mạng; không sửa `app/agents/runtime.py`, `app/agents/**` mới (M-023), `app/extensions/skills/registry.py`, `app/skills/selection.py`, `app/evidence/report.py`, `app/evidence/campaign_report.py` (M-027); không copy mã `knowledges/` (D-10).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Local user / tester trên macOS | execute | Bật `targets.enabled`, tạo `target_profiles` kind `ios` có `config.udid` hợp lệ, chạy snapshot/act trên Simulator của mình |
| CI operator / CLI caller (mọi HĐH) | execute (parse fixture) | Chạy `parse_axe_json` + check `44pt` trên fixture; đường live trên non-macOS nhận `UNSUPPORTED_PLATFORM` trước spawn |
| Agent runtime | read (snapshot), act | Nhận snapshot đã chuẩn hoá/đã mask; gửi action qua adapter; không tự spawn `axe`/`simctl` |
| axe/simctl process (external tool) | system (allowlist) | Chỉ spawn khi `targets.enabled=true`, macOS, có `UDID` hợp lệ + công cụ; tham số allowlist, `shell=False` |
| Anonymous network caller | none | Không có bề mặt mạng; adapter chạy local |

## Entities

- Dùng lại bảng v7 do F-074 tạo: `target_profiles` (`kind='ios'`, `config_json` chứa `udid` mẫu `^[0-9A-Fa-f-]{8,}$`), `target_snapshots` (`target_kind='ios'`), `target_bindings`.
- Không thêm bảng mới.
- Dữ liệu trong bộ nhớ: JSON `axe describe-ui` (fixture/replay), node chuẩn hoá `{ref, role, name, value, clickable, frame, depth, parent_ref}`, action result `{ok, lossy, action, ref, snapshot_id}`, danh sách vi phạm `44pt`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | iOS adapter chỉ dùng `axe` (`describe-ui`/`tap`/`swipe`) + `xcrun simctl launch` qua allowlist + opt-in, argv list `shell=False`; không Appium/WDA, không dep mới | AC-15, AC-18 | ADR-018 §Decision 4; D-4; triage brief |
| BR-2 | `parse_axe_json` thuần Python nhận dict/list/str, loại markup → envelope `target-snapshot/1` ≤150 node, `frame`, ref `@<sid>:eN`; 0 spawn, chạy mọi HĐH | AC-15 | phụ lục §D seed F-076; QA oracle AC-15 |
| BR-3 | Tiền kiểm đúng thứ tự TRƯỚC spawn (D-1): opt-in → `TARGET_DISABLED`; `config.udid` rỗng/sai mẫu → `INVALID_ARGS`; non-macOS → `UNSUPPORTED_PLATFORM`; thiếu `axe`/`simctl` → `TOOL_UNAVAILABLE`; 0 subprocess | AC-16 | phụ lục §D seed F-076; D-1; triage brief |
| BR-4 | `check_touch_target_44pt(snapshot, scale)` chạy thuần Python trên snapshot, biên 44pt theo scale 1.0/2.0, 0 spawn | AC-17 | phụ lục §D seed F-076; QA oracle AC-17 |
| BR-5 | `type`/`back`/action lạ → `INVALID_ARGS`; tap/swipe/launch đúng argv allowlist; ref bare → `INVALID_ARGS`, `sid` khác/ref vắng → `STALE_REF`; thiếu opt-in/tool → `TARGET_DISABLED`/`TOOL_UNAVAILABLE`, 0 spawn | AC-18 | ADR-018 §Decision 3, 4; D-1/D-3; QA oracle AC-18 |
| BR-6 | Text snapshot/action đi qua `SecretMasker` trước khi lưu/trả; placeholder `[REDACTED_*]`; 0 secret thô | AC-19 | AGENTS.md KB-006/ADR-006 |

## Testing Strategy

Kế hoạch (QA wave 1 đã tạo oracle, xác nhận lại khi rework): `services/agent-orchestrator/tests/test/test_target_ios.py`, chạy đúng file `python -m pytest tests/test/test_target_ios.py -q` (cwd `services/agent-orchestrator`); ruff `python -m ruff check tests/test/test_target_ios.py`; gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Fixture: các file JSON `axe describe-ui` tĩnh trong test (cây chuẩn, cây vượt 150 node, cây vi phạm `44pt` tại scale 1.0/2.0, cây chứa secret); monkeypatch `sys.platform`/`shutil.which`/`tool_probe` và spy subprocess để khẳng định 0 lần spawn cho mọi nhánh tiền kiểm sai (opt-in tắt, UDID thiếu/sai, non-macOS, thiếu tool); capture subprocess cho nhánh đạt để assert argv allowlist (`axe describe-ui|tap|swipe`, `xcrun simctl launch`); test ref mang `sid` khác (`@deadbeefdeadbeef:e1`) và ref vắng (`@<sid>:e99999`) → `STALE_REF` với 0 spawn; `parse_axe_json` kiểm list/dict/str, markup bị loại, 0 spawn trên mọi HĐH. Không cần máy Mac, không gọi mạng.
