---
module: M-010
feature: F-105
stage: engineering-business-analyst
output: lean
source: ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §4.2; phu-luc-P9-dang-ky-module-feature.md §2 (F-105), §5, §6.1; TRI-1797929801218-4563; lean spec M-010
features: F-105
depends-on: M-009
---
# Lean Spec — F-105 Context-aware Crawler & Generated Test Suite
## Scope & Non-Goals
- Scope: crawler có ngữ cảnh (opt-in) trong `app/explorer`: tự điền form bằng giá trị mẫu theo `field_rule` (`required`/`pattern`/`maxlength`/`input_type`/`options`), ghi chuyển trang do tương tác thành `flow_edges`, capture network của tương tác thành `api_ops`, đổ vào một `SiteModel` (lưu qua F-035) rồi sinh bộ test (`generate_all` + `build_coverage_matrix` 0 MISSING) và lưu `TestSuite`/`suite_cases` qua Repository v10.
- Non-goals: dịch vụ suite/run M-032/F-108 và assertion library F-109; luật coverage M-011/F-107; lane quét Android/iOS/vision (F-122..F-124); định tuyến provider/model, harness tự học, evidence video, xuất tài liệu; điền form bằng LLM; đăng nhập/captcha/khu vực sau đăng nhập; migration mới; UI/route HTTP; Rust; copy mã `knowledges/` (D-10).
- Không thêm cột/bảng (migration 2 đã có `elements.required/pattern/maxlength/input_type/options`, `flow_edges` gồm `external`/`trigger_element_id`/`to_page_id` nullable, `api_ops`; v10 đã có `test_suites`/`suite_cases`).

## Actors & Flows
- Actors: người dùng QA (local, một người — Q-04); context-aware crawler (F-105); Browser port M-009; `SiteModelStore` (F-035); chuỗi sinh M-011; Repository v10.
- Main: cờ opt-in bật → crawl từ `entry_url` BFS theo (depth, canonical URL) → element model + `field_rule` → sinh giá trị mẫu hợp lệ → điền + trigger submit/action → trang mới vào inventory → ghi `flow_edges` (trigger = element) → capture network → `api_ops` → lặp trong ngân sách → `SiteModelStore.save` → `generate_all` → `build_coverage_matrix` → lưu suite.
- Alternate: field lộ thêm sau khi chọn option được xử lý tiếp; field không điền được ghi skip kèm reason; request lặp gộp `call_count`; cùng `site_hash` lưu lại là no-op.
- Error: pattern không suy được mẫu → skip `pattern_unsupported`, không submit; HTTP ≥ 400/lỗi adapter → trang `state=error`, crawl tiếp; chạm `max_depth`/`max_pages` → dừng có `truncated_reason`; action ra ngoài origin/allowlist → edge `external=1`, `to_page_id` NULL; lỗi ghi DB → rollback, không SiteModel dở dang.

## Acceptance Index
| Feature | AC (priority) | Tệp chạm | Cổng (lệnh / fixture) | Negative control · edge |
|---|---|---|---|---|
| F-105 | AC-6..AC-11 (Must), AC-12 (Should) | `app/explorer/*` (`crawler.py` chính; tái dùng `element_model.py`, `api_capture.py`, `flow_graph.py`, `store.py`) | `pytest tests/explorer/test_context_aware_crawler.py`; fixture cùng origin: form ẩn trang B + xhr + 1 field pattern | AC-7 unsupported-input · AC-8 error-path/partial-failure · AC-11 boundary/out-of-scope/loop · AC-12 idempotency/determinism |

## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | Cờ opt-in tắt mặc định; tắt cờ thì `crawl()` giữ nguyên hành vi/kết quả F-031 | P9 §5 |
| BR-2 | Chỉ same-origin/allowlist + ngân sách (`max_depth`, `max_pages`); ra ngoài ghi edge `external=1`, `to_page_id` NULL, không mở rộng, không capture network | lean spec M-010; DDL migration 2 |
| BR-3 | Giá trị mẫu tổng hợp tất định từ `field_rule`; không đọc secret/dữ liệu người dùng; không suy được mẫu hợp lệ → skip kèm reason, không submit giá trị bịa | report §4.2 |
| BR-4 | Không thêm migration; dùng bảng migration 2 + v10; `SCHEMA_VERSION` giữ 10 | `migrations.py`; P9 §6.1 |
| BR-5 | Mọi nguồn quét đổ vào một `SiteModel`; sinh test chỉ qua `build_coverage_matrix`/`generate_all` | report §4.2 "Đầu ra chung" |
| BR-6 | Tất định + idempotent: cùng site → cùng thứ tự/`site_hash`/payload, lưu lại không tăng dòng; site đổi → dòng mới, giữ lịch sử | lean spec M-010 NFR-2, OD-3 |
| BR-7 | Tái dùng hợp đồng F-032 (locator ladder), F-033 (template path/dedup/`har_drift`), F-034 (edge/flow), F-035 (round-trip) — không fork ngữ nghĩa | lean spec M-010 |
| BR-8 | Chống lặp: submit cho ra cùng canonical URL/nội dung không đổi không submit lại; có ngân sách tương tác mỗi form | report §4.2 |

## NFRs
| ID | Requirement | Target | Source |
|---|---|---|---|
| NFR-1 | Performance: crawl fixture 3 trang + 2 form (1 xhr) | ≤ 90 s wall-clock | kế thừa NFR-1 M-010 (fixture 20 trang ≤ 120 s) |
| NFR-2 | Determinism: cùng input → cùng inventory thứ tự, payload và `site_hash` | 2 lần chạy khớp từng phần tử | kế thừa NFR-2 M-010 |
| NFR-3 | Reliability: lỗi một trang/form không dừng crawl; lỗi typed, không traceback ra caller | crawl kết thúc, `state=error`/skip có reason | kế thừa NFR-3 M-010 |
| NFR-4 | Privacy/security: 0 secret/dữ liệu người dùng trong giá trị mẫu; 0 request ra ngoài allowlist | 0 vi phạm trên fixture | KB-006; BR-2, BR-3 |
| NFR-5 | Compatibility: cờ tắt → test F-031..F-035 xanh; schema giữ v10 | 0 test hồi quy đỏ; `SCHEMA_VERSION=10` | P9 §5, §6.1 |

## Constraints & Data / Permission Boundaries
- Single local user, không auth/RBAC (Q-04); SiteModel/suite thuộc `project_id`, không rời máy; bằng chứng ghi ra `~/.ai-qa-test-studio/evidence/` (D-12).
- Chỉ sửa `services/agent-orchestrator/app/explorer/*` và test `services/agent-orchestrator/tests/explorer/`; không chạm `app/storage/migrations.py`; không sửa `docs/intel/**`, `_state.md`, `_evidence.json`.
- Mọi thao tác trang qua Browser port M-009; không gọi mạng trực tiếp, không đăng nhập/captcha, không tải tài nguyên ngoài site.
- F-105 không gọi LLM; nếu sau này có thì `SecretMasker` trước mọi lời gọi và chỉ a11y rút gọn (BR-1 M-010, ADR-003).

## Open Decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | Tên/kiểu entry function context-aware crawl và nơi đặt cờ opt-in | Hàm export trong `app/explorer/` nhận Browser port + config hiện có; cờ trong `CrawlConfig`/settings mặc định tắt | engineering-solution-designer |
| OD-2 | `pattern` regex phức tạp (lookaround/backreference) sinh mẫu thế nào? | Chỉ hỗ trợ lớp regex thông dụng; ngoài lớp đó skip kèm reason `pattern_unsupported`, không gọi LLM | engineering-solution-designer |
| OD-3 | Khoá chống trùng `TestSuite` sinh từ SiteModel | `project_id` + `site_hash` ánh xạ một suite; chạy lại cập nhật suite đó | engineering-solution-designer |
| OD-4 | Ngân sách tương tác mỗi form | 1 lần submit/form, ≤ 50 field/form; vượt → skip có reason | engineering-solution-designer |
