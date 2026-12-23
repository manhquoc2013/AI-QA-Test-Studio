---
module: M-022
feature: F-123
stage: engineering-business-analyst
output: lean
source: "phu-luc-P9-dang-ky-module-feature.md (M-022/F-123, mục tiêu 2, §4); module-brief M-022 §Purpose; F-078/F-079 briefs; TRI-1797929801218-4563"
features: F-123
depends-on: M-022/F-078; M-032 (F-106 v10 `test_suites`/`suite_cases`, F-108 TestSuite API); M-010 (F-032/F-034/F-035); M-011
---

# Lean Spec — F-123 Desktop Accessibility Scan & Suite (M-022, desktop-e2e-scan)

## Scope & Non-Goals
In: `scan_desktop_app` trong `app/targets/desktop.py` — quét state-space ứng dụng desktop qua `DesktopTargetAdapter`/`TargetCore` (envelope `target-snapshot/1`, cây ≤150 node), BFS giới hạn (`max_states=15`, `max_depth=2`), dedupe `content_hash` bỏ ref, `url=desktop://<profile_id>/<state_hash>`; dựng SiteModel qua `build_element_model`/`build_flow_graph`/`SiteModelStore.save`; sinh case qua `generate_all`+`persist_case_set` (M-011) và giao 1 TestSuite (`test_suites`/`suite_cases` v10) idempotent; chỉ sau cổng opt-in `targets.enabled`.
Out: vision/OCR (F-124); LLM/label luồng/coverage-gap (F-107, M-035); assertion library (F-109); API `/suites*`, campaign run, UI "Bộ test" (F-108, F-121); route/CLI mới; gõ dữ liệu/submit form (M-012); sửa `core.py`, adapter mobile/ios/web (F-122), `migrations.py`, `test_artifact.py`, `generator/*`, `explorer/*`, `apps/**`, `crates/**`, `ipc.schema.json`; dependency runtime mới; copy `knowledges/` (D-10).

## Actors & Flows
Actors: local user/tester (bật opt-in, tạo profile `desktop`, gọi scan); agent runtime/caller (gọi `scan_desktop_app`, nhận dữ liệu đã mask); `agent-desktop` CLI/MCP (driver ngoài, chỉ sau cổng opt-in); machine suite builder (M-011 generator + suite store, local/pure); anonymous network caller (none — không thêm route).
Main: kiểm `targets.enabled` → snapshot entry state → hash/url → tap control tương tác → snapshot state kích hoạt → hash mới ⇒ thêm page (depth+1) + edge trigger → BFS tới hết/trúng trần → elements (`build_element_model`) + flows (`build_flow_graph`, entry_url = entry state) → `SiteModelStore.save` → `generate_all` + `persist_case_set` → upsert TestSuite `desktop-scan:<profile_id>` + `suite_cases` theo `order_no` → trả `DesktopScanResult`.
Alternate: state lặp ⇒ không thêm page, không crawl lại con; snapshot `truncated=true` ⇒ page kèm `truncated_reason`, không tap node ngoài cây; scan lại ⇒ cùng `site_hash`, 1 SiteModel, suite/case không nhân đôi; 0 flow ⇒ không suite rỗng, `case_count=0`.
Error: opt-in vắng/false ⇒ `TARGET_DISABLED` 403, 0 spawn/0 row; `STALE_REF`/`AMBIGUOUS_TARGET` ⇒ snapshot lại trong ngân sách lỗi; `TOOL_UNAVAILABLE`/app đóng ⇒ dừng typed, trả partial; lỗi DB ⇒ rollback 0 SiteModel dở dang.

## Acceptance Index
| Feature | AC (priority) | Tệp chạm | Cổng | Unhappy-path · edge |
|---|---|---|---|---|
| F-123 Desktop Accessibility Scan & Suite | AC-13..AC-19 (Must) | `app/targets/desktop.py`; test mới `tests/test/test_target_desktop_scan.py` | opt-in trước spawn; SiteModel round-trip tất định; `test_suites`/`suite_cases` idempotent | boundary (opt-in tắt, cây >150 node, trần `max_states`/`max_depth`), error (state lặp, `STALE_REF`/`AMBIGUOUS_TARGET`, `TOOL_UNAVAILABLE`/app đóng), empty (0 flow ⇒ 0 suite), leak (secret → `[REDACTED_*]`, 0 raw log) |

## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | Opt-in mặc định tắt: `targets.enabled=false` ⇒ `TARGET_DISABLED` 403 trước mọi side effect (0 spawn, 0 row); dùng key đã có, không thêm setting key | module-brief; `settings/registry.py:421-427`; `targets/core.py:150-154` |
| BR-2 | State = nội dung a11y bỏ ref; `url=desktop://<profile_id>/<state_hash>`; state lặp không tạo page/không crawl con; BFS thứ tự ổn định; cùng fixture ⇒ cùng `site_hash`; `SiteModelStore.save` idempotent theo `(project_id, site_hash)` | M-010 F-032/F-035/F-059; `explorer/store.py:48-101`; F-078 AC-3 |
| BR-3 | Element sinh qua `build_element_model` (ladder role+name, attributes rỗng); ref `@<sid>:eN` chỉ provenance, không locator; trùng role+name ⇒ `ambiguous`/`review_flag`; node disabled/không tương tác bị bỏ | `explorer/element_model.py:54-113`; F-078 AC-3 |
| BR-4 | Ngân sách mặc định `max_states=15`, `max_depth=2` (override được); trần ⇒ dừng an toàn + `truncated_reason`; cây >150 node ⇒ ghi page kèm `truncated_reason`, không tap node ngoài cây; lỗi typed ⇒ tiếp tục trong ngân sách lỗi, trả partial | `targets/errors.py:7-20`; F-078 AC-3; tiền lệ M-010/F-031; số mặc định: BA |
| BR-5 | Lưu SiteModel nguyên tử rồi mới sinh suite: `generate_all`+`persist_case_set` → 1 `test_suites` (`desktop-scan:<profile_id>`, `criteria_json` có `site_hash` + `truncated_reason`) + `suite_cases` theo `order_no`; chạy lại không nhân đôi; 0 flow ⇒ không suite rỗng | P9 M-022/F-123; `migrations.py:656-675`; `generator/__init__.py:114`, `generator/case.py:312`; tên suite: BA |
| BR-6 | Zero-leak + không vision/LLM/mạng + không gõ ô nhập (`text_field`/`textarea` chỉ ghi nhận); log chỉ metadata; secret ⇒ `[REDACTED_*]`; D-10 | module-brief; AGENTS.md KB-006/ADR-006, ADR-003, D-10 |
| BR-7 | Phạm vi file: chỉ `app/targets/desktop.py` (+ test mới); không đổi `migrations.py` (`SCHEMA_VERSION=10`), `core.py`, adapter mobile/ios/web, `test_artifact.py`, `generator/*`, `explorer/*`, `apps/**`, `crates/**`, `ipc.schema.json`; 0 dependency runtime mới | P9 §4 (file-disjoint với F-122); `migrations.py:39,659-675` |

## NFRs
| ID | Quality characteristic | Requirement | Target | Source |
|---|---|---|---|---|
| NFR-1 | Determinism | Cùng fixture ⇒ cùng page/element/edge theo thứ tự, cùng `site_hash`; 2 lần save = 1 row SiteModel; 2 lần scan = 1 suite/case set | 0 khác biệt giữa 2 lần chạy; 0 row trùng | M-010 NFR-2; F-035 AC-3; BR-2/BR-5 |
| NFR-2 | Security / zero-leak | Chỉ envelope đã mask; 0 secret thô trong SiteModel/log; 0 LLM/mạng/vision trong scan; opt-in tắt ⇒ 0 spawn | leak-scan 0; 0 outbound; 403 + 0 spawn | KB-006/ADR-006, ADR-003; BR-1/BR-6 |
| NFR-3 | Reliability / bounded | Quét luôn kết thúc hữu hạn: ≤ `max_states` page, ≤ `max_depth` cấp, ≤150 node/state; lỗi tool/app/db trả typed hoặc partial, 0 traceback | `page_count ≤ max_states`; `depth ≤ max_depth`; 0 unhandled exception | BR-4; F-078 AC-3 |
| NFR-4 | Compatibility / regression | Hành vi snapshot/act desktop không đổi; test F-078/F-079 xanh; ruff + `check_layers.py` xanh; `SCHEMA_VERSION=10` không đổi | 0 test hiện có đỏ; exit 0 cho ruff và `check_layers.py` | P9 §4; F-078/F-079; BR-7 |

## Constraints & Data / Permission Boundaries
- Chỉ ghi `app/targets/desktop.py` + `tests/test/test_target_desktop_scan.py`; dùng nguyên `app/explorer/*`, `app/generator/*`, `app/targets/{core,envelope,errors,store}.py`, `app/storage/migrations.py`, `app/settings/registry.py`.
- Không migration (`SCHEMA_VERSION=10`); `test_suites`/`suite_cases` ghi qua seam M-032/F-108 (hoặc repository v10 của M-002/F-106) trong cùng `project_id`; 1 local user, không auth/RBAC (Q-04); không thêm route mạng.
- Không lưu raw tree/secret; `agent-desktop` không nhận raw secret; không ghi ngoài evidence root/DB; BA chỉ ghi tài liệu trong feature folder, không sửa mã nguồn/`docs/intel/**`.

## Open Decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | Seam tạo/cập nhật TestSuite: service/API M-032/F-108 hay repository v10 trực tiếp (`[CẦN BỔ SUNG: chữ ký API TestSuite của M-032/F-108]`) | Dùng repository/service suite M-032 khi có; hiện chỉ có bảng v10 (F-106) nên gọi repository v10 của app, không viết SQL rải trong `desktop.py` | engineering-solution-designer + M-032/F-108 design |
| OD-2 | Cách quay lại state gốc sau mỗi tap và ngân sách lỗi | Reset bằng `launch`/`key` nếu adapter hỗ trợ, nếu không đi edge ngược đã biết; `max_errors=3` | engineering-solution-designer |
| OD-3 | Hình dạng `DesktopScanResult` và tập role được tap | Dataclass trong `app/targets/desktop.py`; chỉ tap role button/link/tab/menu_item/check_box/radio_button, bỏ text_field/textarea/combobox | engineering-solution-designer |
| OD-4 | Chặn hành động phá huỷ (xoá/lưu/thoát) bằng ngữ nghĩa tên hay chỉ opt-in + trần quét | Chỉ dựa opt-in + `max_states`/`max_depth`; dừng khi app đóng/biến mất | owner sản phẩm / engineering-solution-designer |
| OD-5 | `title` page khi snapshot không có window title | Dùng `app_ref` (hoặc `"desktop"`) | engineering-solution-designer |
