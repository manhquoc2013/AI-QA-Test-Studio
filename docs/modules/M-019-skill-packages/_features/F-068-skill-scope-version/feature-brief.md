---
id: F-068
name: Manage, Scope & Version
slug: skill-scope-version
module-id: M-019
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:49:12Z
last-updated: 2026-12-11T09:36:29Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/skills/manage.py
  - services/agent-orchestrator/app/extensions/loader.py
  - services/agent-orchestrator/app/api/skills_router.py
  - services/agent-orchestrator/tests/test/acceptance/test_f068_skill_scope_version.py
  - apps/desktop-ui/src/components/skills/SkillsSection.tsx
  - apps/desktop-ui/tests/skills_settings.test.ts
---
# Feature: Manage, Scope & Version

## Description

F-068 là mặt quản trị của skill package: liệt kê mọi skill đã nạp kèm **nguồn hiệu lực** (`effective_level`, đường dẫn, `sha256`, `version`), các bản bị che khuất (`shadowed_sources`) và lý do chúng không hiệu lực; nâng cấp một package lên bản mới bằng cách xem trước diff (file thêm/xoá/đổi, field manifest đổi gồm `token_budget`, `requires.mcp`, `when`) rồi mới áp dụng; ghim (`pin`) một `skill_id` vào đúng `version` để lần import hay upgrade sau không đổi ngầm hành vi của agent; và gỡ (`uninstall`) package ở cấp workspace/project. Mọi thao tác ghi đều đi qua cùng giao dịch staging + rollback của F-067 và để lại đúng một audit row; `builtin` chỉ đọc.

## Business Intent

Một khi skill ảnh hưởng trực tiếp tới prompt và ngân sách token của agent, người vận hành phải trả lời được ba câu trước khi tin hệ thống: skill này **đang** chạy từ đâu, bản nào đang bị che, và bản mới thay đổi cái gì. Không có ba câu đó, upgrade là hành vi đổi ngầm và pin không thể thực thi. F-068 biến registry đã có (F-049) thành bề mặt quản trị có thể kiểm chứng: cùng một cây skill luôn cho cùng một danh sách, diff hiện trước khi ghi, pin thắng mọi lần nạp, và gỡ ở cấp cao để lộ lại bản cấp thấp thay vì để lại khoảng trống.

## Flow Summary

**Main:** operator mở Settings > Kỹ năng → danh sách skill (mỗi dòng: `skill_id`, `version`, `effective_level`, `source_path`, `sha256`, cờ `pinned`) → mở một skill → thấy `shadowed_sources` (cấp, đường dẫn, `sha256` của từng bản bị che) → chọn "Nâng cấp" với package mới → hệ thống dựng diff so với bản đang hiệu lực → operator xác nhận → áp dụng qua giao dịch F-067 → ghi audit `upgrade` → load lại và hiện version mới.
**Alternate:** operator ghim `skill_id` vào `version` đang chạy ⇒ `skills.pins` ghi ở scope `project` (hoặc `workspace`); lần nạp sau, bản không khớp pin bị báo `pinned` và không thành hiệu lực. Unpin xoá entry ⇒ resolve trở lại bình thường.
**Error:** diff rỗng ⇒ `no_change`, không ghi; áp dụng thất bại giữa đường ⇒ `status=rolled_back`, `digest` của `LoadReport` trước = sau, bản cũ vẫn hiệu lực; gỡ `builtin` ⇒ `builtin_read_only`, không ghi; gỡ bản đang bị pin ⇒ từ chối `pinned` cho tới khi unpin.

## Acceptance Criteria

- AC-6 (Must): Given `skill_id=SK-9` tồn tại ở cả cấp `workspace` và `project`, when operator mở danh sách skill, then danh sách có đúng một dòng `SK-9` với `effective_level=project`, `source_path` và `sha256` của bản project, và `shadowed_sources` chứa bản workspace (cấp, đường dẫn, `sha256`); các giá trị này lấy từ `LoadReport.loaded`/`overrides` của F-049, không tính lại theo cách khác. (nguồn: "hiển thị nguồn hiệu lực/shadowed" — `module-brief.md` §Purpose)
- AC-7 (Must): Given bản đang hiệu lực là `1.2` và operator trỏ tới package `1.3`, when yêu cầu nâng cấp, then hệ thống trả một diff trước khi ghi bất cứ thứ gì — file thêm/xoá/đổi kèm `sha256` hai phía, và field manifest đổi (tối thiểu `version`, `token_budget`, `requires.mcp`, `when`) — và cây đích giữ nguyên từng byte cho tới khi operator xác nhận. (nguồn: "upgrade có diff" — `module-brief.md` §Purpose)
- AC-8 (Must, unhappy — rollback): Given operator xác nhận nâng cấp và bước ghi đích thất bại (IO, `schema_invalid`, `checksum_mismatch`), when lần nâng cấp kết thúc, then bản `1.2` vẫn là bản hiệu lực — `digest` của `LoadReport` trước và sau bằng nhau —, báo cáo `status=rolled_back` kèm `reason_code`, staging dir không còn, và đúng một audit row `deny`. (nguồn: "rollback" — `module-brief.md` §Purpose)
- AC-9 (Must): Given operator ghim `SK-9` vào `version=1.2`, when một package `1.3` được import hoặc nâng cấp ở bất kỳ cấp nào, then `SK-9` vẫn nạp bản `1.2` (`effective_level`/`version` không đổi), bản `1.3` được báo là `pinned` với `reason_code` `pinned` và không thành hiệu lực; sau khi unpin, lần nạp kế tiếp lấy bản mới nhất theo thứ tự ba cấp của F-049. (nguồn: "upgrade có diff và pin" — `module-brief.md` §Purpose)
- AC-10 (Must): Given `SK-9` có bản `project` và bản `workspace`, when operator gỡ bản `project`, then thư mục bản project bị xoá, `SK-9` chuyển sang `effective_level=workspace` với `sha256` của bản workspace, đúng một audit row `uninstall`; gỡ một skill `builtin` ⇒ từ chối `builtin_read_only` và không ghi gì. (nguồn: "registry with shadow/uninstall/upgrade rollback" — `TRI-1796972100667-a371.request_summary`)
- AC-11 (Must): Given cùng một cây skill và cùng tập pin, when danh sách được dựng lại hai lần, then hai kết quả giống nhau từng byte (thứ tự dòng xác định theo `skill_id`) và mỗi dòng có đủ `skill_id`, `version`, `effective_level`, `source_path`, `sha256`, `pinned`; một skill không nạp được vẫn xuất hiện như dòng riêng với `reason_code` từ `LoadReport.rejected`. (nguồn: "hiển thị nguồn hiệu lực/shadowed" + "kèm lý do khi không chọn" — `module-brief.md` §Purpose)

## In Scope

- Read model danh sách skill: nguồn hiệu lực, `shadowed_sources`, cờ `pinned`, dòng `rejected` kèm lý do; dựng từ `LoadReport` của F-049 + `skills.pins`.
- Diff trước khi nâng cấp (file + field manifest) và áp dụng nâng cấp có rollback.
- Pin/unpin theo `skill_id` và `version`, lưu trong setting `skills.pins` (type `object`, scope `workspace`/`project`, khai trong `DEFAULT_SETTING_KEYS` của M-015) — không thêm bảng, không migration.
- Uninstall ở cấp `workspace`/`project`; `builtin` chỉ đọc.
- Audit: `upgrade`, `uninstall`, `pin`, `unpin` — mỗi thao tác một row qua F-051.
- Nội dung mục Kỹ năng trong Settings (danh sách, panel chi tiết, diff viewer, control pin/uninstall), dùng lại primitive và shell sẵn có.

## Out of Scope

- **Biên với M-014 F-049:** F-049 đã sở hữu thứ tự nạp `builtin < workspace < project`, resolve winner theo `skill_id`, `Override` và audit `override`. F-068 **đọc** ba thứ đó và chỉ thêm lớp quản trị (hiển thị, pin, diff, uninstall); không viết lại resolve, không đổi luật "cấp cao thắng", không thêm nguồn nạp thứ tư. Pin là một bộ lọc trên kết quả resolve, không phải một cấp mới.
- **Biên với M-020 F-072:** F-072 sở hữu shell Configuration Center (popup, điều hướng 5 mục, render key từ `/settings/schema`, primitive `Field`/`Table`/`Dialog`/`Switch`, trạng thái loading/empty/error, a11y toàn cục). F-068 sở hữu nội dung mục Kỹ năng; nơi primitive chưa có (ví dụ diff viewer) F-068 dựng trong `src/components/skills/**` và F-072 sau đó thay bằng primitive chung, không hai bản song song.
- Import/validate/checksum/size cap (F-067); điều kiện chọn skill lúc chạy `when`/`requires.mcp`/`token_budget` (F-069).
- Version range/semver solver, downgrade tự động, nhiều version song song của cùng `skill_id`.
- Marketplace, cài qua mạng, ký số.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator | writer | Pin/unpin, nâng cấp, gỡ ở `workspace`/`project`; đọc diff và `shadowed_sources`. |
| Skill management service | writer | Ghi/xoá trong `<level>/skills/` qua giao dịch F-067, ghi `skills.pins` qua settings store (M-015), ghi audit F-051. |
| Extension loader / registry (F-049) | reader-only input | Nguồn `loaded`/`overrides`/`rejected`; F-068 không tự resolve. |
| Settings store (M-015 F-054/F-055) | writer | Nơi duy nhất giữ `skills.pins` theo ladder `global < workspace < project`. |
| `builtin` skills (shipped) | read-only | Không gỡ, không nâng cấp, không pin đè; nếu bị che thì hiện trong `shadowed_sources`. |
| QA | reader | Đọc danh sách, diff, audit row. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `SkillView` | `skill_id`, `version`, `effective_level`, `source_path`, `sha256`, `size_bytes`, `pinned: bool`, `shadowed_sources: list[{level, path, sha256, version}]`. |
| `SkillListReadModel` | `skills: SkillView[]` (sắp theo `skill_id`), `rejected: list[{level, path, reason_code}]`, `digest` của `LoadReport`. |
| `UpgradeDiff` | `skill_id`, `from_version`, `to_version`, `files: list[{rel_path, change ∈ added\|removed\|changed, sha_before, sha_after}]`, `manifest_changes: list[{field, before, after}]`. |
| `UpgradeReport` | `status ∈ {applied, no_change, rolled_back, refused}`, `reason_code`, `skill_id`, `from_version`, `to_version`, `sha256`. |
| `SkillPin` | `skill_id`, `version`, `scope`, `updated_at`; một entry trong `skills.pins`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F068-1 | Nguồn hiệu lực là dữ kiện **đọc** từ `LoadReport` của F-049; F-068 không tính lại winner và không đổi luật "cấp cao thắng" (builtin < workspace < project). | display | AC-F049-3; "extend that seam, not duplicate it" |
| BR-F068-2 | Pin thắng mọi lần nạp: `skill_id` có pin ⇒ chỉ `version` khớp pin được hiệu lực; bản khác bị báo `pinned` và không bị xoá khỏi đĩa. Pin nằm trong settings ladder (`skills.pins`), không phải cấp nạp thứ tư. | version | "upgrade có diff và pin"; MODULE_PLAN §1.2 |
| BR-F068-3 | Không ghi trước khi hiện diff: nâng cấp chỉ chạy sau khi operator xác nhận một `UpgradeDiff` dựng từ hai bản trên đĩa. | upgrade | "upgrade có diff" |
| BR-F068-4 | Mọi thao tác ghi dùng giao dịch staging + đổi tên + rollback như F-067; lỗi giữa đường để bản cũ hiệu lực y nguyên và đúng một audit row. | upgrade/uninstall | "rollback" |
| BR-F068-5 | `builtin` chỉ đọc: không gỡ, nâng cấp hay xoá; thao tác nhắm vào `builtin` bị từ chối trước khi chạm đĩa. | manage | "display of effective source and shadowed variants" (biên: `builtin` là nguồn gốc, không phải bản cài) |
| BR-F068-6 | Danh sách tất định: cùng cây + cùng pin ⇒ cùng bytes, sắp theo `skill_id`; skill bị loại ở biên nạp vẫn hiện kèm `reason_code` để operator không thấy "skill biến mất". | display | AC-F049-4; "kèm lý do khi không chọn" |

## Testing Strategy

Neo kiểm thử đề xuất cho design/QA (chưa tồn tại): `services/agent-orchestrator/tests/test/test_skill_manage.py` (pytest) cho read model, pin, diff, rollback, uninstall; `apps/desktop-ui/tests/skill_packages.test.ts` (bun) cho phần render mục Kỹ năng: danh sách thể hiện `effective_level` + `shadowed_sources`, diff viewer chặn nút áp dụng tới khi có `UpgradeDiff`, trạng thái `pinned`. Ca bắt buộc: same-tree determinism (so bytes hai lần), pin chặn upgrade, uninstall ở cấp project lộ bản workspace, gỡ `builtin` bị từ chối, rollback giữ `digest`.
