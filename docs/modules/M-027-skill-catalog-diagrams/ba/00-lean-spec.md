---
module-id: M-027
module-name: Skill Catalog & Evidence Diagrams
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-19T05:10:00Z
depends-on: [M-019, M-014, M-015, M-003]
features: [F-091, F-092]
sources: [module-brief.md §Purpose, docs/intel/_intake/TRI-1797653735882-75cc.json, ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md §4 §6 §G, phu-luc-P7-dang-ky-module-feature.md §C §D §F §G, services/agent-orchestrator/app/extensions/skills/registry.py:228-347, app/skills/selection.py, app/extensions/manifest.py:194-205, app/evidence/report.py:39-102, app/evidence/campaign_report.py:150-270, app/api/server.py:400-405]
---

## Phạm vi và Non-goals
- **F-091 (medium):** catalog metadata skill ≤30 token/skill (serialize cố định, chỉ metadata), chỉ skill được chọn mới nạp full body; `GET /skills/catalog` chỉ metadata sau token gate; pack builtin + `mappings/*.json`; từ chối field thực thi (D-05, `ManifestInvalid`, 0 spawn).
- **F-092 (medium):** sơ đồ SVG inline tự chứa trong `report.html` và `campaign-report.html`; chỉ `svg/rect/path/text`, escape XML, CSP nền `default-src 'none'`, golden tất định, 50 case ≤200ms, file ≤200KB.
- **Non-goals:** không marketplace/cài-đặt skill (M-019 sở hữu); không Mermaid/CDN/URL/asset ngoài, không `<script>`/`on*`/`<foreignObject>`/`href`; không copy mã từ `knowledges/` (D-10); không migration schema; không sửa `app/agents/**`, `app/storage/migrations.py`, `app/campaigns/service.py`, `app/evidence/store.py`, `app/targets/**`, `app/browser/a11y_snapshot.py`, `app/cli/**`, `app/ingestion/**`; không chạm M-026 đã phát hành.

## Actors và Flows
- **Main F-091:** step/runtime gom skill ứng viên → `SkillRegistry` chạy cổng `when → requires.mcp → token_budget` (F-069) → serialize catalog metadata (mỗi skill một dòng cố định, không body) → nạp full body (`prompt`/`instructions`) chỉ cho skill `selected`; client gọi `GET /skills/catalog` sau token gate nhận danh sách metadata.
- **Alternate F-091:** không có skill được chọn ⇒ prompt 0 body, `tokens_charged=0`, catalog vẫn liệt kê metadata; skill không khai `when` ⇒ eligible như F-069; `mappings/*.json` vắng/rỗng ⇒ catalog rỗng hợp lệ.
- **Error F-091:** pack/manifest chứa field thực thi (`command`/`script`/`exec`/`entrypoint`…) ⇒ `ManifestInvalid` tại biên manifest, 0 process spawn; gọi `/skills/catalog` thiếu/sai token ⇒ 401 trước khi đọc; skill lạ/vượt ngân sách ⇒ giữ reason code F-069 (`unknown_skill`/`budget_exceeded`).
- **Main F-092:** `render_bundle_report` hoặc `campaign_report.render` nhận dữ liệu bundle/campaign đã xác minh → dựng mô hình sơ đồ thuần → sinh `<svg>` chỉ `svg/rect/path/text`, escape XML → nhúng vào 1 file HTML với meta CSP nền `default-src 'none'` → `campaign_report.write` ghi atomic.
- **Alternate F-092:** campaign 0 case/không có dữ liệu sơ đồ ⇒ trang vẫn hợp lệ, bỏ khối sơ đồ; render cùng input ⇒ byte-identical (golden).
- **Error F-092:** nhãn/case id chứa `<script>`, `&`, `"`, `'`, `on*`, `href`, URL ngoài ⇒ thành text đã escape, 0 phần tử/attribute cấm, 0 URL ngoài; `write` vẫn không ném lỗi vào đường hoàn tất campaign.

## Acceptance Index
| Feature | Priority | AC-ids (taxonomy edge của unhappy-path) |
|---|---|---|
| F-091 Skill Catalog & Progressive Disclosure | medium | AC-1, AC-2, AC-3 (manifest field thực thi → typed refusal, no spawn), AC-4 (regression reason code/thứ tự cổng F-069), AC-5 (thiếu/sai token → 401; metadata-only) |
| F-092 Report Diagrams | medium | AC-6 (biên URL ngoài/CSP), AC-7 (injection/XSS → XML-escape + whitelist phần tử), AC-8 (determinism/golden drift), AC-9 (biên hiệu năng/kích thước), AC-10 (input rỗng negative control) |

## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-1 | Catalog metadata ≤30 token/skill, serialize cố định, không chứa `prompt`/`instructions` | 100 skill ⇒ ≤30 token/skill; 2 lần render cùng byte | phu-luc-P7 §D F-091(1); plan §4 P7.1; module-brief §Purpose |
| BR-2 | Full body chỉ nạp cho skill được chọn; `tokens_charged ≤ Σ token_budget` | 0 body skill bị loại trong prompt; charge ≤ tổng `token_budget` | phu-luc-P7 §D F-091(1); registry.py:260-274 |
| BR-3 | Field thực thi (D-05) bị từ chối tại biên manifest: `ManifestInvalid`, 0 process spawn, 0 side effect | 0 subprocess/shell; `reason_code` trong `REASON_CODES` | module-brief §Purpose; phu-luc-P7 §D F-091(3); manifest.py:338-381 |
| BR-4 | Giữ nguyên reason codes F-069 và thứ tự cổng `when → requires.mcp → token_budget` | Tập `{when_not_matched, mcp_not_healthy, budget_exceeded, unknown_skill}` không đổi; AC-12..17 xanh | phu-luc-P7 §D F-091(2); selection.py:13-18; registry.py:228-347 |
| BR-5 | `GET /skills/catalog` chỉ metadata sau token gate hiện có (thiếu/sai token → 401 trước khi đọc) | 200 chỉ metadata, không body/secret; 401 khi thiếu token | phu-luc-P7 §F; server.py:400-405 |
| BR-6 | SVG chỉ `svg`/`rect`/`path`/`text`; escape XML; cấm `<script>`, `on*`, `<foreignObject>`, `href`, URL ngoài | 0 phần tử/attr cấm; payload độc hại thành text literal | module-brief §Purpose; phu-luc-P7 §D F-092(2) |
| BR-7 | Báo cáo 1 file HTML tự chứa, 0 URL ngoài, CSP nền `default-src 'none'`, không nới script/remote | 0 URL ngoài; CSP giữ `default-src 'none'` | module-brief §Purpose; phu-luc-P7 §D F-092(1); report.py:18,55; campaign_report.py:200 |
| BR-8 | Golden snapshot tất định (không timestamp/random) | Cùng input ⇒ byte-identical khớp golden | phu-luc-P7 §D F-092(2); plan §G |
| BR-9 | Giữ nguyên nội dung báo cáo hiện có; `write` atomic, không ném lỗi vào đường hoàn tất campaign | 0 ngoại lệ khi input rỗng; không sót `.tmp-*`/`.part` | campaign_report.py:10-12,138-147,230-270 |
| NFR-1 | Performance/size — campaign 50 case render ≤200ms; `campaign-report.html` ≤200KB | ≤200 ms; ≤204800 byte | phu-luc-P7 §D F-092(3) |
| NFR-2 | Security — không thực thi mã từ manifest/label; CSP không script/remote; 0 secret trong catalog metadata | 0 spawn; 0 `<script>`/URL; 0 secret thô | D-05; ADR-006/AGENTS.md; module-brief §Purpose |
| NFR-3 | Compatibility — không migration schema, không dependency runtime mới; `V2_KINDS`/AC cũ M-013/M-019/M-026 không đổi | Schema v6 nguyên; test cũ xanh | plan §6.6; phu-luc §A.3; plan §4 |

## Ràng buộc & Ranh giới dữ liệu/Quyền
- Biên sửa: `app/extensions/skills/registry.py:228-347`, `app/skills/selection.py`, `app/extensions/manifest.py:194-205`, `app/evidence/report.py:39-102`, `app/evidence/campaign_report.py:150-270`; thêm router tối thiểu `/skills/catalog` + một dòng `include_router` trong `app/api/server.py` theo mẫu M-026 (không format lại dòng khác).
- Không chạm các file trong Non-goals; M-026 đã land/released (không mở lại); không copy mã từ `knowledges/` (D-10).
- Dữ liệu: catalog metadata dựng từ pack builtin (`app/extensions/builtin/skills/*.json`) + `mappings/*.json`, không có bảng DB mới; SVG sinh thuần từ dữ liệu bundle/campaign đã xác minh.
- Quyền: `/skills/catalog` ở sau cùng `_require_settings_token` (401 trước body/đọc); không process nào được spawn từ manifest/label; report là file tĩnh mở offline dưới CSP.
- Giả định: `mappings/*.json` là pack ánh xạ metadata skill (định dạng/vị trí do design chốt — OD-2); từ chối field thực thi dùng `extra="forbid"` hiện có → `schema_invalid` (OD-3).

## Open Decisions
- **OD-1** — Định nghĩa "token" để đo ≤30 token/skill: dùng ước lượng 4 ký tự/token như `estimate_tokens` (`app/agents/runtime.py:99`) hay bộ đếm riêng tất định. Mặc định: hàm ước lượng tất định tương đương. Owner: solution designer.
- **OD-2** — Vị trí/định dạng `mappings/*.json` và tập trường metadata được phép trong CatalogEntry (`id`, `name`, `description`, `version`, `token_budget`, `when`/`requires`). Mặc định: mọi trường `SkillManifest` trừ `prompt`/`instructions`. Owner: solution designer.
- **OD-3** — Tập field nào bị coi là "thực thi" (`command`, `script`, `exec`, `entrypoint`, `args`, `hooks`) và có thêm reason code mới hay dùng `schema_invalid` hiện có (`extra="forbid"`). Mặc định: `schema_invalid`, error class `ManifestInvalid`. Owner: solution designer + security.
- **OD-4** — Nội dung/hình thức sơ đồ (loại sơ đồ, dữ liệu nguồn: counts/failures/thời lượng) và nơi lưu file golden. Owner: solution designer + QA wave 1.
- **OD-5** — CSP report hiện có thêm `img-src data:` và `style-src 'unsafe-inline'` (`report.py:18`): giữ nguyên hay thu về đúng `default-src 'none'` (sẽ phải bỏ screenshot `data:` URI). Mặc định: giữ nguyên CSP hiện có, nền `default-src 'none'`, không nới thêm cho SVG. Owner: solution designer.
