---
id: F-123
name: "Desktop Accessibility Scan & Suite"
slug: desktop-e2e-scan
module-id: M-022
status: proposed
classification: local
priority: medium
created: "2026-12-22T09:02:10Z"
last-updated: "2026-12-23T00:00:00Z"
locked-fields: []
version: 1
consumed_by_modules: []
---

# Feature: Desktop Accessibility Scan & Suite

## Description

Quét tự động một ứng dụng desktop (Windows/macOS/Linux) qua đúng cổng target đã có của M-022 — `DesktopTargetAdapter` (`app/targets/desktop.py`, F-078), envelope `target-snapshot/1` cây Accessibility ≤ 150 node, ref `@<snapshot_id>:eN` — để dựng SiteModel của ứng dụng rồi sinh bộ test E2E. Mỗi màn hình/state khác nội dung a11y thành một "page" của SiteModel (`url` dạng `desktop://<profile_id>/<state_hash>`, `content_hash` bỏ ref, BFS theo độ sâu), mỗi node tương tác thành element qua `build_element_model` (locator role+name, không dùng ref snapshot-qualified làm locator), mỗi transition quan sát được (tap element X ở state A → snapshot state B) thành flow edge; `build_flow_graph` sinh flows với `entry_url` là state đầu. SiteModel lưu qua `SiteModelStore.save` (idempotent theo `(project_id, site_hash)`), sau đó generator M-011 (`generate_all` + `persist_case_set`) sinh case và F-123 giao một TestSuite (bảng `test_suites`/`suite_cases` v10 do M-032/F-106 sở hữu) gắn các case theo `order_no` ổn định. Toàn bộ chạy sau cổng opt-in `targets.enabled` (default `false`, `TARGET_DISABLED` 403, 0 spawn), chỉ cây a11y đã mask (không vision/LLM/network), không gõ dữ liệu vào ô nhập, có ngân sách quét (`max_states=15`, `max_depth=2`) và dừng an toàn kèm `truncated_reason`.

## Business Intent

Mục tiêu 2 của lộ trình P9 ("Tự quét Web/App/Mobile → bộ test") còn khuyết nhánh desktop: người dùng đang phải tự viết case cho ứng dụng native dù M-022 đã có adapter snapshot/act. Quét cây a11y → SiteModel → TestSuite tái dùng nguyên hạ tầng M-010/M-011/M-021/M-022/M-032 (không driver mới, không vision) để một lần opt-in sinh nhanh bộ E2E bám màn hình thật, vẫn giữ zero-leak và mặc định tắt để không đổi hành vi hiện có.

## Flow Summary

Main: project bật `targets.enabled=true` và có target profile `kind='desktop'` → gọi `scan_desktop_app` (`app/targets/desktop.py`) → kiểm opt-in → snapshot state gốc qua `DesktopTargetAdapter`/`TargetCore` → chuẩn hoá cây a11y (bỏ ref) thành `content_hash`, sinh `url = desktop://<profile_id>/<state_hash>`; lần lượt tap các control tương tác được, snapshot state kích hoạt, nếu hash mới thì thêm page (depth+1) và edge `state A → state B` với trigger element X; duyệt BFS tới khi hết state hoặc chạm `max_states`/`max_depth` → dựng element model + flows (`build_flow_graph`, `entry_url` = state gốc) → `SiteModelStore.save` → `generate_all` + `persist_case_set` → tạo/cập nhật TestSuite (`test_suites` name `desktop-scan:<profile_id>`, `criteria_json` ghi `site_hash`/`truncated_reason`) và `suite_cases` theo `order_no` → trả kết quả (site_hash, số page/element/flow/edge, case_count, suite_id, `truncated_reason`). Alternate: state lặp lại (cùng hash) ⇒ không thêm page, không crawl lại con của nó; snapshot `truncated=true` (cây >150 node) ⇒ state vẫn ghi kèm `truncated_reason`, không tap node ngoài phần cây đã nhận; scan lại cùng ứng dụng ⇒ cùng `site_hash`/thứ tự, SiteModel 1 row, suite/case không nhân đôi; SiteModel 0 flow ⇒ không tạo suite rỗng, trả `case_count=0`. Error: `targets.enabled` vắng/false ⇒ `TARGET_DISABLED` 403 trước mọi spawn (0 SiteModel/0 suite); `act` trả typed `STALE_REF`/`AMBIGUOUS_TARGET` ⇒ snapshot lại trong ngân sách lỗi, không sinh state rác; `TOOL_UNAVAILABLE`/app bị đóng giữa chừng ⇒ dừng typed, giữ phần SiteModel đã thu, không traceback ra caller; lỗi ghi DB ⇒ rollback, không SiteModel dở dang.

## Acceptance Criteria

- AC-13 (Must): Given cấu hình mặc định (`targets.enabled` vắng hoặc `false`) và gọi `scan_desktop_app` cho target `desktop`, when scan chạy, then trả `TargetError("TARGET_DISABLED")` HTTP 403 trước mọi lần spawn `agent-desktop`/snapshot (0 subprocess, 0 outbound), 0 row `site_models`/`test_suites`/`suite_cases` được ghi, và `TARGET_SETTING_KEYS` giữ nguyên (không thêm setting key mới; `targets.enabled` vẫn default `false`). [nguồn: phụ lục P9 M-022/F-123 — "quét … qua accessibility tree"; module-brief Purpose — "adapter ngoài opt-in mặc định tắt (targets.enabled=false)"; `app/settings/registry.py:421-427`; `app/targets/core.py:150-154`]
- AC-14 (Must): Given `targets.enabled=true`, profile `desktop` và fixture ứng dụng 3 màn hình (Home → Settings → About; Settings quay lại Home), when scan, then mỗi màn hình khác nội dung a11y tạo đúng 1 page với `url = desktop://<profile_id>/<state_hash>` (hash tính trên node đã bỏ ref, nên snapshot mới cùng nội dung không sinh page mới), entry page depth 0, BFS theo depth tăng dần với thứ tự ổn định, state lặp lại không tạo page mới và không crawl lại con của nó; quét 2 lần cùng fixture cho cùng danh sách page/edge theo thứ tự và cùng `site_hash`, `SiteModelStore.save` lần 2 là no-op (1 row `site_models`, 0 row con mới). [derived: P9 chỉ nêu "quét … → SiteModel"; quy tắc state/hash/BFS lấy theo tiền lệ M-010 F-035/F-059 (`app/explorer/store.py:48-101`, NFR-2 tất định) và ràng buộc ref snapshot-qualified của F-078 AC-3]
- AC-15 (Must): Given snapshot của một state gồm node tương tác enabled, node disabled và node không tương tác, when dựng SiteModel, then mỗi node tương tác enabled hiển thị thành 1 element của page đó với `role`/`name`/`locators` sinh qua `build_element_model` (ladder role+name; trùng cặp role+name ⇒ `ambiguous=true`, `review_flag=true`), node disabled/không tương tác không thành element, ref `@<sid>:eN` chỉ lưu làm provenance chứ không làm locator; mỗi transition quan sát được (tap element X ở state A → snapshot ra state B) thành 1 flow edge A→B gắn `trigger` = element X; flows sinh bằng `build_flow_graph` với `entry_url` = entry page. [derived: P9 chỉ nêu "qua accessibility tree … → SiteModel"; shape page/element/flow theo M-010 F-032/F-034 (`app/explorer/element_model.py:54-113`, `app/explorer/flow_graph.py:59`) và AC-13 của F-078]
- AC-16 (Must): Given scan với giới hạn mặc định `max_states=15`, `max_depth=2` (tham số override được) và các lỗi biên, when chạy, then chạm `max_states`/`max_depth` ⇒ dừng an toàn, lưu các page đã thu và ghi `truncated_reason` tương ứng (`max_states`/`max_depth`); snapshot `truncated=true` (cây >150 node) ⇒ page vẫn ghi kèm `truncated_reason`, không tap node ngoài phần cây đã nhận; `act` trả typed `STALE_REF`/`AMBIGUOUS_TARGET` ⇒ snapshot lại và tiếp tục trong ngân sách lỗi hữu hạn, không sinh state rác; `TOOL_UNAVAILABLE` hoặc ứng dụng đóng giữa chừng ⇒ dừng typed (mã trong tập đóng `ERROR_CODES`), trả phần kết quả đã thu (partial), không traceback ra caller. [derived: P9 không nêu tham số giới hạn; mặc định `max_states=15`/`max_depth=2` và `truncated_reason` theo tiền lệ crawler M-010/F-031; mã lỗi theo `app/targets/errors.py:7-20`; trần 150 node theo F-078 AC-3]
- AC-17 (Must): Given scan hoàn tất (kể cả partial), when lưu và sinh bộ test, then SiteModel được ghi nguyên tử qua `SiteModelStore.save` và `SiteModelStore.latest(project_id)` đọc lại đúng pages/elements/flows/flow_edges (lỗi DB ⇒ rollback, 0 SiteModel dở dang); `generate_all` + `persist_case_set` của M-011 sinh case từ SiteModel đó, và F-123 tạo/cập nhật đúng 1 row `test_suites` (name `desktop-scan:<profile_id>`, `description` nêu app/profile, `criteria_json` ghi `site_hash` và `truncated_reason` khi partial) cùng các row `suite_cases` theo `order_no` ổn định trỏ tới case đã persist; chạy lại cùng scan ⇒ không nhân đôi suite/case (idempotent theo `UNIQUE(project_id, name)`); SiteModel 0 flow ⇒ không tạo suite rỗng và trả `case_count=0`. [nguồn: phụ lục P9 M-022/F-123 — "→ SiteModel → sinh suite"; `app/storage/migrations.py:656-675` (bảng `test_suites`/`suite_cases` v10, F-106); `app/generator/__init__.py:114`, `app/generator/case.py:312`]
- AC-18 (Must): Given scan chạy trên fixture có giá trị nhạy cảm trong cây a11y và có ô nhập liệu, when hoàn tất, then scrub quét chỉ dùng envelope `target-snapshot/1` đã `SecretMasker` của F-078 (0 screenshot/vision/OCR làm nguồn quyết định, 0 lời gọi LLM/mạng trong scan), SiteModel đã lưu/trả về chứa placeholder `[REDACTED_*]` và 0 secret thô, app log chỉ có metadata an toàn (`profile_id`, số state/node, `truncated_reason`, mã lỗi — 0 raw tree/nodes), và scan không gõ dữ liệu/submit vào ô nhập (`text_field`/`textarea` chỉ được ghi nhận thành element, không act trên chúng); 0 mã copy từ `knowledges/` (D-10). [nguồn: module-brief — "Không … vision"; AGENTS.md KB-006/ADR-006, ADR-003, D-10; phụ lục P9 mục tiêu 2 (F-124 sở hữu vision)]
- AC-19 (Must): Given thay đổi F-123, when kiểm phạm vi, then chỉ thêm mã vào `services/agent-orchestrator/app/targets/desktop.py` (và test mới `tests/test/test_target_desktop_scan.py`); `app/targets/core.py`, `android.py`, `ios.py`, `mobile_evidence.py`, `web.py`, `app/storage/migrations.py` (`SCHEMA_VERSION=10`, bảng `test_suites`/`suite_cases` do M-032/F-106 sở hữu), `app/schemas/test_artifact.py`, `apps/**`, `crates/**`, `ipc.schema.json` không đổi; hành vi snapshot/act desktop hiện có không đổi (test F-078/F-079 xanh); 0 dependency runtime mới; `targets.enabled` vẫn default `false`. [nguồn: P9 §4 phân vùng file — F-123 chạm duy nhất `app/targets/desktop.py`, tách khỏi F-122; module-brief; `app/storage/migrations.py:39,659-675`]

## In Scope

- Quét state-space ứng dụng desktop qua `DesktopTargetAdapter`/`TargetCore` (snapshot/act, envelope `target-snapshot/1`, cây ≤150 node) theo BFS có giới hạn (`max_states=15`, `max_depth=2`, override được), dedupe theo `content_hash` bỏ ref, `url = desktop://<profile_id>/<state_hash>`, ghi `truncated_reason`.
- Dựng SiteModel bằng seam đọc/dùng nguyên của M-010: `build_element_model` (element + locator ladder), `build_flow_graph` (flows + edges từ transition quan sát được, `entry_url` = entry page), `SiteModelStore.save`/`latest` (idempotent theo `(project_id, site_hash)`).
- Sinh bộ test từ SiteModel bằng generator M-011 (`generate_all`, `persist_case_set`) và giao một TestSuite qua bảng v10 `test_suites`/`suite_cases` (M-032/F-106/F-108), idempotent theo `(project_id, name)`.
- Hàm vào `scan_desktop_app` trong `app/targets/desktop.py`: kiểm opt-in `targets.enabled` trước mọi side effect, chịu lỗi typed (`STALE_REF`/`AMBIGUOUS_TARGET`/`TOOL_UNAVAILABLE`), trả kết quả tóm tắt (site_hash, đếm page/element/flow/edge, case_count, suite_id, `truncated_reason`).
- Zero-leak: chỉ dữ liệu envelope đã mask; app log metadata; không vision/LLM/mạng; không act trên ô nhập liệu.
- Test mới `services/agent-orchestrator/tests/test/test_target_desktop_scan.py` dùng fixture envelope, không cần ứng dụng thật/mạng.

## Out of Scope

- Vision/OCR fallback khi cây a11y không đủ (M-025/F-124); screenshot chỉ là evidence.
- LLM tóm tắt/nhãn luồng, sinh case bằng LLM, self-learning/coverage-gap (M-035; M-011/F-107); assertion library mới (M-032/F-109).
- API `/suites*`, `POST /suites/{id}/run` (campaign), UI "Bộ test" (M-032/F-108, M-020/F-121); CLI/HTTP route mới cho scan (chỉ seam Python trong `app/targets/desktop.py`).
- Sửa `app/targets/core.py`, `android.py`, `ios.py`, `mobile_evidence.py`, `web.py` (phân vùng F-122), `app/storage/migrations.py` (bảng v10 đã có), `app/schemas/test_artifact.py`, `app/generator/*`, `app/explorer/*`.
- Gõ dữ liệu kiểm thử vào form/ô nhập (M-012 account/test data), submit form, xử lý đăng nhập/captcha; chặn ngữ nghĩa hành động phá huỷ (chỉ dựa opt-in + giới hạn quét).
- Sửa `crates/**`, `apps/**`, `ipc.schema.json`; thêm dependency runtime; copy mã `knowledges/` (D-10).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Local user / tester | execute (local) | Bật `targets.enabled=true` cho project, tạo profile `desktop`, gọi `scan_desktop_app` để nhận SiteModel + TestSuite |
| Agent runtime / caller | invoke (local) | Gọi `scan_desktop_app` trong `app/targets/desktop.py`; nhận dữ liệu đã mask và kết quả tóm tắt; không tự spawn `agent-desktop` |
| `agent-desktop` CLI/MCP | external driver (opt-in) | Chỉ chạy qua `DesktopTargetAdapter` sau cổng opt-in; không nhận raw secret; 0 lần gọi khi opt-in tắt |
| Machine suite builder (M-011 + suite store) | generate (local, pure) | Sinh case từ SiteModel và ghi `test_suites`/`suite_cases` trong cùng project; không gọi mạng |
| Anonymous network caller | none | Feature không thêm route mạng; scan gọi nội bộ sau cổng opt-in |

## Entities

- Page/state của SiteModel: `url = desktop://<profile_id>/<state_hash>`, `canonical_url = url`, `title` = tiêu đề cửa sổ (nếu có) hoặc `app_ref`, `depth`, `state="ok"`, `content_hash` (sha256 node đã bỏ ref), `duplicate_of` (state lặp), `parent_url`, `truncated_reason`.
- Element của SiteModel: shape `build_element_model` (`page_url`, `ref` chỉ provenance, `ordinal`, `role`, `name`, `locators`, `stable`, `ambiguous`, `review_flag`, …); node tương tác enabled.
- Flow/edge của SiteModel: `flows[{name, entry_url}]` + `flow_edges[{flow_name, from_url, to_url, trigger}]` từ `build_flow_graph`; `entry_url` = entry page.
- `site_models` (+ bảng con `pages`/`elements`/`flows`/`flow_edges`, migration 2) — ghi qua `SiteModelStore`, khoá idempotent `(project_id, site_hash)`.
- TestSuite: `test_suites(id, project_id, name, description, criteria_json, created_at, updated_at; UNIQUE(project_id, name))` + `suite_cases(suite_id, case_id, order_no; PK(suite_id, case_id))` — bảng v10 (M-002/F-106); `case_id` trỏ `test_cases.id` do `persist_case_set` ghi; F-123 dùng seam TestSuite của M-032/F-108 [CẦN BỔ SUNG: chữ ký API/service tạo-cập nhật TestSuite của M-032/F-108].
- `DesktopScanResult` (giá trị trả về của `scan_desktop_app`): `site_hash`, `page_count`, `element_count`, `flow_count`, `edge_count`, `case_count`, `suite_id`, `truncated_reason`, `error_count`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Opt-in mặc định tắt, cổng trước mọi side effect: `targets.enabled=false` ⇒ `TARGET_DISABLED` 403, 0 spawn/snapshot, 0 row SiteModel/suite; dùng key đã có, không thêm setting key | F-123 | module-brief Purpose; `app/settings/registry.py:421-427`; `app/targets/core.py:150-154` |
| BR-2 | State = nội dung a11y đã bỏ ref: `content_hash` trên (role, name, depth, enabled, …) không gồm `@sid:eN`; `url = desktop://<profile_id>/<state_hash>`; state lặp không tạo page, không crawl lại con; BFS depth tăng dần, thứ tự ổn định; cùng fixture ⇒ cùng `site_hash`; `SiteModelStore.save` idempotent | F-123 | tiền lệ M-010 F-032/F-035/F-059; `app/explorer/store.py:48-101`; F-078 AC-3 (ref snapshot-qualified) |
| BR-3 | Locator element không dùng ref snapshot: sinh qua `build_element_model` (ladder role+name; attributes rỗng vì a11y chỉ có role/name); ref chỉ lưu provenance; trùng cặp role+name ⇒ `ambiguous`/`review_flag`; node disabled/không tương tác không thành element | F-123 | `app/explorer/element_model.py:54-113`; F-078 AC-3 |
| BR-4 | Ngân sách quét hữu hạn: mặc định `max_states=15`, `max_depth=2` (override qua tham số); chạm trần ⇒ dừng an toàn + `truncated_reason` (`max_states`/`max_depth`); cây >150 node (`truncated=true`) ⇒ ghi page kèm `truncated_reason`, không tap node ngoài cây đã nhận; lỗi act typed ⇒ snapshot lại trong ngân sách lỗi; mất tool/app đóng ⇒ dừng typed, giữ partial | F-123 | F-078 AC-3; `app/targets/errors.py:7-20`; tiền lệ crawler M-010/F-031; mặc định số là của BA |
| BR-5 | SiteModel lưu nguyên tử rồi mới sinh suite: `SiteModelStore.save` → `generate_all` + `persist_case_set` → 1 TestSuite `name=desktop-scan:<profile_id>` + `suite_cases` theo `order_no`; `criteria_json` ghi `site_hash` + `truncated_reason` nếu partial; chạy lại không nhân đôi (UNIQUE(project_id, name)); 0 flow ⇒ không tạo suite rỗng | F-123 | phụ lục P9 M-022/F-123; `app/storage/migrations.py:656-675`; `app/generator/__init__.py:114`, `app/generator/case.py:312`; tên suite là mặc định BA |
| BR-6 | Zero-leak + không vision/LLM/mạng + không gõ ô nhập: chỉ envelope đã mask; log metadata; không act trên `text_field`/`textarea` (chỉ ghi nhận element); D-10 không copy `knowledges/` | F-123 | module-brief; AGENTS.md KB-006/ADR-006, ADR-003, D-10 |
| BR-7 | Phạm vi file: chỉ `app/targets/desktop.py` (+ test mới); không đổi `migrations.py` (`SCHEMA_VERSION=10`), `core.py`, adapter mobile/ios/web, `test_artifact.py`, `apps/**`, `crates/**`, `ipc.schema.json`; 0 dependency runtime mới | F-123 | phụ lục P9 §4 (file-disjoint với F-122); `app/storage/migrations.py:39,659-675` |

## Testing Strategy

(populated by qa stage)

## Sources

- `docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md` — bảng feature mở rộng `M-022/F-123` (`desktop-e2e-scan`) + mục tiêu 2 "Tự quét Web/App/Mobile → bộ test" + §4 phân vùng file (`app/targets/desktop.py`).
- `docs/modules/M-022-desktop-target/module-brief.md` §Purpose (Desktop App Target, opt-in, a11y tree, không vision).
- `docs/modules/M-022-desktop-target/_features/F-078-desktop-target-adapter/feature-brief.md` (AC-1, AC-3, AC-5, AC-7) và `F-079-desktop-evidence-checks/feature-brief.md`.
- `services/agent-orchestrator/app/targets/desktop.py`, `app/targets/core.py:150-154,267-285`, `app/targets/errors.py:7-20`, `app/targets/envelope.py`, `app/settings/registry.py:421-427`.
- `services/agent-orchestrator/app/explorer/element_model.py:54-113`, `app/explorer/flow_graph.py:59-154`, `app/explorer/store.py:39-101,449-516`.
- `services/agent-orchestrator/app/generator/__init__.py:114`, `app/generator/case.py:312`; `app/storage/migrations.py:39,656-675` (v10 `test_suites`/`suite_cases`); AGENTS.md (ADR-003, KB-006/ADR-006, D-10).
