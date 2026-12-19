---
id: F-091
name: Skill Catalog & Progressive Disclosure
slug: skill-catalog-progressive
module-id: M-027
status: proposed
classification: local
priority: medium
created: 2026-12-19T02:50:54Z
last-updated: 2026-12-19T04:29:56Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/extensions/skills/registry.py
  - services/agent-orchestrator/app/skills/selection.py
  - services/agent-orchestrator/app/extensions/manifest.py
  - services/agent-orchestrator/app/api/skills_catalog_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_skill_catalog_budget.py
---
# Feature: Skill Catalog & Progressive Disclosure

## Description

F-091 thay cách nạp skill hiện tại (6 builtin skill đưa toàn bộ `prompt`/`instructions` inline vào prompt) bằng **progressive disclosure hai tầng**: tầng đầu là catalog metadata gọn (serialize cố định, ≤30 token/skill, chỉ các trường mô tả như `id`, `name`, `description`, `version`, `token_budget`, điều kiện `when`/`requires` — không chứa body); tầng sau chỉ nạp full body (`prompt`/`instructions`) cho đúng những skill được bước chạy chọn qua cổng `when → requires.mcp → token_budget` của F-069. Catalog được dựng từ pack builtin (`app/extensions/builtin/skills/*.json`) và `mappings/*.json`, phơi ra qua `GET /skills/catalog` (chỉ metadata, sau token gate hiện có). Biên manifest `SkillManifest` (`app/extensions/manifest.py:194-205`, `extra="forbid"`) từ chối mọi field thực thi theo D-05 bằng `ManifestInvalid` và tuyệt đối không spawn process.

## Business Intent

Prompt gửi LLM là nút chi phí chính của sản phẩm; nhồi toàn bộ body của mọi skill vào mọi bước làm tăng token vô ích và làm loãng chỉ dẫn. Mục đích là giảm chi phí token xuống mức "chỉ trả cho skill thực sự được chọn" (gate P7.1: catalog ≤30 token/skill) mà vẫn giữ nguyên khả năng giải thích vì sao một skill được chọn hay bị loại (reason codes F-069) và không mở thêm bất kỳ bề mặt thực thi mã nào từ dữ liệu skill.

## Flow Summary

**Main:** runtime/step gom tập skill ứng viên → `SkillRegistry.select`/`prepare` chạy cổng F-069 (`when → requires.mcp → token_budget`) → chỉ skill `selected` mới được nạp full body (`prompt`/`instructions`) vào prompt; skill không được chọn chỉ xuất hiện ở dạng metadata. Song song, `GET /skills/catalog` sau token gate trả danh sách metadata (serialize cố định, không body) để client/agent xem trước khi chọn.
**Alternate:** skill không khai `when` ⇒ eligible như F-069; không có skill nào được chọn ⇒ catalog vẫn liệt kê metadata, prompt không có body nào, `tokens_charged = 0`; pack không có `mappings/*.json` hoặc rỗng ⇒ catalog rỗng hợp lệ.
**Error:** pack/manifest chứa field thực thi (ví dụ `command`, `script`, `exec`, `entrypoint`) ⇒ `ManifestInvalid` tại biên manifest, 0 process spawn; gọi `/skills/catalog` thiếu/sai token ⇒ 401 trước khi đọc; skill id lạ hoặc vượt ngân sách ⇒ giữ nguyên reason code `unknown_skill`/`budget_exceeded` của F-069.

## Acceptance Criteria

- AC-1 (Must): Given 100 skill manifest có metadata (mỗi skill `id`, `name`, `description`, `version`, `token_budget`, có thể có `when`/`requires`), when serialize catalog metadata (hàm catalog dùng cho `GET /skills/catalog`), then kết quả là chuỗi cố định theo thứ tự tất định (chạy lại cùng input cho cùng byte), mỗi skill tốn ≤30 token đo bằng bộ ước lượng token tất định (xem OD-1), và phần serialize của từng skill không chứa body `prompt`/`instructions`. [nguồn: phu-luc-P7 §D F-091: "catalog 100 skill serialize cố định ≤30 token/skill"; ke-hoach-nang-cap-P7 §4 P7.1 cổng ra "catalog ≤30 token/skill"; module-brief §Purpose "catalog metadata ~30 token/skill trước"]
- AC-2 (Must): Given một bước chạy có nhiều skill ứng viên trong đó cổng F-069 chỉ chọn một tập con, when `SkillRegistry.select`/`prepare` trả `SelectionOutcome`/`PreparedSkills`, then full body (`prompt`/`instructions`) chỉ xuất hiện trong `prompt` của các skill `selected` (body của skill bị loại hoặc không được chọn không xuất hiện một lần nào), và `tokens_charged` không vượt quá tổng `token_budget` của các skill được chọn (`tokens_charged ≤ Σ token_budget`). [nguồn: phu-luc-P7 §D F-091: "chỉ skill được chọn mới nạp full body; tokens_charged ≤ Σ token_budget"; services/agent-orchestrator/app/extensions/skills/registry.py:260-274]
- AC-3 (Must): Given một manifest skill chứa field thực thi ngoài tập trường cho phép (ví dụ `command`, `script`, `exec`, `entrypoint`, `args`, `hooks`), when manifest được nạp qua biên `parse_manifest` (`app/extensions/manifest.py`), then nó bị từ chối bằng lỗi typed `ManifestInvalid` (`manifest_invalid`) với `reason_code` thuộc tập đóng `REASON_CODES` (mặc định `schema_invalid` do `extra="forbid"` — xem OD-3), và 0 process/subprocess/shell nào được spawn (không có side effect). [nguồn: phu-luc-P7 §D F-091: "pack chứa field thực thi → manifest_invalid, không spawn process"; module-brief §Purpose "từ chối field thực thi theo D-05"]
- AC-4 (Must): Given các kịch bản chọn skill của F-069 (AC-12..AC-17), when chạy lại qua `SkillRegistry`/`app/skills/selection.py` sau khi thêm catalog và progressive disclosure, then tập reason code đóng giữ nguyên `{when_not_matched, mcp_not_healthy, budget_exceeded, unknown_skill}`, thứ tự cổng giữ nguyên `when → requires.mcp → token_budget`, mỗi ứng viên vẫn đúng một reason code đầu tiên không thoả, và `SelectionTrace`/API trace vẫn đủ `selected`/`rejected`/`tokens_charged`. [nguồn: phu-luc-P7 §D F-091: "reason codes của F-069 giữ nguyên (AC-12..17)"; services/agent-orchestrator/app/skills/selection.py:13-18; services/agent-orchestrator/app/extensions/skills/registry.py:228-347]
- AC-5 (Must): Given router tối thiểu `GET /skills/catalog` gắn sau cùng token gate hiện có trong `app/api/server.py` (mẫu `include_router` của M-026, dòng 400-405), when (a) caller không có hoặc sai token gọi endpoint, then nhận 401 trước khi bất kỳ catalog/metadata nào được đọc; when (b) caller hợp lệ gọi endpoint, then nhận 200 với JSON chỉ gồm metadata của từng skill (không có `prompt`/`instructions` body, không secret thô) và không có field nào ngoài metadata. [nguồn: phu-luc-P7 §F: "Skills: `GET /skills/catalog` (chỉ metadata)"; services/agent-orchestrator/app/api/server.py:400-405; AGENTS.md KB-006/ADR-006]

## In Scope

- Catalog metadata builder: serialize cố định theo thứ tự tất định, ≤30 token/skill, chỉ metadata (không body), đo bằng bộ ước lượng token tất định (OD-1)
- Nguồn pack: builtin skills (`services/agent-orchestrator/app/extensions/builtin/skills/*.json`) + `mappings/*.json` (vị trí/định dạng do design chốt — OD-2)
- Progressive disclosure trong `SkillRegistry` (`app/extensions/skills/registry.py:228-347`) và `app/skills/selection.py`: full body chỉ nạp cho skill được chọn; giữ nguyên `SelectionOutcome`/`SelectionTrace`/reason codes F-069
- `GET /skills/catalog` chỉ metadata: router tối thiểu mới + một dòng `include_router` trong `app/api/server.py` theo mẫu M-026, sau `_require_settings_token` (401 trước khi đọc)
- Biên manifest `SkillManifest` (`app/extensions/manifest.py:194-205`): từ chối field thực thi theo D-05 bằng `ManifestInvalid`, không spawn process
- Seam đọc/ghi (chỉ các file này): `app/extensions/skills/registry.py:228-347`, `app/skills/selection.py`, `app/extensions/manifest.py:194-205`, `app/api/server.py` (một dòng)

## Out of Scope

- Không marketplace, không cài/upgrade/pin/uninstall skill (M-019/F-067/F-068 đã sở hữu), không UI/shell mới
- Không thực thi skill, không chạy mã, không spawn subprocess/shell từ bất kỳ manifest hay catalog nào (D-05)
- Không sửa `app/agents/**`, `app/storage/migrations.py`, `app/campaigns/service.py`, `app/evidence/store.py`, `app/targets/**`, `app/browser/a11y_snapshot.py`, `app/cli/**`, `app/ingestion/**`, `app/evidence/report.py`, `app/evidence/campaign_report.py`
- Không migration schema, không thêm bảng DB, không thêm dependency runtime mới
- Không đổi reason code/thứ tự cổng/ngữ nghĩa `SkillUnavailable` của F-069 (AC-12..17 của M-019)
- Không copy mã từ `knowledges/` (D-10); không chạm module M-026 đã phát hành

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Agent runtime / skill selector | caller | Đọc catalog metadata, gọi `select`/`prepare`; chỉ nhận full body của skill được chọn; không tự đọc body skill khác |
| Settings/API client (loopback, có token) | reader | `GET /skills/catalog` chỉ metadata sau `_require_settings_token`; thiếu/sai token → 401 trước khi đọc |
| Pack author (người viết manifest skill) | write manifest | Ghi `app/extensions/builtin/skills/*.json` hoặc `mappings/*.json`; field thực thi bị từ chối tại biên nạp |
| Anonymous network caller | none | 401 trước body/đọc; không có bề mặt từ xa mới |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| CatalogEntry (metadata) | `id`, `name`, `description`, `version`, `token_budget`, tuỳ chọn `when`/`requires`; KHÔNG chứa `prompt`/`instructions`; serialize cố định ≤30 token/skill |
| SkillManifest | Giữ nguyên `app/extensions/manifest.py:194-205` (`extra="forbid"`); field ngoài tập cho phép → `ManifestInvalid` |
| SelectionOutcome / StepSelectionTrace | Kế thừa nguyên F-069 (`app/skills/selection.py`); reason code đóng không đổi |
| Skill pack | Tập manifest skill builtin (`app/extensions/builtin/skills/*.json`) hợp nhất với `mappings/*.json` (định dạng do design chốt — OD-2) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Catalog metadata ≤30 token/skill, serialize cố định, không chứa `prompt`/`instructions` | catalog | phu-luc-P7 §D F-091(1); plan §4 P7.1; module-brief §Purpose |
| BR-2 | Full body chỉ nạp cho skill được chọn; `tokens_charged ≤ Σ token_budget` | selection | phu-luc-P7 §D F-091(1); registry.py:260-274 |
| BR-3 | Field thực thi bị từ chối tại biên manifest (`ManifestInvalid`, D-05), 0 process spawn, 0 side effect | manifest | module-brief §Purpose; phu-luc-P7 §D F-091(3); manifest.py:338-381 |
| BR-4 | Reason codes F-069 và thứ tự cổng `when → requires.mcp → token_budget` giữ nguyên | selection | phu-luc-P7 §D F-091(2); selection.py:13-18; registry.py:228-347 |
| BR-5 | `GET /skills/catalog` chỉ metadata, sau token gate hiện có (thiếu/sai token → 401 trước khi đọc) | API | phu-luc-P7 §F; server.py:400-405 |

## Testing Strategy

Test bắt buộc: `services/agent-orchestrator/tests/test/test_skill_catalog_budget.py`; lệnh chạy chính xác (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_skill_catalog_budget.py -q`. Chạy cặp theo triage: `python -m pytest tests/test/test_skill_catalog_budget.py tests/test/test_report_diagram.py -q`; cổng lint `python -m ruff check app tests` (cwd `services/agent-orchestrator`), bất biến `python scripts/check_layers.py` (cwd `.`), gate tổng `powershell -NoProfile -File scripts/test-all.ps1`. Fixture đề xuất: 100 manifest skill sinh tự động (đo ≤30 token/skill và serialize cố định); pack chứa field thực thi (`command`/`script`/`exec`) → `ManifestInvalid`, spy chứng minh 0 subprocess/shell; ma trận chọn skill F-069 AC-12..17; `SkillRegistry` chứng minh body skill bị loại không vào prompt và `tokens_charged ≤ Σ token_budget`; API `/skills/catalog` không token → 401, có token → 200 chỉ metadata (không có `prompt`/`instructions`). Không gọi model thật, không gọi mạng.
