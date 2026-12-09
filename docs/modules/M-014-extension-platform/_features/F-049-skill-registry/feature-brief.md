---
id: F-049
name: Skill Registry
slug: skill-registry
module-id: M-014
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:45Z
last-updated: 2026-12-09T12:53:35Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/extensions/manifest.py
  - services/agent-orchestrator/app/extensions/loader.py
  - services/agent-orchestrator/app/extensions/skills/__init__.py
  - services/agent-orchestrator/app/extensions/skills/registry.py
  - services/agent-orchestrator/app/extensions/skill_registry.py
  - services/agent-orchestrator/app/extensions/builtin/skills/evidence-first.json
  - services/agent-orchestrator/tests/test/test_ext_manifest.py
  - services/agent-orchestrator/tests/test/test_ext_loader.py
  - services/agent-orchestrator/tests/test/test_ext_skill_registry.py
---
# Feature: Skill Registry

## Description

F-049 đăng ký skill khai báo trong `.qa/extensions/<level>/skills/` theo cùng thứ tự nạp builtin < workspace < project. Mỗi skill manifest gồm `skill_id`, `version`, `description`, `system` prompt, `token_budget` và danh sách `requires.mcp`; registry resolve thành một tập skill đã hợp nhất, cùng `skill_id` thì cấp cao hơn thắng và lần ghi đè có audit. Điểm khác biệt so với rule: skill chạy qua `AgentRuntime.run_step`, nên hai ràng buộc của runtime được áp trước khi gọi LLM — ngân sách token (`token_budget` của skill không được vượt ngân sách còn lại, vượt thì step `FAILED` với lý do `budget_exceeded` và không có lời gọi model nào) và kiểm tra phụ thuộc `requires.mcp` đối chiếu trạng thái server của MCP registry (F-050). Skill thiếu server phụ thuộc bị từ chối trước khi tiêu token; manifest sai schema bị loại ở biên nạp như F-048.

## Business Intent

Cho phép đóng gói quy trình agent (prompt + ngân sách + phụ thuộc công cụ) thành đơn vị tái sử dụng theo dự án, thay vì nhúng prompt vào mã lõi. Hai ràng buộc token và `requires.mcp` biến "skill" từ một chuỗi prompt thành một hợp đồng chạy được: chi phí model có trần đo được, và skill không thể chạy khi công cụ nó cần không tồn tại — tránh lượt chạy thất bại giữa đường sau khi đã đốt token.

## Flow Summary

Quét manifest skill ba cấp → validate schema (thiếu `skill_id`/`token_budget`/`requires.mcp` ⇒ `rejected`, không đăng ký) → resolve theo `skill_id` với ghi đè cấp cao + audit → khi caller yêu cầu chạy một skill: kiểm `requires.mcp` với trạng thái registry của F-050, thiếu server ⇒ trả lỗi `requires_mcp_missing` và dừng trước khi gọi LLM → đủ phụ thuộc thì dựng system/user prompt của skill và gọi `AgentRuntime.run_step` với `token_budget` của skill làm trần → runtime mask prompt, ước lượng charge, vượt ngân sách ⇒ `StepFailed("budget_exceeded")`, ngược lại gọi model, validate schema và trả kết quả → registry ghi audit lần chạy (skill nào, cấp nào, token đã tiêu).

## Acceptance Criteria

- AC-F049-1 (Must): Given skill `S-1` khai `token_budget=N`, when một lần chạy có charge ước lượng (`system` + `user` đã mask + `max_tokens`) làm tổng vượt `N`, then không có lời gọi LLM nào được phát, step kết thúc `FAILED` với lý do `budget_exceeded`, và `tokens_used` không vượt `N`. (nguồn: "skill respects token_budget and checks requires.mcp")
- AC-F049-2 (Must): Given skill `S-2` khai `requires.mcp=[qa-runner-mcp]` và server đó chưa đăng ký/đang `failed` trong MCP registry, when yêu cầu chạy `S-2`, then lần chạy bị từ chối với lý do nêu đúng tên server thiếu, 0 token bị tiêu và 0 lời gọi LLM; khi server ở trạng thái healthy thì cùng skill chạy bình thường. (nguồn: "skill respects token_budget and checks requires.mcp")
- AC-F049-3 (Must): Given `skill_id=S-9` khai ở cả workspace và project, when resolve registry, then tập skill có đúng một `S-9` mang nội dung cấp project, bản workspace được ghi nhận là `shadowed` và có đúng một audit row cho lần ghi đè; resolve hai lần trên cùng cây cho kết quả giống nhau từng byte. [derived: điều kiện nghiệm thu chỉ nói token_budget + requires.mcp; thứ tự nạp là luật cấp module, áp cho mọi loại plugin]
- AC-F049-4 (Must, unhappy — malformed): Given một skill manifest thiếu trường bắt buộc hoặc sai kiểu (`token_budget` âm, `requires.mcp` không phải danh sách), when nạp registry, then skill đó vào `rejected` kèm lý do schema, không được đăng ký, các skill hợp lệ khác vẫn nạp và không exception nào thoát ra runtime. (nguồn: "a plugin with invalid schema is rejected BEFORE entering the pipeline (runtime never crashes)" — áp cho mọi loại plugin)
- AC-F049-5 (Must, boundary — exact budget): Given charge ước lượng bằng đúng `token_budget` còn lại, when chạy step, then step được phép gọi LLM và thành công, `tokens_used` bằng đúng ngân sách; khi charge lớn hơn đúng 1 token thì bị chặn — không có sai lệch biên. [derived: `app/agents/runtime.py:145` so sánh `>` nên biên bằng ngân sách phải chạy được; cần một AC khoá hành vi này để dev không đổi thành `>=`]

## In Scope

- Registry skill ba cấp, manifest schema skill (`skill_id`, `version`, `description`, `system`, `token_budget`, `requires.mcp`).
- Resolve/ghi đè theo `skill_id` + audit; danh sách `rejected`.
- Kiểm `requires.mcp` trước khi chạy, đối chiếu trạng thái MCP registry (F-050).
- Áp `token_budget` của skill như trần ngân sách của `AgentRuntime.run_step`; ánh xạ lỗi `budget_exceeded`.
- Ghi audit lần chạy skill: skill id, cấp hiệu lực, token đã tiêu.

## Out of Scope

- Định nghĩa engine rule và cổng chặn artifact (F-048).
- Khởi động/giám sát MCP server (F-050) — F-049 chỉ đọc trạng thái.
- Thực thi quyền fs/network và bảng audit (F-051).
- Sinh prompt/agent mới ngoài seam `AgentRuntime.run_step`; thay đổi `SecretMasker` hay logic retry của M-004.
- Thị trường skill từ xa, cài đặt qua mạng, ký số plugin.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Extension author | writer | Khai manifest skill dưới `.qa/extensions/<level>/skills/`. |
| Skill Registry (in-process) | writer | Resolve, đăng ký, ghi audit qua F-051; không được tự nới `token_budget`. |
| `AgentRuntime` (M-004) | caller | Nhận `system`/`user` + trần ngân sách đã resolve; giữ nguyên hook mask/budget/validate. |
| MCP Registry (F-050) | reader-only input | Nguồn trạng thái cho `requires.mcp`; F-049 không điều khiển vòng đời server. |
| Operator/QA | reader | Đọc registry, `rejected`, audit lần chạy. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `SkillManifest` | `skill_id`, `version`, `description`, `system` (prompt), `token_budget: int > 0`, `requires_mcp: list[str]`, `source` (cấp + path). |
| `SkillDefinition` | Manifest đã validate + `effective_level` + `shadowed_sources`. |
| `SkillRegistry` | `skills: dict[skill_id, SkillDefinition]`, `rejected`, `resolve(skill_id)`. |
| `SkillRunRequest` | `skill_id`, `user` input, `step_key`, `max_tokens` tuỳ chọn. |
| `SkillRunOutcome` | `status` (`SUCCEEDED`/`FAILED`), `reason` (`budget_exceeded`/`requires_mcp_missing`/`schema_invalid`), `tokens_charged`, `attempts`. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F049-1 | `token_budget` là trần cứng: vượt ngân sách còn lại ⇒ không gọi model, step `FAILED` với `budget_exceeded`; không có đường "chạy tiếp rồi tính sau". | budget | "skill respects token_budget"; `app/agents/runtime.py:145-149` |
| BR-F049-2 | `requires.mcp` được kiểm trước mọi lời gọi LLM; thiếu server ⇒ skill không chạy; trạng thái server lấy từ F-050, không tự suy đoán. | dependency | "checks requires.mcp" |
| BR-F049-3 | Thứ tự nạp builtin < workspace < project áp cho skill như rule: cùng `skill_id` cấp cao thắng và có audit. | resolve | module-brief; AC-F048-1 |
| BR-F049-4 | Skill chỉ mô tả prompt + ngân sách + phụ thuộc; registry không thực thi mã từ plugin và không bỏ qua hook mask/validate của `AgentRuntime`. | execution | D-05 (`MODULE_PLAN.md` §4); KB-006 |
| BR-F049-5 | Manifest sai schema bị loại ở biên nạp, không đăng ký một phần, không làm sập runtime. | load | "a plugin with invalid schema is rejected BEFORE entering the pipeline (runtime never crashes)" |

## Testing Strategy

(populated by qa stage)
