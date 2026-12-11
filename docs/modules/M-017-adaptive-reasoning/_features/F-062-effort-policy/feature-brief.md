---
id: F-062
name: Effort Policy
slug: effort-policy
module-id: M-017
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:55Z
last-updated: 2026-12-11T03:25:41Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/reasoning_settings.py
  - services/agent-orchestrator/app/agents/complexity.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/app/api/server.py
  - apps/desktop-ui/src/components/settings/ReasoningStatus.tsx
  - apps/desktop-ui/src/components/settings/SettingsDialog.tsx
  - services/agent-orchestrator/tests/test/test_reasoning_policy.py
  - apps/desktop-ui/tests/reasoning_settings.test.ts
  - apps/desktop-ui/tests/reasoning_status.test.ts
---
# Feature: Effort Policy

## Description

Lớp chính sách đặt lên level thô của F-061: (1) tập effort đóng `minimal | low | medium | high`, không mức thứ năm; (2) một **override tường minh** — giá trị của key có kiểu `reasoning.override` trên settings store M-015, theo phạm vi `global < workspace < project` — thắng quyết định tự động, và override thắng auto chứ không phải một mode người dùng chọn; (3) escalation khi retry tối đa **một bậc** so với attempt đầu và không bao giờ hạ mức giữa task; (4) Settings chỉ hiển thị **một dòng thông tin** đọc-được (không select/radio/toggle), theo ADR-016 §3. Feature này cũng đăng ký key `reasoning.*` vào registry M-015 theo mẫu module-key, cộng vào `MODEL_SETTING_KEYS + MCP_SETTING_KEYS` — không revert key nào của M-016/M-018.

## Business Intent

Người dùng không phải chọn mức suy nghĩ (ADR-016 §3), nhưng hệ thống vẫn cần một cửa tường minh cho ca vận hành/kiểm thử đòi pin mức — và cửa đó phải thắng auto một cách tất định, kiểm chứng được, có nguồn gốc rõ (scope nào đang thắng). Đồng thời chặn hai rủi ro chi phí: leo thang nhiều bậc khi retry và trần token không kiểm soát. Mọi quyết định phải giải thích được bằng nguồn cấu hình (`reason` + `override_scope`), nên người dùng thấy "vì sao step này chạy sâu" mà không phải hiểu khái niệm nội bộ.

## Flow Summary

Một step cần mức effort → `AgentRuntime` hỏi F-061 level thô → F-062 resolve `reasoning.override` theo ladder `project > workspace > global` (`SettingsStore.resolve/explain`, ADR-015 §3): có giá trị hợp lệ ở scope cao nhất → level = giá trị đó, `reason = override_project|override_workspace|override_global`, retry không đổi level. Không có override → level = level thô của attempt, nhưng clamp vào `[level(attempt 1), level(attempt 1) + 1]`; nếu attempt > 1 và level tăng so với attempt 1 thì `reason = retry_escalation`, ngược lại `auto_complexity`. Kết quả đi tiếp sang F-063. UI: dòng "Mức suy nghĩ" trong Settings đọc đúng trạng thái đó (mặc định câu tự-động, có override thì nêu mức + scope), không có control ghi.

## Acceptance Criteria

- F-062-AC-1 (Must): Given `PUT /settings/reasoning.override` với giá trị ngoài `minimal|low|medium|high`, when ghi, then 422 `invalid_effort_value`, 0 row trong `app_settings`, 0 row audit, và quyết định kế tiếp vẫn dùng giá trị hiệu lực trước đó (không rơi về auto, không ghi một phần). [derived: ADR-016 §2 định nghĩa đúng bốn mức; BR-061-2]
- F-062-AC-2 (Must): Given override phạm vi project `reasoning.override = "high"` trong khi step tự chấm ra `minimal` (retry_count 0..3), when step chạy, then level = `high`, effort = `high`, `reason = override_project`, và mọi attempt retry giữ nguyên `high`. [nguồn: "override thắng auto" — seed §D F-063]
- F-062-AC-3 (Must): Given override đặt ở cả ba phạm vi, when resolve, then project thắng workspace thắng global và `reason` nêu đúng scope thắng; `DELETE` giá trị project → giá trị workspace có hiệu lực; xoá cả ba → `reason = auto_complexity` và read model không còn override; `GET /settings/explain/reasoning.override` nêu đúng tầng đang thắng. [derived: ADR-015 §3 "global < workspace < project; xoá override trả giá trị kế thừa"]
- F-062-AC-4 (Must): Given step có attempt 1 ra `minimal` (score < 15), when attempt 2 có `retry_count = 1` (score +15 → `low`) và attempt 3 có `retry_count = 3` (score +30 → `medium`), then attempt 2 lên tối đa `low`, attempt 3 vẫn `low` với `reason = retry_escalation`, và không attempt nào thấp hơn attempt trước đó. [nguồn: "escalate ≤ 1" — seed §D F-063; ADR-016 §4 "không hạ mức giữa task"]
- F-062-AC-5 (Must): Given mở Settings khi không có override và khi có override project, when xem dòng "Mức suy nghĩ", then trường hợp đầu hiện "Tự động theo độ phức tạp của task giao cho agent — không cần cấu hình.", trường hợp sau nêu mức + phạm vi đang thắng; và không tồn tại select/radio/toggle/number cho reasoning trong dialog lẫn trong `/settings/schema` (không có key `reasoning.mode`). [nguồn: "không có mode người dùng; hệ thống luôn tự chọn" — seed §D F-062; ADR-016 §3]
- F-062-AC-6 (Must): Given `create_app(settings_keys=MODEL_SETTING_KEYS + MCP_SETTING_KEYS + REASONING_SETTING_KEYS)`, when gọi `GET /settings/schema`, then thấy `reasoning.override` (enum, scope global/workspace/project) **cùng** `models.providers`, `models.bindings`, `mcp.policies`, `mcp.connections` — không key nào bị mất, `DEFAULT_SETTING_KEYS` vẫn là `()`; và một `create_app()` mặc định không có key reasoning vẫn boot được và cho `reason = auto_complexity`, không ném `UnknownSettingKey`. [derived: M-018 đã release key MCP; `app/api/server.py:452`; gotcha guard `keys_registered`]

## In Scope

- Resolve `reasoning.override` theo ladder M-015 (`SCHEMA_VERSION` = 6, không bảng mới, không `migrations.py`), kèm `explain` cho nguồn thắng.
- Quy tắc precedence (override > auto) và escalation ≤ 1 bậc, không hạ mức giữa task; hàm chính sách thuần trên `(level_thô, attempt, retry_count, override)`.
- Đăng ký `REASONING_SETTING_KEYS` theo mẫu module-key và compose vào `create_app` (`MODEL + MCP + REASONING`).
- Một dòng đọc-được "Mức suy nghĩ" trong `apps/desktop-ui/src/components/settings/SettingsDialog.tsx` (tab hiện có), trên primitives F-070.

## Out of Scope

- Chấm điểm tín hiệu (F-061) và payload/trần token/trail/preview (F-063).
- Mọi control ghi mức trong UI: không mode `auto/fixed/off`, không select mức (ADR-016 §3, seed §D F-062) — đường ghi duy nhất là settings API của M-015.
- Section "Reasoning" đầy đủ của Configuration Center (`/settings/schema` → 5 mục) thuộc M-020/F-072: M-017 chỉ cấp read model + dòng thông tin hiện có; F-072 không được lặp lại control ghi.
- Keyring/secret (M-015), provider record (M-016), kill switch (F-063), sửa `apps/desktop-ui/tests/app_shell.test.ts`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Người dùng cục bộ (Q-04) | read | Thấy dòng "Mức suy nghĩ"; không có control ghi mức nào trong dialog |
| Operator (HTTP + Bearer TM-1) | write | Ghi/xoá `reasoning.override` qua `PUT/DELETE /settings/{key}` của M-015, có revision/ETag/audit |
| `AgentRuntime` (nội bộ) | read | Resolve override cho mỗi attempt; không cache qua lần đổi settings |

Không RBAC (Q-04): một người dùng cục bộ; mọi route settings đã nằm sau `_require_settings_token`.

## Entities

| Entity | Fields | Notes |
|---|---|---|
| `reasoning.override` (setting key) | type `enum`, enum `{minimal, low, medium, high}`, scopes `{global, workspace, project}`, không default, không `secret`, `restart_required: false` | Giá trị là **một chuỗi**, không phải object mode — không có `auto/fixed/off` |
| `EffortResolution` | `level`, `reason`, `override_scope` (`project|workspace|global|""`), `policy_version` | Giá trị dẫn xuất cho một attempt; đi vào trail của F-063 |
| `app_settings` / `app_settings_audit` | có sẵn của M-015 | M-017 chỉ dùng, không đổi schema |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-062-1 | Tập effort đóng `{minimal, low, medium, high}`; giá trị ngoài tập bị từ chối trước write, không persist, không audit. | F-062, F-063 | ADR-016 §2; BR-061-2 |
| BR-062-2 | Precedence: `override_project > override_workspace > override_global > auto_complexity`; override tường minh thắng auto và pin mức (retry không đổi). | F-062 | seed §D F-063 "override thắng auto"; ADR-015 §3 |
| BR-062-3 | Escalation ≤ 1 bậc: level attempt n ∈ `[level(attempt 1), level(attempt 1) + 1]`; không hạ mức; `reason = retry_escalation` khi và chỉ khi attempt > 1 và level > level(attempt 1). | F-062, F-063 | ADR-016 §4; seed §D F-063 |
| BR-062-4 | Không có mode người dùng: UI chỉ hiển thị một dòng thông tin đọc-được; không key mode, không control ghi mức trong app. | F-062 | ADR-016 §3; seed §D F-062 |
| BR-062-5 | Registry là hợp nhất: `MODEL_SETTING_KEYS + MCP_SETTING_KEYS + REASONING_SETTING_KEYS`; `DEFAULT_SETTING_KEYS` giữ `()`; read key reasoning phải chịu được trường hợp app không đăng ký key (boot mặc định). | F-062 | `app/api/server.py:452`; M-018 released |

## Testing Strategy

(populated by qa stage)
