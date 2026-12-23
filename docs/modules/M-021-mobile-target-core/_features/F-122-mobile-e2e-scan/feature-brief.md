---
id: F-122
name: "Mobile E2E Context Scan & Suite"
slug: mobile-e2e-scan
module-id: M-021
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:05Z"
last-updated: "2026-12-23T00:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/targets/android.py
  - services/agent-orchestrator/app/targets/core.py
  - services/agent-orchestrator/app/targets/envelope.py
  - services/agent-orchestrator/app/targets/errors.py
  - services/agent-orchestrator/app/targets/mobile_evidence.py
  - services/agent-orchestrator/app/targets/ios.py
  - services/agent-orchestrator/app/explorer/store.py
  - services/agent-orchestrator/app/generator/case.py
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/app/storage/migrations.py
---

# Feature: Mobile E2E Context Scan & Suite

## Description

F-122 bổ sung năng lực "tự quét app Android → SiteModel → sinh suite nghiệm thu E2E" cho M-021 bằng cách tái dùng adapter Android đã có (F-074/F-075: `app/targets/core.py` + `android.py` qua `adb` + `uiautomator dump`, envelope `target-snapshot/1`, ref `@<sid>:eN`, action `tap/back/launch`, lỗi typed) và kho SiteModel hiện hữu (M-010/F-035 `SiteModelStore` — 6 bảng `site_models`/`pages`/`elements`/`flows`/`flow_edges`/`api_ops`). Một lượt quét có giới hạn mở app từ profile Android đã opt-in, đi qua các màn hình bằng cách tap phần tử tương tác và back, ghi mỗi màn hình phân biệt thành `page`, phần tử tương tác thành `element` kèm bậc locator, chuyển màn thành `flow_edge`, đường đi từ màn khởi đầu thành `flow`. Từ SiteModel đó, F-122 sinh một TestSuite nghiệm thu E2E qua hợp đồng M-032 (F-108/F-109: bảng `test_suites`/`suite_cases` schema v10 đã có từ M-002/F-106, repository `create_suite`/`add_suite_case`; thư viện assertion dùng chung) với các case mobile có assertion lấy từ machine check mobile F-077 (`ui_contains`/`ui_not_contains`/`role_state`/`app_running`), gắn `target_bindings` `target_kind='android'` và `app_ref`. Toàn bộ đường quét vẫn opt-in (`targets.enabled=false` mặc định), mask secret trước khi lưu, không thêm bảng/migration/dependency, không Appium/vision; iOS F-076 vẫn hoãn (cần macOS runner).

## Business Intent

Đóng góp của M-021 vào mục tiêu 2 ("Tự quét Web/App/Mobile → bộ test") của báo cáo rà soát 2026-12-22: rút ngắn vòng tạo test app Android từ "viết tay từng bước theo thiết bị" xuống "quét một lần có kiểm soát → có SiteModel + suite E2E chạy được", đối xứng với luồng web M-010/F-105, mà không phá vỡ các bất biến an toàn đã phát hành của M-021 (opt-in tắt mặc định, zero-spawn khi tắt, zero-leak secret, không migration/dependency mới).

## Flow Summary

Luồng chính: (1) operator bật `targets.enabled=true` cho project và có profile Android (F-074: `app_ref`, serial) → (2) gọi quét mobile kèm giới hạn (màn hình/bước/node) qua bề mặt targets → (3) vòng quét dùng adapter Android: `launch` → `snapshot` (envelope `target-snapshot/1`, mỗi node có ref `@<sid>:eN`, role, name, resource_id, bounds) → chọn node tương tác theo thứ tự tất định → `tap` ref hiện hành → `snapshot` màn mới → ghi màn/phần tử/cạnh; `back` để quay lại; dừng khi hết màn mới hoặc chạm giới hạn → (4) lưu SiteModel qua `SiteModelStore` (uuid5 theo khoá nghiệp vụ, lưu lại cùng app không nở dòng) → (5) sinh suite: mỗi flow có ≥1 case (bước replay launch → tap sequence theo bậc locator), ≥1 assertion mobile (`ui_contains`/…), case id theo nội dung nên tái sinh không trùng; tạo/cập nhật 1 TestSuite theo `(project_id, name)`; `suite_cases` xếp thứ tự; `target_bindings` gắn `android` + `app_ref`. Luồng thay thế: quét lại cùng app trạng thái cũ ⇒ cùng `site_model_id`/`site_hash`, 0 dòng mới; trạng thái app đổi ⇒ SiteModel phiên bản mới, `latest()` trả bản mới nhất; suite sinh lại từ cùng SiteModel ⇒ 0 case mới. Luồng lỗi: `targets.enabled=false` ⇒ `TARGET_DISABLED` (403), 0 lệnh thiết bị, 0 dòng ghi; thiếu `adb`/uiautomator ⇒ `TOOL_UNAVAILABLE` (503); ref cũ giữa lượt (`STALE_REF`) / mơ hồ (`AMBIGUOUS_TARGET`) ⇒ dừng nhánh đó, giữ màn đã thấy, đánh dấu `complete=false`, không thử sang phần tử khác; app không còn chạy/rời app ⇒ lỗi typed + kết quả dở dang `complete=false`; yêu cầu quét iOS ⇒ `UNSUPPORTED_PLATFORM` (F-076 hoãn); giới hạn sai ⇒ `INVALID_ARGS`; project/profile lạ ⇒ `NOT_FOUND`.

## Acceptance Criteria

- AC-26 (Must): Given project P có profile Android hợp lệ (F-074/F-075: `target_profiles.kind='android'`, `app_ref` + serial/device_ref) và `targets.enabled=true`, when chạy một lượt quét mobile với giới hạn cho trước, then vòng quét chỉ dùng adapter Android hiện có (`adb` + `uiautomator dump`, envelope `target-snapshot/1`, ref `@<sid>:eN`, action allowlist `launch`/`tap`/`back`, `shell=False`, không công cụ ngoài `adb`) để đi từ màn khởi đầu qua các phần tử tương tác nhìn thấy và lưu SiteModel cho P qua `SiteModelStore` vào đúng 6 bảng hiện hữu (`site_models`, `pages`, `elements`, `flows`, `flow_edges`, `api_ops`; không bảng mới): mỗi màn hình phân biệt thành 1 `page`, mỗi phần tử tương tác thành 1 `element` (role, name, bậc locator ổn định), mỗi chuyển màn thành 1 `flow_edge` (tap phần tử ở màn A → màn B; back B → A), đường từ màn khởi đầu thành `flow`; kết quả trả về gồm `site_model_id`, số page/flow và cờ `complete`; snapshot chạm trần `DEFAULT_MAX_NODES=150` hoặc chạm giới hạn quét ⇒ `complete=false` và không bịa thêm màn/bước [nguồn: phu-luc-P9 §2 dòng `M-021/F-122` "scan app Android qua ADB/UIAutomator → SiteModel → sinh suite (nghiệm thu E2E)"; phu-luc-P9 §7 "2. Tự quét Web/App/Mobile → bộ test | `M-010/F-105` + `M-021/F-122` + `M-022/F-123` + `M-025/F-124`"; module-brief.md §Purpose "adapter Android (adb + uiautomator dump)"; services/agent-orchestrator/app/targets/android.py; app/explorer/store.py (6 bảng, uuid5)] [derived: khoá định danh màn hình và thứ tự bậc locator mobile do design chốt (OD-2); đường đi từ màn khởi đầu ánh xạ thành `flow`; giới hạn quét mặc định — [CẦN BỔ SUNG: giá trị mặc định của giới hạn quét]]

- AC-27 (Must): Given cùng trạng thái app (cùng cây UI, cùng giới hạn) hoặc app đã đổi trạng thái (thêm màn/cạnh), when chạy quét hai lần (hoặc quét lại), then mỗi lượt kết thúc trong giới hạn (số màn/số bước/node mỗi snapshot ≤150), thứ tự duyệt tất định không phụ thuộc thứ tự phát hiện; cùng trạng thái ⇒ cùng `site_model_id`/`site_hash` và lần lưu thứ hai thêm 0 dòng vào 6 bảng SiteModel (`uuid5` theo khoá nghiệp vụ); trạng thái đổi ⇒ SiteModel mới được tạo, dòng cũ giữ nguyên, `SiteModelStore.latest(P)` trả bản mới nhất [nguồn: app/explorer/store.py docstring "Ids are ``uuid5`` over the business key, so saving the same site twice is a no-op: same hash, same id, no row growth (AC-3)"; phu-luc-P9 §2 F-122] [derived: tính tất định theo thứ tự và giới hạn quét tường minh; giữ lịch sử SiteModel]

- AC-28 (Must): Given SiteModel quét Android của P và hợp đồng TestSuite M-032 (F-106 schema v10: `test_suites` UNIQUE(project_id, name), `suite_cases(suite_id, case_id, order_no)`; F-108 CRUD; F-109 assertion), when yêu cầu sinh suite nghiệm thu từ lượt quét, then tạo hoặc cập nhật đúng 1 TestSuite cho app đó trong P (không nhân đôi theo `(project_id, name)` [CẦN BỔ SUNG: quy tắc đặt tên suite]); mỗi `flow` trong SiteModel có ≥1 case trong suite với `order_no` xếp tất định, mỗi case có bước replay flow (`launch` → chuỗi `tap` theo bậc locator → `back`) và ≥1 assertion mobile thuộc `MACHINE_CHECK_KINDS` của F-077 (`ui_contains`/`ui_not_contains`/`role_state`/`app_running`) hoặc assertion library M-032/F-109 — không selector/CSS web; mỗi case truy vết được về page/flow nguồn, gắn `target_bindings` `target_kind='android'` + `app_ref`, `case_id` suy từ nội dung nên sinh lại từ cùng SiteModel thêm 0 dòng; SiteModel có 0 flow ⇒ từ chối typed hoặc suite rỗng được đánh dấu, không sinh case giả pass [nguồn: phu-luc-P9 §2 dòng F-122 "sinh suite (nghiệm thu E2E)"; phu-luc-P9 §3 đợt 2 "`M-021/F-122` | Cần `M-032`"; M-032 module-brief "Thực thể TestSuite hạng nhất (bảng test_suites + suite_cases, CRUD, chạy suite thành campaign) và thư viện assertion tái dùng"; app/storage/migrations.py:660-675; app/repository/repository.py:1531-1800; app/targets/mobile_evidence.py:6-11] [derived: 1 case / flow; assertion lấy từ machine check mobile sẵn có; sinh lại idempotent theo case_id theo nội dung]

- AC-29 (Must): Given `targets.enabled=false` (mặc định) hoặc thiếu công cụ hoặc phiên thiết bị lỗi giữa lượt, when gọi quét/sinh suite, then fail-closed theo đúng bảng mã F-074 (`app/targets/errors.py`): opt-in tắt ⇒ `TARGET_DISABLED` (403), 0 subprocess `adb`, 0 dòng ghi; thiếu `adb`/uiautomator ⇒ `TOOL_UNAVAILABLE` (503); ref cũ giữa lượt ⇒ `STALE_REF` (409), mơ hồ ⇒ `AMBIGUOUS_TARGET` (409): dừng nhánh đó, giữ dữ liệu đã quét, `complete=false`, không fallback sang phần tử khác; app không còn chạy/rời app ⇒ lỗi typed + `complete=false`; yêu cầu quét iOS ⇒ `UNSUPPORTED_PLATFORM` (501) (F-076 hoãn); project/profile lạ ⇒ `NOT_FOUND` (404); giới hạn sai kiểu/≤0/vượt trần ⇒ `INVALID_ARGS` (422); không exception 500 và message không chứa output thiết bị thô [nguồn: F-074 BR-2/BR-3; F-075; F-076; module-brief.md §Purpose "iOS Simulator (axe/simctl, fail typed khi thiếu UDID/macOS)", "mọi adapter ngoài opt-in mặc định tắt (targets.enabled=false)"; phu-luc-P9 §2 "iOS F-076 vẫn hoãn (cần macOS runner)"]

- AC-30 (Must): Given cây UI màn Android chứa literal secret (API key, JWT, password, connection string, private key) và config profile có `api_key`, when quét và sinh suite, then mọi node name/value, bước, expected, response và log được lưu/trả chỉ chứa placeholder `[REDACTED_*]` theo ngữ cảnh của `SecretMasker` đóng băng (`password=…` → `_PASSWORD`; `api_key=…`/Bearer → `_API_KEY`; JWT độc lập `eyJ…` → `_JWT`; chuỗi kết nối → `_CONN_STR`; private key → `_PRIVATE_KEY`) và 0 literal secret trong 6 bảng SiteModel, `test_cases`, `test_suites`, `suite_cases`, response, log; không gửi XML/HTML thô hay cây UI cho LLM; quét/sinh suite thực hiện 0 lời gọi mạng; lượt quét chỉ hành động điều hướng (`launch`/`tap`/`back`), không `type` văn bản hay bí mật [nguồn: phu-luc-P9 §5 "Bắt buộc xuyên suốt: SecretMasker trước mọi lời gọi LLM ..."; module-brief.md §Purpose; AGENTS.md KB-006/ADR-006; ADR-003; M-021 BR-9] [derived: lượt quét chỉ điều hướng, không nhập liệu]

- AC-31 (Must): Given client gọi bề mặt targets có token service (cơ chế `_require_settings_token` hiện có), when gọi quét/sinh suite qua route mới trên `app/api/targets_router.py` cạnh `/targets/profiles|snapshot|act` (tên route/phương thức do design chốt — OD-1) hoặc entry service tương ứng trong `app/targets/`, then thiếu/sai token ⇒ 401 trước khi đọc thân; thân request vượt giới hạn ⇒ 413 trước khi parse; có token + opt-in hợp lệ ⇒ 200 với `site_model_id`/`suite_id`/số page-flow-case/cờ `complete`; route mới đi qua đúng cổng `targets.enabled` (không bypass); không thêm màn hình/UI mới (UI suite thuộc M-020/F-121) [nguồn: F-074 lean spec "API `/targets/profiles|snapshot|act` (`app/api/targets_router.py` gắn sau `_require_settings_token`)"; app/api/targets_router.py:1-10; phu-luc-P9 §2] [derived: nguồn không nêu giao diện; bề mặt vào là route targets sẵn có; UI thuộc F-121]

- AC-32 (Must): Given module M-021 đã phát hành (F-074..F-077) và workspace hiện tại, when thêm quét mobile + sinh suite, then các test hiện có của M-021 (`test_target_adapter_core.py`, `test_target_android.py`, `test_target_ios.py`, `test_target_mobile_evidence.py`) vẫn xanh không nới kỳ vọng; envelope `target-snapshot/1`, `HTTP_STATUS`/`ERROR_CODES`, `SCHEMA_VERSION=10` (không sửa `migrations.py`, không bước `_LADDER` mới), `ipc.schema.json` byte-identical, `app/browser/a11y_snapshot.py` và `app/security/secret_masker.py` đóng băng không đổi; không thêm dependency runtime (`pyproject.toml`), không Appium, không vision (M-025/F-124), không sửa `app/targets/desktop.py` (M-022/F-123); `python scripts/check_layers.py` exit 0 [nguồn: phu-luc-P9 §4 "`app/targets/*` | `M-021/F-122` ... vs `M-022/F-123` (desktop) | File rời nhau"; phu-luc-P9 §5 "Bất biến tầng: `python scripts/check_layers.py`"; module-brief.md §Purpose "Không đổi IPC Rust, không vision, không Appium runtime"; F-074 NFR-3]

## In Scope

- Lượt quét app Android bằng adapter F-075 hiện có (`adb` + `uiautomator dump`, envelope `target-snapshot/1`, action `launch`/`tap`/`back`, `shell=False`) dưới cổng opt-in `targets.enabled`.
- Dựng SiteModel từ kết quả quét và lưu qua `SiteModelStore` (6 bảng hiện hữu; uuid5 theo khoá nghiệp vụ; giữ lịch sử khi app đổi trạng thái).
- Sinh TestSuite nghiệm thu E2E qua hợp đồng M-032: 1 suite / app, ≥1 case / flow với bước replay và ≥1 assertion mobile (F-077 hoặc assertion library), case truy vết về page/flow nguồn, `target_bindings` `android` + `app_ref`, tái sinh idempotent.
- Bề mặt vào: route mới trên `targets_router` cạnh `/targets/*` sau token gate + opt-in (hoặc entry service trong `app/targets/`); lỗi typed fail-closed theo bảng mã F-074; zero-leak secret; giới hạn quét tường minh và tất định.

## Out of Scope

- Quét iOS Simulator (F-076 hoãn — cần macOS runner); yêu cầu quét iOS chỉ trả `UNSUPPORTED_PLATFORM`.
- Vision fallback cho luồng quét (M-025/F-124); quét desktop/accessibility app native (M-022/F-123); quét web (M-010/F-105).
- Tự điền form trong lượt quét (`type` dữ liệu fixture, bắt field rule kiểu F-105) — xem OD-4.
- Định nghĩa/sở hữu TestSuite entity, CRUD/API suite, assertion library, schema assertion (M-032/F-108/F-109), schema v10/`migrations.py` (M-002/F-106), UI workbench suite (M-020/F-121).
- Appium runtime, dependency runtime mới, migration/DDL/`SCHEMA_VERSION`, đổi Rust/IPC/`ipc.schema.json`, sửa file đóng băng `a11y_snapshot.py`/`secret_masker.py`, copy mã `knowledges/` (D-10).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator cục bộ (Bearer token settings) | write | Bật `targets.enabled` (mặc định tắt), tạo/đọc profile Android (F-074), gọi quét + sinh suite qua route targets sau `_require_settings_token` (401 trước khi đọc thân, body giới hạn) |
| Caller nội bộ / agent runtime | read | Đọc SiteModel/TestSuite đã sinh để chạy hoặc lập kế hoạch; không bypass opt-in hay token gate |
| Thiết bị Android qua `adb` | — | Chỉ nhận lệnh allowlist `launch`/`tap`/`back` từ adapter F-075; không nhận `type` trong lượt quét |

## Entities

| Entity | Fields | Notes |
|---|---|---|
| MobileScanResult | `project_id`, `profile_id`, `site_model_id`, số `pages`/`flows`, `complete`, `bounds` (màn/bước/node) | Kết quả trả về của lượt quét; không bảng riêng |
| SiteModel (tái dùng M-010/F-035) | 6 bảng `site_models`/`pages`/`elements`/`flows`/`flow_edges`/`api_ops`; `page`=màn hình, `element`=node tương tác + bậc locator, `flow_edge`=chuyển màn | Lưu qua `SiteModelStore`, uuid5 theo khoá nghiệp vụ, không migration |
| TestSuite / case sinh ra (M-032) | `test_suites(id, project_id, name UNIQUE, description, criteria_json)`, `suite_cases(suite_id, case_id, order_no)`, `test_cases` (case mobile), `target_bindings(case_id, target_kind='android', app_ref)` | Bảng/CRUD thuộc M-002/F-106 + M-032/F-108; F-122 sinh nội dung case và liên kết |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-10 | Quét chỉ tái dùng adapter Android F-075 (`adb` + uiautomator, allowlist `launch/tap/back`, `shell=False`, envelope `target-snapshot/1`, ref `@<sid>:eN`, lỗi typed); không tool mới, không Appium/vision; không `type` | Lượt quét | AC-26, AC-30; phụ lục P9 §2; module-brief §Purpose |
| BR-11 | Kết quả quét ghi đúng 6 bảng SiteModel qua `SiteModelStore` (uuid5 khoá nghiệp vụ, không bảng/migration mới); cùng trạng thái ⇒ cùng id, 0 dòng mới; đổi trạng thái ⇒ bản mới giữ lịch sử | SiteModel | AC-26, AC-27; M-010/F-035 `store.py` |
| BR-12 | Quét có giới hạn tường minh (màn/bước/node ≤ `DEFAULT_MAX_NODES=150`), thứ tự tất định; chạm trần/truncated ⇒ `complete=false`, không bịa màn/bước | Lượt quét | AC-26, AC-27; F-074 BR-1 |
| BR-13 | Suite qua hợp đồng M-032 (`test_suites` UNIQUE(project_id,name)/`suite_cases` v10): 1 suite / app, ≥1 case / flow, ≥1 assertion mobile F-077 hoặc assertion library; case gắn `target_bindings` `android` + `app_ref`, `case_id` theo nội dung (tái sinh 0 dòng) | Sinh suite | AC-28; phụ lục P9 §2; `migrations.py:660-675` |
| BR-14 | Fail-closed typed: opt-in tắt → `TARGET_DISABLED` 0 spawn/0 ghi; thiếu tool → `TOOL_UNAVAILABLE`; stale/ambiguous giữa lượt → dừng nhánh, `complete=false`; iOS → `UNSUPPORTED_PLATFORM`; giới hạn sai → `INVALID_ARGS`; lạ → `NOT_FOUND`; không 500 | Quét + sinh suite | AC-29; F-074 BR-2/BR-3; F-075; F-076 |
| BR-15 | Zero-leak: mọi text node/name/value, expected/step, response/log qua `SecretMasker` đóng băng trước khi lưu/trả (kể cả config profile); 0 cây UI thô tới LLM; 0 mạng | Toàn feature | AC-30; F-077 BR-9; ADR-006; AGENTS.md KB-006 |
| BR-16 | Bề mặt: route mới trên `targets_router` cùng token gate + `targets.enabled`; không UI mới; giữ nguyên envelope/error map/`SCHEMA_VERSION=10`/`ipc.schema.json`/`desktop.py`; không dependency/vision/Appium | Toàn feature | AC-31, AC-32; phụ lục P9 §4 §5; F-074 AC-7 |

## Testing Strategy

(populated by qa stage)