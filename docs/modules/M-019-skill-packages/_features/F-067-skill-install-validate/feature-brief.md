---
id: F-067
name: Install & Validate
slug: skill-install-validate
module-id: M-019
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:49:10Z
last-updated: 2026-12-11T09:36:28Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/skills/__init__.py
  - services/agent-orchestrator/app/skills/loader.py
  - services/agent-orchestrator/app/skills/install.py
  - services/agent-orchestrator/app/api/skills_router.py
  - services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py
  - apps/desktop-ui/src/components/skills/skillsSettings.ts
  - apps/desktop-ui/tests/skills_settings.test.ts
---
# Feature: Install & Validate

## Description

F-067 là cửa vào duy nhất để đưa một skill package "lạ" vào workspace. Operator trỏ tới một thư mục hoặc một file `.zip` tại Settings > Kỹ năng, chọn cấp đích (`workspace` hoặc `project`), rồi hệ thống kiểm từng entry: chuẩn hoá đường dẫn và kiểm containment theo component trước khi đọc (ADR-010), từ chối `..`, đường dẫn tuyệt đối, ổ đĩa khác và symlink/windows reparse trỏ ra ngoài package root; đếm số entry và tổng byte giải nén so với trần cấu hình; parse `SKILL.json`; đối chiếu `sha256` nếu operator khai checksum; chỉ sau đó mới stage vào thư mục tạm cùng ổ đĩa và đổi tên nguyên tử vào `<level>/skills/<skill_id>/`. Mọi từ chối trả một `reason_code` thuộc tập đóng kèm đúng một audit row `deny`; mọi lỗi giữa đường rollback về đúng trạng thái trước lần import.

## Business Intent

Skill hiện chỉ nạp được bằng cách chép tay file JSON vào cây `.qa/extensions/` — không có biên kiểm nào cho đường dẫn, kích thước hay toàn vẹn nội dung, nên một zip dựng sẵn có thể ghi đè ra ngoài thư mục skill hoặc mang payload khổng lồ vào máy người dùng. F-067 biến "cài skill" thành một giao dịch có kiểm chứng: mỗi lần cài hoặc bị từ chối với lý do đọc được, hoặc hoàn tất nguyên tử và để lại checksum làm mốc đối chiếu cho các lần upgrade sau (F-068). Đây là điều kiện để người dùng không chuyên vẫn dám cài skill từ nguồn ngoài.

## Flow Summary

**Main:** operator mở Settings > Kỹ năng → chọn nguồn (thư mục hoặc `.zip`) và cấp đích → hệ thống liệt kê entry, chuẩn hoá + resolve từng đường dẫn và kiểm containment → kiểm trần `skills.install_max_entries` rồi `skills.install_max_bytes` → parse `SKILL.json` qua schema của F-049 → tính `sha256` và so với checksum operator khai (nếu có) → ghi vào staging dir cùng ổ đĩa với đích → đổi tên nguyên tử vào `<level>/skills/<skill_id>/` → ghi audit `allow` → load lại registry → skill xuất hiện với `effective_level` và `sha256`.
**Alternate:** operator không khai checksum ⇒ báo cáo vẫn trả `sha256` tính được và giá trị đó thành checksum gốc của install record; package đã tồn tại đúng cùng nội dung ⇒ trả `already_installed` (idempotent, không ghi thêm audit `allow`).
**Error:** `path_escape`, `symlink_escape`, `size_exceeded`, `manifest_missing`, `schema_invalid`, `checksum_mismatch`, `duplicate_conflict`, `io_error` ⇒ cây đích giữ nguyên từng byte, staging dir bị xoá, đúng một audit row `deny`, operator thấy `reason_code` + entry vi phạm.

## Acceptance Criteria

- AC-1 (Must): Given một skill package (thư mục hoặc `.zip`) có `SKILL.json` hợp lệ theo schema skill của F-049 và mọi entry sau resolve đều nằm trong package root, when operator import vào cấp `project`, then package được ghi vào `<project>/.qa/extensions/project/skills/<skill_id>/`, báo cáo trả `status=installed` kèm `skill_id`, `version`, `sha256`, `size_bytes`, `entry_count`, và lần load kế tiếp của registry (F-049) chứa skill đó với `effective_level=project`. (nguồn: "import dir/zip có chống zip-slip/symlink, size cap, checksum và rollback" — `module-brief.md` §Purpose)
- AC-2 (Must, unhappy — path traversal): Given một package chứa entry `../evil/SKILL.json`, một đường dẫn tuyệt đối, hoặc một symlink/windows reparse trỏ ra ngoài package root, when operator import, then lần cài bị từ chối với `reason_code` `path_escape` (đường dẫn) hoặc `symlink_escape` (link), không file nào được ghi ngoài package root — hash của cây đích trước và sau bằng nhau —, đúng một audit row `deny` mang đường dẫn đã chuẩn hoá, và registry không thêm skill nào. (nguồn: "package ingest with path/size/checksum refusals" — `TRI-1796972100667-a371.request_summary`; cách kiểm: ADR-010 bước 1–5)
- AC-3 (Must, boundary — size cap): Given package có tổng byte giải nén lớn hơn `skills.install_max_bytes` (mặc định 10 MiB) hoặc số entry lớn hơn `skills.install_max_entries` (mặc định 2000), when import, then bị từ chối `size_exceeded` trước khi giải nén byte đầu tiên; khi tổng byte hoặc số entry **bằng đúng** trần thì package được nhận (biên dùng `>`, không phải `>=`). (nguồn: "size cap" — `module-brief.md` §Purpose)
- AC-4 (Must): Given operator khai `expected_sha256`, when import, then checksum tính trên nội dung chuẩn hoá của package phải khớp từng byte mới được cài; lệch ⇒ `checksum_mismatch`, không ghi gì; khi không khai, then báo cáo vẫn trả `sha256` tính được và đó là giá trị lưu trong install record để F-068 so sánh ở lần upgrade sau. (nguồn: "checksum" — `module-brief.md` §Purpose)
- AC-5 (Must, unhappy — rollback): Given package đã stage xong nhưng bước ghi đích thất bại (đổi tên lỗi, đích đã có `skill_id` cùng cấp với nội dung khác, hoặc registry từ chối), when import kết thúc, then cây skill trước lần import vẫn load được y nguyên — `digest` của `LoadReport` trước và sau bằng nhau —, báo cáo trả `status=rolled_back` kèm `reason_code` `duplicate_conflict` hoặc `io_error`, staging dir không còn, và đúng một audit row `deny`. (nguồn: "rollback" — `module-brief.md` §Purpose)

## In Scope

- Import từ thư mục và từ `.zip` vào cấp `workspace` hoặc `project`; chọn cấp đích là tham số của lần cài.
- Chuẩn hoá + kiểm containment theo component cho từng entry, từ chối `..`, đường dẫn tuyệt đối, ổ đĩa khác, symlink/reparse trỏ ra ngoài (dùng lại cách kiểm của ADR-010, không viết dialect mới).
- Trần kích thước: `skills.install_max_bytes`, `skills.install_max_entries` khai trong `DEFAULT_SETTING_KEYS` (M-015 F-054), có mặc định ở trên.
- Checksum `sha256` của nội dung package: khai bởi operator (tuỳ chọn) hoặc tính và ghi lại.
- Giao dịch cài: staging dir cùng ổ đĩa + đổi tên nguyên tử + rollback; đúng một audit row cho mỗi lần cài/từ chối.
- Bề mặt Settings > Kỹ năng: nút import, form chọn nguồn/cấp/checksum, hiển thị `reason_code` + entry vi phạm khi bị từ chối.

## Out of Scope

- **Biên với M-014 F-049:** F-067 không định nghĩa lại schema manifest, thứ tự nạp ba cấp, resolve `skill_id` hay ghi đè. Nó ghi package vào đúng cây mà `app/extensions/loader.py` đã quét và để loader tiếp tục là nơi quyết định winner; `LoadReport`/`Override`/`rejected` của F-049 là hợp đồng đọc, không sửa. F-067 cũng không thêm luật `rejected` mới cho manifest sai schema — nó từ chối trước khi ghi, dùng `schema_invalid`.
- **Biên với M-020 F-072:** F-072 sở hữu shell của Configuration Center (popup, điều hướng 5 mục, render key từ `/settings/schema`, primitive `Field`/`Table`/`Dialog`, trạng thái loading/empty/error và a11y toàn cục). F-067 chỉ sở hữu nội dung + hành vi của mục Kỹ năng và dùng lại primitive/shell sẵn có; không định nghĩa lại chrome, không đổi điều hướng.
- Marketplace skill từ xa, cài qua mạng, tải package từ URL.
- Ký số plugin / xác thực chữ ký nhà phát hành.
- Nâng cấp, pin, uninstall, hiển thị nguồn hiệu lực (F-068); điều kiện chọn skill lúc chạy (F-069).
- Vòng đời MCP server (M-018) và quyền fs/network của extension (M-014 F-051).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator (người dùng local) | writer | Chọn nguồn, cấp đích, checksum; đọc mọi `reason_code`. Không có auth/RBAC trong MVP (Q-04) nên "quyền" ở đây là ranh giới thao tác, không phải tài khoản. |
| Install service (in-process) | writer | Ghi vào staging + đích, ghi audit qua F-051; chỉ được ghi trong `<level>/skills/` của `LEVELS` (builtin/workspace/project). |
| Extension loader / registry (F-049) | reader-only input | Đọc cây sau khi cài; F-067 không gọi `resolve` của loader để tự quyết winner. |
| Audit writer (M-014 F-051) | writer | Nhận đúng một row cho mỗi lần cài (`allow`) hoặc từ chối (`deny`). |
| QA/operator | reader | Đọc install record, `reason_code`, audit row. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `SkillPackage` | `source` (dir/zip path), `skill_id`, `version`, `manifest_sha256`, `size_bytes`, `entry_count`, `files: list[{rel_path, sha256, bytes}]`. |
| `InstallTarget` | `scope ∈ {workspace, project}`, `level_dir` (đã resolve), dẫn xuất từ `LEVELS` của F-049; `builtin` không phải đích cài. |
| `InstallReport` | `status ∈ {installed, already_installed, rolled_back, refused}`, `reason_code` (tập đóng dưới), `skill_id`, `version`, `sha256`, `installed_path`, `offending_entry: str \| null`. |
| `RefusalReason` (tập đóng) | `path_escape`, `symlink_escape`, `size_exceeded`, `manifest_missing`, `schema_invalid`, `checksum_mismatch`, `duplicate_conflict`, `io_error`. |
| `InstallRecord` | `skill_id`, `scope`, `version`, `sha256`, `installed_at`, `source_label`; là mốc so sánh của F-068. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F067-1 | Không byte nào rời khỏi package root: mỗi entry được resolve rồi kiểm containment **theo component** trước khi đọc; so khớp chuỗi/`startswith` bị cấm. | ingest | ADR-010 §Decision 2–5; "chống zip-slip/symlink" |
| BR-F067-2 | Trần kích thước áp trước khi giải nén; biên là `>` nên đúng bằng trần vẫn hợp lệ; trần khai trong settings registry, không hard-code trong service. | ingest | "size cap"; MODULE_PLAN §1.2 (một settings store có kiểu) |
| BR-F067-3 | Cài là giao dịch: staging cùng ổ đĩa → đổi tên nguyên tử; mọi lỗi sau khi bắt đầu ghi ⇒ rollback, cây cũ load được y nguyên, không để lại package nửa vời. | ingest | "rollback" |
| BR-F067-4 | Một lần cài/từ chối sinh **đúng một** audit row (`allow`/`deny`) mang đường dẫn đã chuẩn hoá và `reason_code`; lý do thuộc tập đóng đã khai, không chuỗi tự do. | audit | "checksum" + ADR-010 (đúng một audit row `deny`) |
| BR-F067-5 | F-067 không quyết định skill nào hiệu lực: sau khi cài, loader F-049 nạp lại và tự resolve ba cấp; F-067 chỉ báo `effective_level` đọc từ `LoadReport`. | boundary | "M-019 must extend that seam, not duplicate it" (work order) |

## Testing Strategy

Neo kiểm thử đề xuất cho design/QA (chưa tồn tại): `services/agent-orchestrator/tests/test/test_skill_install.py` (pytest). Ca bắt buộc: zip có entry `../`; zip có entry tuyệt đối; thư mục chứa symlink trỏ ra ngoài; tổng byte = trần / = trần + 1; entry count = trần / = trần + 1; checksum khớp / lệch 1 byte; ghi đích lỗi giữa đường ⇒ `digest` trước = sau; đếm audit row = 1 cho mỗi ca. Đối chiếu chéo: `LoadReport` của `app/extensions/loader.py` trước và sau lần rollback.
