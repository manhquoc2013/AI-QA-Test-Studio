---
module-id: M-021
feature: F-122
feature-name: "Mobile E2E Context Scan & Suite"
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-23T00:00:00Z
depends-on: [M-032]
consumed-by: [M-025/F-124]
features: [F-122]
sources: [phu-luc-P9-dang-ky-module-feature.md §2 dòng M-021/F-122 + §4 + §5 + §7, docs/intel/_intake/TRI-1797929801218-4563.json, module-brief.md §Purpose, docs/modules/M-021-mobile-target-core/ba/00-lean-spec.md (BR-1..BR-9, NFR-1..NFR-4), app/targets/{android,core,envelope,errors,mobile_evidence,ios}.py, app/explorer/store.py, app/storage/migrations.py (v10), app/repository/repository.py (suite CRUD), ADR-006/ADR-018]
---

## Phạm vi và Non-goals
- **F-122 (medium):** quét app Android qua ADB/UIAutomator bằng adapter F-075 → ghi SiteModel qua `SiteModelStore` (M-010/F-035) → sinh TestSuite nghiệm thu E2E qua hợp đồng M-032 (F-108/F-109; `test_suites`/`suite_cases` v10) với case mobile (assertion F-077: `ui_contains`/`ui_not_contains`/`role_state`/`app_running`) gắn `target_bindings` `android`. Quét có giới hạn, tất định, idempotent; opt-in `targets.enabled`; zero-leak secret; bề mặt: route mới trên `targets_router` cạnh `/targets/*` (không UI mới).
- **Non-goals:** không quét iOS (F-076 hoãn — cần macOS runner; yêu cầu quét iOS → `UNSUPPORTED_PLATFORM`); không vision (M-025/F-124); không Appium runtime; không `type`/điền form trong lượt quét (OD-4); không sở hữu TestSuite CRUD/assertion library/API (M-032) hay UI suite (M-020/F-121); không quét web/desktop (M-010/F-105, M-022/F-123); không migration/`SCHEMA_VERSION` (`migrations.py` chỉ M-002/F-106), không dependency runtime, không đổi Rust/IPC/`ipc.schema.json`, không sửa `a11y_snapshot.py`/`secret_masker.py`, không copy `knowledges/` (D-10).

## Actors và Flows
- **Main:** operator bật `targets.enabled=true`, có profile Android (`app_ref`, serial) → gọi quét (giới hạn màn/bước/node) qua bề mặt targets → adapter Android `launch` → `snapshot` (`target-snapshot/1`, ≤150 node) → chọn node tương tác theo thứ tự tất định → `tap` ref hiện hành → `snapshot` màn mới → ghi page/element/flow_edge; `back`; dừng khi hết màn mới/chạm giới hạn → `SiteModelStore` lưu 6 bảng (uuid5 khoá nghiệp vụ) → sinh suite: ≥1 case / flow (bước replay launch→tap→back + ≥1 assertion mobile), 1 TestSuite theo `(project_id, name)`, `suite_cases` xếp `order_no`, `target_bindings` = `android` + app_ref, `case_id` theo nội dung.
- **Alternate:** quét lại cùng trạng thái app ⇒ cùng `site_model_id`/`site_hash`, 0 dòng mới; app đổi ⇒ SiteModel mới, dòng cũ giữ, `latest()` trả bản mới; sinh lại suite từ cùng SiteModel ⇒ 0 case mới; snapshot chạm 150 node / chạm giới hạn ⇒ `complete=false`.
- **Error:** `targets.enabled=false` → `TARGET_DISABLED` (403), 0 spawn, 0 ghi; thiếu `adb`/uiautomator → `TOOL_UNAVAILABLE` (503); ref cũ giữa lượt → `STALE_REF` (409) / mơ hồ → `AMBIGUOUS_TARGET` (409): dừng nhánh, giữ dữ liệu, `complete=false`, không fallback; app không chạy/rời app → lỗi typed + `complete=false`; iOS → `UNSUPPORTED_PLATFORM` (501); project/profile lạ → `NOT_FOUND` (404); giới hạn sai → `INVALID_ARGS` (422); thiếu token → 401 trước khi đọc thân; 0 exception 500, không rò output thô; SiteModel 0 flow → từ chối typed, không case giả pass.

## Acceptance Index
| Feature | Priority | AC-ids (taxonomy edge của unhappy-path) |
|---|---|---|
| F-122 Mobile E2E Context Scan & Suite | medium | AC-26 (chạm trần 150 node/giới hạn → `complete=false`, không bịa màn), AC-27 (tất định + idempotent + giữ lịch sử phiên bản), AC-28 (0 flow → từ chối, không case giả pass; tái sinh 0 dòng; không assertion web), AC-29 (opt-in tắt → `TARGET_DISABLED` 0 spawn/0 ghi; thiếu tool; `STALE_REF`/`AMBIGUOUS_TARGET` giữa lượt; iOS `UNSUPPORTED_PLATFORM`; `INVALID_ARGS`/`NOT_FOUND`; không 500), AC-30 (secret leak — API key/JWT/password/conn-string/private key trong cây UI + config; 0 mạng), AC-31 (thiếu token → 401; body quá cỡ → 413; không bypass `targets.enabled`), AC-32 (compat: 0 migration, `SCHEMA_VERSION=10`, test F-074..F-077 xanh, `check_layers.py`) |

## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-10 | Quét chỉ tái dùng adapter Android F-075 (`adb`+uiautomator, allowlist `launch/tap/back`, `shell=False`, envelope `target-snapshot/1`, ref `@<sid>:eN`, lỗi typed); không tool mới, không Appium/vision; không `type` | 0 spawn ngoài `adb`; 0 lệnh `type` | phụ lục P9 §2 dòng F-122; module-brief §Purpose |
| BR-11 | Kết quả quét ghi đúng 6 bảng SiteModel qua `SiteModelStore` (uuid5 khoá nghiệp vụ, không bảng/migration mới); cùng trạng thái ⇒ cùng id, 0 dòng mới; đổi trạng thái ⇒ bản mới giữ lịch sử | lần 2 save: 0 dòng thêm; `latest()` = bản mới | phụ lục §2 F-122; M-010 F-035 `store.py` |
| BR-12 | Quét có giới hạn tường minh (màn/bước/node ≤ `DEFAULT_MAX_NODES=150`), thứ tự tất định; chạm trần/truncated ⇒ `complete=false` | dừng đúng giới hạn; thứ tự ổn định giữa 2 lượt | phụ lục §2; F-074 BR-1 |
| BR-13 | Suite qua hợp đồng M-032 (F-108/F-109 + `test_suites` UNIQUE(project_id,name)/`suite_cases` v10): 1 suite / app, ≥1 case / flow, ≥1 assertion mobile F-077 hoặc assertion library; case gắn `target_bindings` `android` + app_ref, `case_id` theo nội dung | 0 suite/case trùng khi tái sinh; `target_kind='android'`; 0 assertion web | phụ lục §2 "sinh suite (nghiệm thu E2E)"; M-032 module-brief; migrations.py:660-675 |
| BR-14 | Fail-closed typed: opt-in tắt → `TARGET_DISABLED` 0 spawn/0 ghi; thiếu tool → `TOOL_UNAVAILABLE`; stale/ambiguous giữa lượt → dừng nhánh, `complete=false`; iOS → `UNSUPPORTED_PLATFORM`; giới hạn sai → `INVALID_ARGS`; lạ → `NOT_FOUND` | đúng mã + HTTP status `errors.py`; 0 fallback | F-074 BR-2/BR-3; F-075; F-076; phụ lục §5 |
| BR-15 | Zero-leak: mọi text node/name/value, expected/step, response/log qua `SecretMasker` đóng băng trước khi lưu/trả (kể cả config profile); 0 cây UI thô tới LLM; 0 mạng | 0 literal secret trong 6 bảng + `test_cases`/`test_suites`/response/log | F-077 BR-9; ADR-006; AGENTS.md KB-006 |
| BR-16 | Bề mặt: route mới trên `targets_router` cùng token gate (401 trước khi đọc thân, body giới hạn, 413) + `targets.enabled`; không UI mới; giữ nguyên envelope/error map/`SCHEMA_VERSION=10`/`ipc.schema.json`; không dependency/vision/Appium; không chạm `desktop.py` | 401 thiếu token; test F-074..F-077 xanh; `check_layers.py` exit 0 | phụ lục §4 §5; F-074 AC-7; module-brief §Purpose |
| NFR-5 | Security — zero-leak | 0 secret thô trong SiteModel/test case/suite/response/log | ADR-006; kế hoạch §6.2 |
| NFR-6 | Reliability/Performance — quét có giới hạn | ≤150 node/snapshot; lượt quét kết thúc trong giới hạn màn/bước; replay fixture offline tất định | F-074 BR-1; F-075 NFR-2 |
| NFR-7 | Compatibility — schema/IPC/dependency | `SCHEMA_VERSION=10` không bước `_LADDER` mới; `ipc.schema.json` byte-identical; `pyproject.toml` không dependency mới; `check_layers.py` exit 0 | F-074 NFR-3; phụ lục §5 |

## Ràng buộc & Ranh giới dữ liệu/Quyền
- **Dữ liệu:** đọc/ghi `target_profiles`/`target_snapshots` (v7, F-074), 6 bảng SiteModel (`site_models`/`pages`/`elements`/`flows`/`flow_edges`/`api_ops`, M-010/F-035), `test_cases` + `target_bindings` (v7), `test_suites`/`suite_cases` (v10, M-032/F-108); không bảng mới; ghi qua single-writer queue như F-106; thay đổi nhiều bảng trong 1 giao dịch.
- **Quyền:** mọi cổng vào sau `_require_settings_token` (401 trước khi đọc body, body quá cỡ 413) + opt-in `targets.enabled` theo project (mặc định `false`); quét chỉ điều hướng app đích qua `adb` allowlist (`shell=False`, serial/app_ref qua regex hiện có); không mạng ngoài loopback; không sửa Rust/`ipc.schema.json`; không đọc/copy `knowledges/` (D-10).
- **Giả định:** giới hạn quét mặc định (màn/bước) [CẦN BỔ SUNG: giá trị mặc định của giới hạn quét]; tên suite mặc định theo `app_ref` [CẦN BỔ SUNG: quy tắc đặt tên suite]; quét chỉ điều hướng, không điền form (OD-4).

## Quyết định mở
- **OD-1** — Tên/route bề mặt quét + sinh suite: mặc định entry service trong `app/targets/` + route mới trên `targets_router` cạnh `/targets/*`, không UI mới. Owner: engineering-solution-designer.
- **OD-2** — Khoá định danh màn hình trong `pages.url`/`canonical_url` (đề xuất `android://<package>/<screen-key>`) và thứ tự bậc locator mobile (`resource_id` > content-desc/name > text/class > bounds), tận dụng cột hiện có (0 migration). Owner: engineering-solution-designer.
- **OD-3** — Điểm nối sinh suite với M-032/F-108/F-109 (cách tạo/upsert suite, lưu case, tham chiếu assertion); F-122 tiêu thụ, không định nghĩa lại. Mặc định: repository `create_suite`/`add_suite_case` + persist case kiểu M-011; assertion = `MACHINE_CHECK_KINDS` F-077. Owner: engineering-solution-designer (+ M-032).
- **OD-4** — Có tự điền form trong lượt quét mobile (tương tự M-010/F-105, cần `type` dữ liệu fixture) không. Mặc định: không, chỉ điều hướng. Owner: product owner.
