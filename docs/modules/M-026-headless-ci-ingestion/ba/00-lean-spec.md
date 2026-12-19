---
module-id: M-026
module-name: Headless CI & Multi-format Ingestion
stage: engineering-business-analyst
output: lean
verdict: Pass
generated-at: 2026-12-19T03:20:00Z
depends-on: [M-011, M-013, M-003, M-009]
features: [F-089, F-090]
sources: [module-brief.md §Purpose, docs/intel/_intake/TRI-1797650025975-2d1d.json, ke-hoach-nang-cap-P7-tu-kho-tri-thuc.md §4 §6 §G, phu-luc-P7-dang-ky-module-feature.md §D §F §G, docs/MASTER_SPECIFICATION.md §3 §4.1, AGENTS.md]
---

## Phạm vi và Non-goals
- **F-089 (high):** CLI `qa-studio campaign run --project <id> --campaign <id> --max-parallel <n> --json` chạy offline, gọi `RunnerHealer.run_campaign` + `campaign_report.write`, stdout JSON `{counts, verdict, evidence}` đã mask, exit 0/1/2.
- **F-090 (medium):** `parse_source` cho `docx/pdf/xlsx/csv/html/openapi` → `{kind, content}`; `chunk_markdown` breadcrumb đa cấp; fail-closed + size cap.
- **Non-goals:** không scheduler L3, không fetch URL/outbound mạng, không thêm dependency runtime, không sửa `runner_healer.py`/`campaign_report.py`/`report.py`/`skills/**`/`targets/**`/`secret_masker.py`, không đổi verdict machine/evidence gate, không migration schema.

## Actors và Flows
- **Main F-089:** CI operator → CLI (validate args/env) → `RunnerHealer.run_campaign(campaign_id, max_parallel=N)` → case qua `qa-runner-mcp` → `CampaignService.record_case_result` (gate PASS-cần-evidence) → `campaign_report.write` (html + summary atomic) → `CampaignService.status` → mask → stdout JSON → exit 0/1.
- **Alternate F-089:** bỏ `--max-parallel` → mặc định 4; report lỗi → `report_error` trong `evidence`, verdict/exit giữ nguyên.
- **Error F-089:** tham số/env/project/campaign/binary sai → JSON lỗi đã mask, exit 2, không side effect; evidence thiếu → case hạ UNKNOWN → exit 1.
- **Main F-090:** gọi `parse_source(source_type, content)` → parser theo loại → `{kind, content}` → `chunk_markdown` breadcrumb → mask trước LLM/lưu trữ.
- **Alternate F-090:** `chat`/`markdown` giữ nguyên hành vi; heading lồng → breadcrumb đầy đủ.
- **Error F-090:** type ngoài tập đóng → `UnsupportedSourceError`/422; input hỏng hoặc quá trần → fail-closed, không content một phần.

## Acceptance Index
| Feature | Priority | AC-ids (taxonomy edge của unhappy-path) |
|---|---|---|
| F-089 Headless Campaign CLI | high | AC-1, AC-2, AC-3 (invalid input/config → exit 2, no side effect), AC-4 (report partial/error), AC-5 (missing evidence → UNKNOWN), AC-6 (secret leak) |
| F-090 Multi-format Ingestion | medium | AC-7 (unsupported type → 422), AC-8 (nested heading/code fence), AC-9 (malformed/oversize → fail-closed), AC-10 (determinism/drift), AC-11 (network/out-of-scope read), AC-12 (secret leak) |

## Business Rules & NFR
| ID | Rule / NFR | Target đo được | Nguồn |
|---|---|---|---|
| BR-1 | Exit code: 0 PASS, 1 mọi verdict khác PASS, 2 lỗi cấu hình | Chỉ 3 mã; stdout 1 JSON object | module-brief §Purpose |
| BR-2 | Mask trước mọi output | 0 secret thô; placeholder `[REDACTED_*]` | ADR-006; module-brief "stdout mask secret" |
| BR-3 | PASS chỉ ghi khi evidence bundle đầy đủ | Gate M-013 không bị vượt | services/agent-orchestrator/app/campaigns/service.py:289-299 |
| BR-4 | `source_type` closed set | 6 loại mới parse được; loại lạ → 422 | services/agent-orchestrator/app/ingestion/parsers/__init__.py:3-48 |
| BR-5 | Fail-closed + size cap | 0 content một phần; quá trần bị từ chối trước parse | module-brief §Purpose |
| BR-6 | Không outbound mạng, không đọc ngoài input | 0 socket/subprocess; 0 fetch `$ref`/URL | module-brief §Purpose |
| BR-7 | Determinism khoá | `batch_key`/`step_key` giống từng byte với cùng input | P7 D-04; seed F-090 |
| NFR-1 | Security — zero-leak | 0 byte secret thô ở stdout/JSON/chunk trước LLM | ADR-006; AGENTS.md KB-006 |
| NFR-2 | Compatibility — no new runtime deps | `[project].dependencies` không đổi; chỉ thêm `[project.scripts]` | appendix P7 §A.7 |
| NFR-3 | Reliability — atomic report | Không `.tmp-*`/`.part` sót; summary khớp stdout | services/agent-orchestrator/app/evidence/campaign_report.py:266-270 |

## Ràng buộc & Ranh giới dữ liệu/Quyền
- M-026 land trước M-027; `app/cli/` + `pyproject.toml` thuộc M-026.
- Không chạm `app/extensions/skills/**`, `app/skills/selection.py`, `app/evidence/report.py`, `app/evidence/campaign_report.py`, `app/targets/**`; không copy mã từ `knowledges/` (D-10).
- CLI chạy local, không mở port/mạng; chỉ đọc DB (`QA_DB_PATH`), binary runner (`QA_RUNNER_MCP_BIN`), evidence root (`AI_QA_EVIDENCE_ROOT`/`QA_EVIDENCE_ROOT` hoặc `~/.ai-qa-test-studio/evidence`).
- Parser chỉ đọc đúng bytes/file được truyền, không ghi file tạm; tài liệu quá size cap bị từ chối trước khi giải nén/parse. Size cap: 10 MiB = 10485760 byte (xem OD-1).
- Schema gap: CHECK `source_documents.source_type` (services/agent-orchestrator/app/storage/db.py:28-29) chỉ nhận `chat,markdown,docx,pdf,xlsx,openapi,code,image`; `csv`/`html` parse được nhưng chưa persist được nếu không mở rộng CHECK (ngoài quyền M-026 — OD-2).

## Open Decisions
- **OD-1** — Trần kích thước tài liệu (byte) chưa có trong nguồn; chốt mặc định 10 MiB = 10485760 byte, owner có thể đổi số này. Owner: product owner / solution designer.
- **OD-2** — `csv`/`html` thiếu trong CHECK `source_documents.source_type` (services/agent-orchestrator/app/storage/db.py:28-29): chọn parser hỗ trợ ở M-026, còn mở rộng CHECK/migration giao M-002 owner (hoặc API không persist hai loại này). Owner: solution designer + M-002 owner.
- **OD-3** — Dạng trường `evidence` trong JSON (`report_html`, `report_summary`, `report_error`) và bề mặt HTTP ingestion cho 422 do design chốt. Owner: solution designer.
- **OD-4** — Breadcrumb làm đổi `section_path` của heading lồng (test M-003 `test_ingestion.py` cần cập nhật theo AC-8). Owner: QA wave 1 / solution designer.
- **OD-5** — Exit code cho verdict khác PASS mà không phải FAIL (BLOCKED/INDETERMINATE/UNKNOWN): mặc định 1 theo fail-closed. Owner: product owner.
