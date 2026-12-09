---
module: M-010
stage: engineering-business-analyst
output: lean
source: KE-HOACH-trien-khai-P1-P5-va-dang-ky-SDLC.md §2 "P1 — M-010 Page Analysis & SiteModel" + §4; PHU-LUC-2 §D (DDL migration 2); TRI-1796785122394-e5dd
features: F-030, F-031, F-032, F-033, F-034, F-035
depends-on: M-009
---
# Lean Spec — M-010 Page Analysis & SiteModel
## Scope & Non-Goals
Scope: từ `entry_url` của một project, sinh SiteModel (page, element, flow, api op) và lưu round-trip được — F-030 adapter `@playwright/mcp`, F-031 crawler + inventory, F-032 element/form model, F-033 API capture, F-034 flow graph, F-035 store + migration 2.
Non-goals: sinh coverage/scenario/case và script test (M-011); account/test data (M-012); execution/healing (M-013); extension platform (M-014); vision fallback và đăng nhập/captcha ngoài session "record once" (OD-1); thay đổi IPC contract của M-005 (chỉ additive); mọi bề mặt UI.

## Actors & Flows
Actors: người dùng QA (local, một người — Q-04), explorer pipeline (F-031 điều phối), `@playwright/mcp` (provider), LLM (chỉ nhận a11y rút gọn), M-011 (consumer của SiteModel).
Main: `entry_url` → F-030 navigate/snapshot/network → F-031 inventory (dedupe URL + `content_hash`, thứ tự depth rồi URL) → F-032 element model + F-033 `api_ops` cho mỗi trang → F-034 `flows`/`flow_edges` có truy vết element → F-035 ghi nguyên tử theo `site_hash`, đọc lại round-trip.
Alternate: trang trùng nội dung ghi `duplicate_of` và không crawl link của nó; operation gọi lặp chỉ tăng `call_count`; cùng `site_hash` ghi lại thì upsert tại chỗ.
Error: HTTP ≥ 400 hoặc lỗi mạng → inventory `state=error` + `status_code`, crawl đi tiếp; adapter timeout/retry có giới hạn rồi lỗi typed; chạm `max_pages`/`max_depth` → dừng an toàn có `truncated_reason`; ghi DB lỗi → rollback, không SiteModel dở dang.

## Acceptance Index
| Feature | AC (priority) | Tệp chạm | Cổng (lệnh / fixture) | Negative control · edge |
|---|---|---|---|---|
| F-030 | AC-1..AC-5 (Must) | `app/browser/mcp_binding.py` | `tests/browser/test_mcp_binding_adapter.py`; fixture server cục bộ + stub JSON-RPC | tắt fixture server (AC-5) · error-path; kill subprocess (AC-4) · partial-failure; DOM lớn (AC-3) · boundary |
| F-031 | AC-1..AC-5 (Must) | `app/explorer/crawler.py` | `pytest tests/explorer/test_crawler_fixture.py`; site 20 trang, 1 trang 500 | trang 500 (AC-5) · error-path; `max_pages=5` (AC-4) · boundary; URL alias (AC-3) · duplicate |
| F-032 | AC-1..AC-5 (Must) | `app/explorer/element_model.py` | `tests/explorer/test_element_form_fixture.py`; 3 fixture form | hai field cùng role+name (AC-3) · ambiguity; form rỗng / input ẩn (AC-5) · empty/absent; reload (AC-4) · re-render |
| F-033 | AC-1..AC-5 (Must) | `app/explorer/api_capture.py` | `tests/explorer/test_api_capture_har.py`; `site.har` + `openapi.json` | HAR thiếu/thừa operation (AC-1) · drift; endpoint 500 (AC-5) · error-path; 5 id khác nhau (AC-3) · duplicate |
| F-034 | AC-1..AC-5 (Must) | `app/explorer/flow_graph.py` | `tests/explorer/test_flow_graph_samples.py`; 3 luồng mẫu + 1 vòng A→B→A | chu trình A→B→A (AC-2) · cycle; edge mồ côi (AC-1) · invalid-link; link ngoài phạm vi (AC-5) · out-of-scope |
| F-035 | AC-1..AC-5 (Must) | `app/storage/migrations.py`, repository SiteModel | `pytest tests/explorer/test_site_model_store.py`; DB v0→2, DB v1→2 | ghi hai lần cùng hash (AC-3) · idempotency; version 3 (AC-2) · unsupported-input; page mồ côi (AC-5) · FK |

## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | Không HTML/DOM thô vào LLM; chỉ node a11y rút gọn, `SecretMasker` trước mọi lời gọi LLM | ADR-003, KB-006, plan §2 nguyên tắc chung |
| BR-2 | Schema tiến hoá duy nhất qua ladder `PRAGMA user_version` (`migrations.py:71`), bước 2 append, không `CREATE TABLE IF NOT EXISTS`; `migrate` chạy sau `initialize_schema` (`main.py:34-35`) | PHU-LUC-2 §D (S-1/R-6) |
| BR-3 | SiteModel idempotent theo `site_hash`; `schema_version` lưu kèm và version không hỗ trợ bị từ chối | plan §2 P1 F-035 |
| BR-4 | Trang/API lỗi ≥400 vẫn được ghi với trạng thái thật; không che giấu lỗi, không làm sập crawl | negative control P1 |
| BR-5 | `snapshot(url, include_iframes) -> {"nodes","truncated"}` và tool IPC hiện có giữ nguyên — thay đổi chỉ additive | `playwright_binding.py:90`; plan §2 nguyên tắc chung |
| BR-6 | Mọi cổng phải fail được: mỗi AC có ít nhất một negative control chạy trong suite | KB-122, plan §2 nguyên tắc chung |

## NFRs
| ID | Requirement | Target | Source |
|---|---|---|---|
| NFR-1 | Performance: crawl fixture site 20 trang | ≤ 120 s wall-clock | plan §2 P1 điều kiện ra |
| NFR-2 | Determinism: cùng input → cùng inventory thứ tự và cùng `site_hash` | 2 lần chạy khớp từng phần tử | plan §2 P1 F-031 |
| NFR-3 | Reliability: lỗi một trang/API không dừng crawl; lỗi typed, không traceback ra caller | crawl kết thúc, `state=error` được ghi | negative control P1 |
| NFR-4 | Storage: migration v1→v2 không mất dữ liệu, ghi nguyên tử, `foreign_keys=ON` | `user_version=2`, rollback khi lỗi | `migrations.py:71`; AGENTS.md |
| NFR-5 | Quality gate: không test nào bị skip trong suite M-010 | 0 `pytest.skip` | plan §2 P1 (cổng kế thừa sang P2) |

## Constraints & Data / Permission Boundaries
- Single local user, không auth/RBAC (Q-04); dữ liệu SiteModel thuộc một `project_id`, không rời máy; bằng chứng ghi ra `~/.ai-qa-test-studio/evidence/` (D-12).
- Chỉ ghi trong `services/agent-orchestrator` (`app/browser/mcp_binding.py`, `app/explorer/*`, `app/storage/migrations.py`, `tests/browser`, `tests/explorer`); không sửa `docs/intel/**`, `_state.md`, `_evidence.json`.
- Crawl chỉ theo link cùng origin `entry_url`; không đăng nhập, không vượt captcha, không tải tài nguyên ngoài site.
- Migration 2 do M-010 append vào ladder M-008 sở hữu; `to_page_id` nullable cho edge ra ngoài phạm vi; FK tới `projects`/`site_models`/`pages`/`flows`.

## Open Decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | P1 có gồm chế độ "record once" (session đã đăng nhập) và vision fallback cho SPA/captcha? | Không gồm: P1 chỉ crawl công khai + fixture; đánh dấu risk, không thành AC | engineering-solution-designer |
| OD-2 | "Locator ổn định" được định nghĩa thế nào? | role+name → label → `data-testid` → `id` → CSS, và phải sống qua reload (F-032 AC-4) | engineering-solution-designer |
| OD-3 | `site_hash` mới (site đổi) ghi đè hay giữ lịch sử? | Giữ lịch sử: dòng cũ còn, dòng mới thêm; M-011 đọc bản mới nhất theo `created_at` | engineering-solution-designer |
