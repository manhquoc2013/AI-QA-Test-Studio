---
module: M-022
feature: F-123
stage: engineering-business-analyst
output: lean
source: "phu-luc-P9-dang-ky-module-feature.md (M-022/F-123, mục tiêu 2, §4); module-brief M-022 §Purpose; F-078/F-079 briefs; design/00-design-plan.md S1-S4d; qa/07-qa-report-w1.md; TRI-1797929801218-4563"
features: F-123
depends-on: M-022/F-078; M-002/F-106 (v10 `test_suites`/`suite_cases` + Repository suite methods); M-032/F-108 (service TestSuite, chưa có); M-010 (F-032/F-034/F-035); M-011
---

# Lean Spec — F-123 Desktop Accessibility Scan & Suite (M-022, desktop-e2e-scan)

Rework attempt 2: đồng bộ với design S1-S4d + oracle QA wave-1 (AC-13..AC-19 giữ nguyên id) — `DesktopScanResult` thêm `error_code`/`error_count`; enum `truncated_reason`; lỗi mid-scan trả partial KHÔNG ghi DB; `TAP_ROLES`/role alias; OD-1..OD-5 chốt; rework 3 (settlement F-123/F-124): AC-18(c)/AC-19 điều kiện hoá "vision tắt/mặc định", hook `vision_assist=None` additive mặc định tắt do F-124 sở hữu.
## Scope & Non-Goals
In: `scan_desktop_app` trong `app/targets/desktop.py` — quét state-space desktop qua `TargetCore`/`DesktopTargetAdapter` (envelope `target-snapshot/1`, cây ≤150 node), BFS giới hạn (`max_states=15`, `max_depth=2`, `max_errors=3`), dedupe `content_hash` bỏ ref, `url=desktop://<profile_id>/<content_hash>`; SiteModel qua `build_element_model`/`build_flow_graph`/`SiteModelStore.save`; sinh case (`generate_all`+`persist_case_set`, M-011) + upsert 1 TestSuite (`test_suites`/`suite_cases` v10 qua Repository methods); chỉ sau cổng opt-in `targets.enabled`.
Out: vision/OCR fallback + hook `vision_assist` trong `scan_desktop_app` (M-025/F-124 sở hữu; additive, mặc định tắt); LLM/label luồng/coverage-gap (F-107, M-035); assertion library (F-109); service/API `/suites*`, campaign run, UI "Bộ test" (F-108, F-121); route/CLI mới; gõ dữ liệu/submit form (M-012); chặn ngữ nghĩa hành động phá huỷ; `max_taps`; sửa `core.py`, adapter mobile/ios/web (F-122), `migrations.py`, `repository.py`, `test_artifact.py`, `generator/*`, `explorer/*`, `apps/**`, `crates/**`, `ipc.schema.json`; dependency runtime mới; copy `knowledges/` (D-10).

## Actors & Flows
Actors: local user/tester (bật opt-in, tạo profile `desktop`, gọi scan); agent runtime/caller (gọi `scan_desktop_app(project_id, profile_id, *, core, repository, ...)`, nhận dữ liệu đã mask); `agent-desktop` CLI/MCP (driver ngoài, chỉ sau cổng opt-in); machine suite builder (M-011 generator + Repository v10, local/pure); anonymous network caller (none — không thêm route).
Main: opt-in đọc lại tại thời điểm gọi (fail-closed) → kiểm profile ownership/kind → snapshot entry state → `content_hash`/url (`title` = window node name else `app_ref` else `"desktop"`) → BFS: tap candidate `TAP_ROLES={button,link,checkbox,radio}` → snapshot B → hash mới ⇒ page depth+1, luôn ghi edge `(A,B,{page_url,role,name})` → reset `launch` + replay `(role,name)` khi cần → elements (`build_element_model`, attributes rỗng, role alias) + flows (`build_flow_graph`, `flow-<i>-<hash12>`, entry_url = entry page) → `site_hash` tất định (không ref/snapshot id) → `SiteModelStore.save` → `generate_all` + `persist_case_set` → upsert `test_suites` `desktop-scan:<profile_id>` (`criteria_json={site_hash,truncated_reason,profile_id}`) + `suite_cases` theo `order_no` → trả `DesktopScanResult`.
Alternate: state lặp ⇒ không thêm page, không xếp hàng lại, transition tới page cũ vẫn ghi; `truncated=true` ⇒ `truncated_reason="tree_truncated"`, không tap node ngoài cây; thiếu `app_ref` hợp lệ ⇒ `"no_app_ref"`, chỉ quét entry; 0 flow/0 case ⇒ không suite rỗng (`suite_id=None`, `case_count=0`, SiteModel vẫn lưu); scan lại cùng fixture ⇒ cùng `site_hash`/suite/case, 0 membership write.
Error: opt-in vắng/false (`settings=None`) ⇒ `TARGET_DISABLED` 403 trước mọi side effect; profile mất ⇒ `NOT_FOUND`; kind ≠ `desktop` ⇒ `INVALID_ARGS`; thiếu tool ⇒ `TOOL_UNAVAILABLE` 503 (0 row/artifact); snapshot/`TOOL_UNAVAILABLE` giữa chừng ⇒ dừng typed, trả partial KHÔNG ghi DB, không ghi đè bản cũ; lỗi `act` khác (`STALE_REF`/`TARGET_ERROR`/…) ⇒ `error_count += 1`, bỏ candidate, tới `max_errors` ⇒ `truncated_reason="max_errors"`; replay mismatch ⇒ `"navigation_error"`; DB lỗi ⇒ rollback 0 row.

## Acceptance Index
| Feature | AC (priority) | Tệp chạm | Cổng | Unhappy-path · edge |
|---|---|---|---|---|
| F-123 Desktop Accessibility Scan & Suite | AC-13..AC-19 (Must) | `app/targets/desktop.py`; test mới `tests/test/test_target_desktop_scan.py` | opt-in trước mọi side effect; SiteModel + suite round-trip tất định; `test_suites`/`suite_cases` idempotent | boundary (opt-in tắt, profile/kind/tool sai, cây >150 node, `no_app_ref`, trần `max_states`/`max_depth`/`max_errors`), error (state lặp, `STALE_REF`/`TARGET_ERROR`, `TOOL_UNAVAILABLE` giữa chừng, `navigation_error`, DB fail rollback), empty (0 flow ⇒ 0 suite), leak (secret → `[REDACTED_*]`, 0 raw log) |

## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | Opt-in mặc định tắt, cổng trước mọi side effect: `targets.enabled=false`/`settings=None` ⇒ `TARGET_DISABLED` 403 (0 spawn, 0 row); profile sai ⇒ `NOT_FOUND`/`INVALID_ARGS`, thiếu tool ⇒ `TOOL_UNAVAILABLE` 503; dùng key đã có, `TARGET_SETTING_KEYS` giữ nguyên `("targets.enabled",)` default `false` | module-brief; `settings/registry.py:421-429`; `targets/core.py:150-154`; design S2 |
| BR-2 | State = nội dung a11y bỏ ref (`[role,name,value,depth,enabled,clickable,parent_ordinal]`); `url=desktop://<profile_id>/<content_hash>`; state lặp không tạo page/không expand lại; BFS thứ tự phát hiện; cùng fixture ⇒ cùng `site_hash`; `SiteModelStore.save` idempotent theo `(project_id, site_hash)` | M-010 F-032/F-035/F-059; `explorer/store.py:48-101`; F-078 AC-3; design S3/S4b |
| BR-3 | Element sinh qua `build_element_model` (ladder role+name, attributes rỗng, alias `text_field`/`textfield`/`text_area`/`textarea`→`textbox`, `check_box`→`checkbox`, `radio_button`→`radio`; chỉ role `INTERACTIVE_ROLES`); ref chỉ provenance; trùng role+name cùng page ⇒ `ambiguous`/`review_flag`; candidate tap chỉ `TAP_ROLES={button,link,checkbox,radio}` | `explorer/element_model.py:54-113`; F-078 AC-3; design S1/S3b/S4 |
| BR-4 | Ngân sách hữu hạn: `max_states=15`, `max_depth=2`, `max_errors=3` (override; biên sai ⇒ `INVALID_ARGS`); `truncated_reason` ∈ `{max_states,max_depth,tree_truncated,no_app_ref,max_errors,navigation_error}` (precedence: mã fatal → stop reason đầu tiên → `tree_truncated`); lỗi snapshot/`TOOL_UNAVAILABLE` giữa chừng ⇒ dừng typed, partial KHÔNG ghi DB, không ghi đè bản cũ; lỗi `act` khác đếm `error_count`; 0 traceback | `targets/errors.py:7-20`; F-078 AC-3; tiền lệ M-010/F-031; design S3b/S3c; số mặc định: BA |
| BR-5 | Lưu SiteModel nguyên tử rồi mới sinh suite: `generate_all`+`persist_case_set` → upsert 1 `test_suites` (`desktop-scan:<profile_id>`, `criteria_json={site_hash,truncated_reason,profile_id}`) + `suite_cases` theo `order_no` qua Repository v10; chạy lại 0 membership write; 0 flow/0 case ⇒ không suite rỗng (`suite_id=None`); partial do ngân sách vẫn lưu + ghi `truncated_reason`; DB lỗi ⇒ rollback | P9 M-022/F-123; `migrations.py:656-675`; `repository/repository.py:1531-1813`; `generator/__init__.py:114`, `generator/case.py:312`; design S4b/S4c; tên suite: BA |
| BR-6 | Khi vision tắt/mặc định (hook `vision_assist` F-124 tắt mặc định): zero-leak + không vision/LLM/mạng + không gõ ô nhập (`text_field`/`textarea`/`textbox` chỉ là element, 0 lần act); log chỉ ids/counts/`truncated_reason`/mã lỗi; secret ⇒ `[REDACTED_*]`; D-10 | module-brief; AGENTS.md KB-006/ADR-006, ADR-003, D-10; design S4d; F-124 brief:57 |
| BR-7 | Phạm vi file: chỉ `app/targets/desktop.py` (+ test mới; `scan_desktop_app` có thể mang kw-only tuỳ chọn mặc định tắt `vision_assist=None` + import `app.vision.scan_assist`/`app.vision.redact` do F-124 sở hữu — hook tắt ⇒ hành vi F-123 y hệt, oracle F-123 chạy vision tắt); không đổi `migrations.py` (`SCHEMA_VERSION=10`), `core.py`, adapter mobile/ios/web, `repository.py`, `test_artifact.py`, `generator/*`, `explorer/*`, `apps/**`, `crates/**`, `ipc.schema.json`; 0 dependency runtime mới; envelope keys + `ERROR_CODES`/`HTTP_STATUS` không đổi | P9 §4 (file-disjoint với F-122); `migrations.py:39,659-675`; `targets/errors.py:7-20`; design Compatibility |

## NFRs
| ID | Quality characteristic | Requirement | Target | Source |
|---|---|---|---|---|
| NFR-1 | Determinism | Cùng fixture ⇒ cùng page/element/edge theo thứ tự, cùng `site_hash`; 2 lần save = 1 row SiteModel; 2 lần scan = 1 suite/case set | 0 khác biệt giữa 2 lần chạy; 0 row trùng | M-010 NFR-2; F-035 AC-3; BR-2/BR-5 |
| NFR-2 | Security / zero-leak | Opt-in đọc lại tại thời điểm gọi, fail-closed; khi vision tắt/mặc định: chỉ envelope đã mask; 0 secret thô trong model/suite/artifact/log; 0 LLM/mạng/vision | leak-scan 0; 0 outbound; 403 + 0 spawn | KB-006/ADR-006, ADR-003; BR-1/BR-6; design S2/S4d; F-124 brief:57 |
| NFR-3 | Reliability / bounded | Quét luôn kết thúc hữu hạn: `page_count ≤ max_states`, `depth ≤ max_depth`, ≤150 node/state; lỗi giữa chừng trả typed hoặc partial không ghi DB, 0 traceback | `page_count ≤ max_states`; `depth ≤ max_depth`; `error_count` ≤ `max_errors` | BR-4; F-078 AC-3; design S3b/S3c |
| NFR-4 | Compatibility / regression | Hành vi snapshot/act/envelope desktop không đổi; test F-078/F-079 xanh; ruff + `check_layers.py` xanh; `SCHEMA_VERSION=10` không đổi; deps không đổi | 0 test hiện có đỏ; exit 0 cho ruff và `check_layers.py` | P9 §4; F-078/F-079; BR-7 |

## Constraints & Data / Permission Boundaries
- Chỉ ghi `app/targets/desktop.py` + `tests/test/test_target_desktop_scan.py`; dùng nguyên `app/explorer/*`, `app/generator/*`, `app/targets/{core,envelope,errors,store}.py`, `app/repository/repository.py` (suite methods :1531-1813), `app/storage/migrations.py`, `app/settings/registry.py`; hook `vision_assist=None` additive mặc định tắt trong `scan_desktop_app` thuộc M-025/F-124.
- Không migration (`SCHEMA_VERSION=10`); `test_suites`/`suite_cases` ghi qua Repository v10 trong cùng `project_id`, FK cascade; `DesktopScanResult` 10 trường (`site_hash, page_count, element_count, flow_count, edge_count, case_count, suite_id, truncated_reason, error_count, error_code`).
- 1 local user, không auth/RBAC (Q-04); không thêm route mạng; không lưu raw tree/secret; `agent-desktop` không nhận raw secret; không ghi ngoài evidence root/DB; BA chỉ ghi tài liệu trong feature folder, không sửa mã nguồn/`docs/intel/**`.

## Open Decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | Seam tạo/cập nhật TestSuite: service M-032/F-108 hay Repository v10 (`[CẦN BỔ SUNG: chữ ký API TestSuite của M-032/F-108]`) | ĐÃ CHỐT: Repository v10 methods (`list_suites`/`create_suite`/`update_suite`/`list_suite_cases`/`add_suite_case`/`remove_suite_case`/`reorder_suite_cases`, `repository.py:1531-1813`); swap sang service M-032 khi có | M-032/F-108 design |
| OD-2 | Cách quay lại state gốc sau mỗi tap, ngân sách lỗi | ĐÃ CHỐT: reset `launch` (node ref bắt buộc) + replay `(role,name)`, hash mismatch ⇒ `navigation_error`; `max_errors=3` | engineering-solution-designer |
| OD-3 | `DesktopScanResult` và tập role được tap | ĐÃ CHỐT: dataclass 10 trường (nhận `error_code`/`error_count` do design bổ sung); `TAP_ROLES={button,link,checkbox,radio}`; alias role ở BR-3; `tab`/`menu_item` chưa model (M-010/F-032) | engineering-solution-designer |
| OD-4 | Chặn hành động phá huỷ (xoá/lưu/thoát) | Giữ: chỉ dựa opt-in + trần quét; dừng typed khi app đóng/biến mất; `max_taps` để follow-up | owner sản phẩm / engineering-solution-designer |
| OD-5 | `title` page khi snapshot không có window title | ĐÃ CHỐT: node role `window` đầu tiên có name (lowercase) else `app_ref` else `"desktop"` | engineering-solution-designer |
