---
id: F-090
name: Multi-format Document Ingestion
slug: multiformat-ingestion
module-id: M-026
status: proposed
classification: local
priority: medium
created: 2026-12-19T02:50:51Z
last-updated: 2026-12-19T03:44:01Z
locked-fields: []
version: 3
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/ingestion/parsers/__init__.py
  - services/agent-orchestrator/app/ingestion/chunker.py
  - services/agent-orchestrator/app/api/ingestion_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_ingestion_multiformat.py
  - services/agent-orchestrator/tests/test/test_ingestion.py
---
# Feature: Multi-format Document Ingestion

## Description

Mở rộng lớp ingestion để `parse_source(source_type, text)` dispatch được 6 loại tài liệu mới — `docx`, `pdf`, `xlsx`, `csv`, `html`, `openapi` — bên cạnh `chat`/`markdown` hiện có, mỗi parser trả đúng hợp đồng `{kind, content}` với `content` là văn bản sạch đọc được; loại ngoài tập đóng vẫn bị từ chối (`UnsupportedSourceError`, 422 ở bề mặt API). `chunk_markdown` nâng `section_path` thành breadcrumb đa cấp cha → con, giữ tính ổn định của `batch_key`/`step_key`. Mọi parser fail-closed trên input hỏng hoặc quá trần kích thước, không outbound mạng, không đọc file ngoài input được chỉ định, và nội dung trước khi tới LLM hoặc được lưu đều đi qua `SecretMasker`.

## Business Intent

Cho phép người dùng nạp tài liệu SOP/đặc tả ở các định dạng phổ biến trong doanh nghiệp (`.docx`, `.pdf`, `.xlsx`, `.csv`, `.html`, OpenAPI) vào kho tri thức của dự án thay vì chỉ markdown/chat, có cấu trúc mục lục rõ ràng để trích dẫn, mà không mở thêm bề mặt rủi ro: không thêm dependency runtime, không gọi mạng, không lộ bí mật và không phá các khoá idempotent đang có.

## Flow Summary

Khi một tài liệu được nạp, tầng trên gọi `parse_source(source_type, content)`. Parser theo `source_type` đọc nội dung — docx/xlsx giải nén ZIP+XML trong bộ nhớ, pdf trích text, csv giữ cấu trúc dòng, html bỏ thẻ giữ text và heading, openapi đọc JSON/YAML cục bộ không fetch `$ref` ngoài — rồi trả `{kind, content}` văn bản đã chuẩn hoá. Loại không thuộc tập đóng, file hỏng hoặc vượt size cap bị từ chối ngay (fail-closed) thay vì trả nội dung rác. `chunk_markdown(content)` băm theo heading và gắn `section_path` là breadcrumb đầy đủ từ heading gốc tới heading lá (ví dụ `# A/## B/### C`), ước lượng token ổn định để `batch_key`/`step_key` không đổi với cùng input. Trước khi nội dung tới LLM hoặc được lưu, `SecretMasker` thay mọi secret bằng placeholder `[REDACTED_*]`.

## Acceptance Criteria

- AC-7 (Must): Given fixture hợp lệ cho từng `source_type` mới trong `docx`, `pdf`, `xlsx`, `csv`, `html`, `openapi`, when gọi `parse_source(source_type, content)`, then trả về đúng dict hai khoá `{kind, content}` (kind khớp loại nguồn và `content` là str non-empty chứa text đọc được của fixture); `chat`/`markdown` giữ nguyên hành vi cũ; `source_type` ngoài tập đóng (ví dụ `yaml`, `exe`) vẫn raise `UnsupportedSourceError` và bề mặt API tương ứng trả 422, không bao giờ rơi về `{"kind": "text"}`. [nguồn: module-brief.md §Purpose "parse tài liệu đa định dạng docx/pdf/xlsx/csv/html/openapi → {kind, content}"; services/agent-orchestrator/app/ingestion/parsers/__init__.py:3-48]
- AC-8 (Must): Given markdown có heading lồng nhiều cấp (và fenced code chứa dòng bắt đầu bằng `#`), when gọi `chunk_markdown`, then `section_path` của mỗi chunk là breadcrumb đầy đủ từ heading gốc tới heading lá, các cấp nối bằng `/` (ví dụ `# A/## B/### C`), phần trước heading đầu tiên giữ `section_path` rỗng, dòng `#` trong code fence không tạo heading, và cùng input luôn cho cùng danh sách chunk/section_path/token_estimate. [nguồn: module-brief.md §Purpose "+ breadcrumb đa cấp"; services/agent-orchestrator/app/ingestion/chunker.py:1-8; [derived: định dạng nối "/" theo docstring chunker.py, giữ dấu "#" như kỳ vọng hiện có của M-003]]
- AC-9 (Must): Given input hỏng hoặc vượt trần (docx/xlsx không phải ZIP hỏng hoặc thiếu XML, entry nén vượt trần, pdf không trích được text, openapi JSON/YAML lỗi, html rỗng, tài liệu vượt size cap 10 MiB = 10485760 byte), when gọi `parse_source`, then parser fail-closed: raise lỗi typed (không trả content một phần/rác, không fallback sang text), không ghi file tạm ra đĩa; tài liệu quá trần bị từ chối trước khi giải nén/parse. [nguồn: module-brief.md §Purpose "fail-closed, size cap"; [derived: chi tiết input hỏng và thứ tự kiểm tra]]
- AC-10 (Must): Given cùng một tài liệu và cùng tham số băm, when băm hai lần (kể cả khi thêm hoặc bớt loại parser khác), then `batch_key` và `step_key` sinh ra giống hệt nhau từng byte và `chunk_markdown` cho kết quả giống hệt (không phụ thuộc thời gian, ngẫu nhiên hay thứ tự dict); các test hiện có của chunker được cập nhật đúng theo breadcrumb ở AC-8 chứ không bị bỏ qua. [nguồn: module-brief.md §Purpose "+ breadcrumb đa cấp"; P7 appendix §D seed F-090 (bàn giao P7.1) "batch_key/step_key không đổi với cùng input (ổn định chunker)"; P7 D-04]
- AC-11 (Must): Given parser mới chạy trong môi trường bị chặn mạng (mọi `socket.connect`/HTTP bị chặn) và tài liệu chứa tham chiếu ngoài (HTML `<img src="http://...">`, OpenAPI `$ref: "https://..."`), when parse fixture cục bộ, then không phát sinh lời gọi mạng hay subprocess nào, không fetch URL/`$ref` ngoài, parser chỉ đọc đúng file/bytes được chỉ định và vẫn trả `{kind, content}` từ dữ liệu cục bộ. [nguồn: module-brief.md §Purpose "Không có scheduler L3, không fetch URL, không outbound mạng."]
- AC-12 (Must): Given tài liệu chứa secret (JWT, `password=...`, API key, connection string, private key) ở bất kỳ định dạng nào trong 6 loại mới, when nội dung parse được đưa tới LLM hoặc được lưu trữ, then mọi chuỗi đã đi qua `app.security.secret_masker` (`mask`/`mask_value`) trước đó, đầu ra chứa placeholder chuẩn `[REDACTED_*]` và 0 lần xuất hiện secret thô; parser/ingestion không tự tạo sanitizer riêng hay bỏ qua bước mask. [nguồn: module-brief.md §Purpose; AGENTS.md KB-006/ADR-006 "SecretMasker chạy trước mọi lời gọi LLM"; P7 appendix §D seed F-090 "secret mask trước LLM"]

## In Scope

- `app/ingestion/parsers/__init__.py`: dispatch cho 6 `source_type` mới (`docx`, `pdf`, `xlsx`, `csv`, `html`, `openapi`), giữ nguyên `chat`/`markdown`; chỉ dùng stdlib Python (`zipfile`, `xml.etree`, `html.parser`, `csv`, `json`…)
- `app/ingestion/chunker.py`: `section_path` thành breadcrumb đa cấp, giữ tính deterministic
- Size cap + từ chối fail-closed bằng lỗi typed (không content một phần)
- Bảo đảm mask qua `SecretMasker` ở biên trước LLM/lưu trữ
- Test `services/agent-orchestrator/tests/test/test_ingestion_multiformat.py` và cập nhật kỳ vọng breadcrumb ở `tests/test/test_ingestion.py` (AC-8, AC-10)
- Seam đọc (read-only): `app/ingestion/parsers/__init__.py:3-48`, `app/ingestion/chunker.py`, `app/security/secret_masker.py`

## Out of Scope

- Không thêm dependency runtime mới vào `pyproject.toml` (chỉ stdlib)
- Không scheduler/worker nền, không quét thư mục tự động (L3), không fetch URL, không outbound mạng, không OCR ảnh (`image` thuộc M-025/M-003)
- Không đổi schema/migration `source_documents` (CHECK `source_type` hiện thiếu `csv`/`html` — xem OD-2)
- Không sửa `app/security/secret_masker.py`, `app/evidence/**`, `app/extensions/skills/**`, `app/skills/selection.py`, `app/targets/**`
- Không đổi hợp đồng `chat`/`markdown`; không hỗ trợ `.doc`/`.xls` nhị phân cũ, PDF scan ảnh, hay YAML parser đầy đủ ngoài stdlib

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Local user / analyst | ingest | Cung cấp tài liệu cục bộ; đọc/ghi kho tài liệu của project |
| Agent runtime / LLM caller | read | Gọi parser để lấy ngữ cảnh; chỉ được nhận nội dung đã mask |
| Parser layer | system | Chỉ đọc đúng bytes/file được truyền vào; không mạng, không subprocess |

## Entities

- `source_documents.source_type` — tập đóng hiện có (`chat`, `markdown`, `docx`, `pdf`, `xlsx`, `openapi`, `code`, `image`) mở rộng với 6 loại parse được ở F-090; lưu ý `csv`/`html` chưa nằm trong CHECK của DB (services/agent-orchestrator/app/storage/db.py:28-29, OD-2).
- `document_chunks.section_path` — breadcrumb đa cấp các heading, nối bằng `/`.
- Hợp đồng parser: dict `{kind, content}`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | `source_type` là tập đóng; ngoài tập raise `UnsupportedSourceError`/422 | AC-7 | services/agent-orchestrator/app/ingestion/parsers/__init__.py:3-48; §4.1 |
| BR-2 | Mọi parser chỉ trả đúng `{kind, content}` | AC-7 | services/agent-orchestrator/app/ingestion/parsers/__init__.py:3-48 |
| BR-3 | Fail-closed + kiểm tra size cap trước khi giải nén/parse | AC-9 | module-brief §Purpose |
| BR-4 | `section_path` = breadcrumb cha→con nối `/`, deterministic | AC-8, AC-10 | module-brief; services/agent-orchestrator/app/ingestion/chunker.py:1-8 |
| BR-5 | Không outbound mạng, không đọc ngoài input được chỉ định | AC-11 | module-brief §Purpose |
| BR-6 | Mọi nội dung đi tới LLM/lưu trữ qua `SecretMasker`, placeholder `[REDACTED_*]` | AC-12 | ADR-006; AGENTS.md KB-006 |
| BR-7 | `batch_key`/`step_key` bất biến với cùng input | AC-10 | P7 D-04; seed F-090 |

## Testing Strategy

Kế hoạch (QA wave 1 xác nhận/điền): `services/agent-orchestrator/tests/test/test_ingestion_multiformat.py`, chạy `python -m pytest services/agent-orchestrator/tests/test/test_ingestion_multiformat.py services/agent-orchestrator/tests/test/test_ingestion.py -q`; gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Fixture dựng ngay trong test bằng stdlib (ZIP cho docx/xlsx, PDF tối thiểu, CSV/HTML/OpenAPI chuỗi tĩnh), không cần mạng; phủ đủ 6 loại hợp lệ, type lạ → lỗi, input hỏng/quá trần, breadcrumb lồng, chặn `socket` để chứng minh không outbound, và secret trong fixture → placeholder.
