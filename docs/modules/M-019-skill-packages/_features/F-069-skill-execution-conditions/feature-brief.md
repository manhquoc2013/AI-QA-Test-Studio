---
id: F-069
name: Execution Conditions
slug: skill-execution-conditions
module-id: M-019
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:49:15Z
last-updated: 2026-12-11T09:36:29Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/skills/selection.py
  - services/agent-orchestrator/app/extensions/skills/registry.py
  - services/agent-orchestrator/app/extensions/manifest.py
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/tests/test/acceptance/test_f069_skill_selection_runtime.py
  - apps/desktop-ui/src/components/skills/reasonLabels.ts
---
# Feature: Execution Conditions

## Description

F-069 quyết định, ở mỗi bước chạy của agent, **skill nào được nạp vào lời gọi model** và **vì sao mọi skill còn lại không được chọn**. Nó mở rộng cổng hiện có của M-014 F-049 (`SkillRegistry.prepare`: `requires.mcp` → `token_budget`, từ chối theo tập lý do đóng) thêm một điều kiện thứ ba — `when` khai trong manifest (`intent`, `step`, `tag`… so với ngữ cảnh lượt chạy) — và biến kết quả từ "ném `SkillUnavailable` cho bước hỏng" thành một `SelectionOutcome` liệt kê **mọi** skill ứng viên với trạng thái `selected` hoặc `rejected` + `reason_code`. Cổng không gọi model, không mở socket: nó là hàm thuần nhận manifests, trạng thái MCP quan sát được, ngữ cảnh lượt chạy và phần token sắp tiêu.

## Business Intent

Skill tự khai mình dùng khi nào là điều kiện để agent không phải nhồi mọi skill vào mọi prompt: mỗi skill thừa là token thật, và mỗi lần "skill im lặng không chạy" mà không ai biết vì sao là một lỗi không thể điều tra. F-069 làm hai việc cùng lúc — chặn đúng (chỉ nạp skill thoả `when`, đủ MCP, vừa ngân sách) và giải thích đúng (mỗi ứng viên có một lý do thuộc tập đóng). Nhờ vậy operator đọc được lý do ngay trên dòng skill, QA khẳng định được hành vi mà không đọc log tự do, và chi phí token của một lượt chạy trở nên dự đoán được.

## Flow Summary

**Main:** runtime chuẩn bị bước → gom ứng viên (skill id được yêu cầu rõ + skill khai `when` có thể khớp) → với từng ứng viên chạy cổng theo thứ tự `when` → `requires.mcp` → `token_budget` → ghi `SelectionOutcome` (mỗi ứng viên đúng một dòng: `selected` hoặc `rejected` + `reason_code`) → cộng `charge` của các skill được chọn vào bước → gọi model → ghi trace bước kèm skill id + lý do loại.
**Alternate:** skill không khai `when` ⇒ luôn eligible (giữ nguyên hành vi F-049); không ứng viên nào thoả ⇒ bước chạy với tập skill rỗng, `SelectionOutcome.selected = []`, runtime không lỗi.
**Error:** `token_budget` vượt ⇒ skill bị loại (không phải bước hỏng); MCP không healthy ⇒ loại kèm tên server; `skill_id` yêu cầu rõ nhưng registry không biết ⇒ loại `unknown_skill`; không ngoại lệ nào thoát ra runtime.

## Acceptance Criteria

- AC-12 (Must): Given skill `SK-3` khai `when: {intent: ["generate_tests"], step: ["analyze"]}`, when ngữ cảnh lượt chạy không khớp (`intent=triage`) và mọi điều kiện khác đều thoả, then `SK-3` không được nạp, `SelectionOutcome` ghi `rejected` với `reason_code=when_not_matched` và tên điều kiện không khớp, số token của bước không tăng; khi ngữ cảnh khớp, then `SK-3` được chọn và `charge` của nó cộng vào bước. (nguồn: "chỉ chọn skill khi điều kiện when/requires.mcp/token_budget thoả" — `module-brief.md` §Purpose)
- AC-13 (Must): Given skill `SK-4` khai `requires.mcp: ["qa-runner-mcp"]` và server đó không healthy, when bước chạy, then `SK-4` bị loại với `reason_code=mcp_not_healthy` kèm tên server, **không** lời gọi model nào xảy ra và `tokens_charged=0`; hành vi hiện có của F-049 (AC-F049-2) không đổi. (nguồn: "requires.mcp" — `module-brief.md` §Purpose; hợp đồng giữ nguyên: `app/extensions/skills/registry.py`)
- AC-14 (Must, boundary — token_budget): Given `remaining_budget=100`, skill `SK-5` có `token_budget=40` và `charge` của bước là `70`, when chuẩn bị bước, then `SK-5` bị loại `budget_exceeded` và không có lời gọi model; khi `charge` **bằng đúng** ngân sách còn lại hoặc bằng đúng `token_budget` của skill, then skill vẫn được chọn (biên `>`, không phải `>=`). (nguồn: "token_budget" — `module-brief.md` §Purpose; biên: AC-F049-5)
- AC-15 (Must, unhappy — enumerative reason): Given một bước có 4 ứng viên (`SK-1` thoả, `SK-2` sai `when`, `SK-3` thiếu MCP, `SK-4` vượt ngân sách) và một `skill_id` không tồn tại `SK-999` được yêu cầu rõ, when chuẩn bị bước, then `SelectionOutcome` có đúng 5 dòng — `SK-1 selected`, và bốn dòng còn lại `rejected` với `when_not_matched`, `mcp_not_healthy`, `budget_exceeded`, `unknown_skill` tương ứng —, mỗi `skill_id` xuất hiện đúng một lần, và `reason_code` thuộc tập đóng `{when_not_matched, mcp_not_healthy, budget_exceeded, unknown_skill}`. (nguồn: "kèm lý do khi không chọn" — `module-brief.md` §Purpose)
- AC-16 (Must): Given một skill vừa sai `when` vừa thiếu MCP vừa vượt ngân sách, when bị loại, then `SelectionOutcome` báo **đúng một** `reason_code` là `when_not_matched` — thứ tự cổng là `when` → `requires.mcp` → `token_budget`, và cổng `requires.mcp` vẫn đứng trước `token_budget` như F-049 đã đóng băng. (nguồn: "chỉ chọn skill khi điều kiện when/requires.mcp/token_budget thoả" — `module-brief.md` §Purpose; thứ tự hai cổng cũ: `registry.py` docstring "Gate order is frozen")
- AC-17 (Must): Given một lượt chạy nhiều bước, when lượt kết thúc, then mỗi bước có một bản ghi trace chứa danh sách `skill_id` được chọn, danh sách `rejected[{skill_id, reason_code}]` và `tokens_charged` của bước, đọc lại được qua API trace mà không cần log; bước có `SelectionOutcome.selected = []` vẫn chạy bình thường và trace ghi rõ lý do từng ứng viên. (nguồn: "the skill selection the agent runtime performs per step" — `TRI-1796972100667-a371.entry_point`; "kèm lý do khi không chọn")

## In Scope

- Mở rộng `SkillRegistry` (F-049) thêm điều kiện `when` và kiểu trả `SelectionOutcome`; **giữ nguyên** `requires.mcp` → `token_budget`, tập lý do cũ và biên `>`.
- Tập lý do đóng: `when_not_matched`, `mcp_not_healthy`, `budget_exceeded`, `unknown_skill`.
- Ngữ cảnh lượt chạy dùng để so `when`: `intent`, `step`, `tags` (do runtime truyền vào; F-069 không tự suy intent).
- Ghi selection outcome vào trace của bước trong `AgentRuntime`; đọc lại qua API trace hiện có/được thiết kế ở stage design.
- Hiển thị lý do loại trong mục Kỹ năng (Settings > Kỹ năng) và ở panel trace: `skill_id` + `reason_code` tiếng người đọc.

## Out of Scope

- **Biên với M-014 F-049:** F-049 đã sở hữu `prepare(skill_ids, mcp_states, charge, remaining_budget)`, thứ tự cổng `requires.mcp` → `token_budget`, tập lý do `mcp_not_healthy`/`budget_exceeded`/`unknown_skill` và alias `app.extensions.skill_registry`. F-069 **mở rộng đúng chỗ đó** (thêm `when` phía trước, thêm outcome), không tạo registry thứ hai, không đổi tên hằng số cũ, không đổi ngữ nghĩa `SkillUnavailable` cho các ca đã có.
- **Biên với M-020 F-072:** F-072 sở hữu shell Configuration Center và panel trace/UX shell; F-069 chỉ cung cấp dữ liệu (`SelectionOutcome` trong trace) và nhãn lý do — không dựng layout, không định nghĩa lại điều hướng.
- Suy luận `intent` bằng model (adaptive reasoning là M-017); F-069 chỉ so khớp ngữ cảnh được truyền vào.
- Chọn skill theo thứ hạng/xác suất, xếp hạng nhiều skill cùng thoả (mọi skill thoả `when` đều được nạp, theo thứ tự `skill_id`).
- Marketplace, cài/upgrade/pin (F-067/F-068), vòng đời MCP server (M-018).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Agent runtime (M-009) | caller | Truyền `skill_ids`, ngữ cảnh lượt chạy, `charge`, ngân sách còn lại; nhận `SelectionOutcome`; không tự quyết định chọn. |
| Skill gate (F-049 + F-069) | reader/pure | Hàm thuần: không import `AgentRuntime`, không gọi model, không mở socket. |
| MCP connection registry (M-018) | reader-only input | Cung cấp trạng thái healthy/unhealthy theo tên server; F-069 không khởi động/không sửa. |
| Operator | reader | Đọc lý do chọn/loại trong Settings và trace. |
| QA | reader | Khẳng định ma trận lý do và biên ngân sách. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `WhenCondition` | Điều kiện khai trong manifest: `intent: string[]`, `step: string[]`, `tags: string[]` (đều tuỳ chọn; vắng `when` ⇒ luôn eligible). |
| `RunContext` | `intent`, `step`, `tags` của bước đang chạy, do runtime truyền vào. |
| `SelectionOutcome` | `selected: [{skill_id, charge}]`, `rejected: [{skill_id, reason_code, detail}]`, `charge` tổng, `remaining_budget`, `budget`. |
| `RejectionReason` (tập đóng) | `when_not_matched`, `mcp_not_healthy`, `budget_exceeded`, `unknown_skill`. |
| `StepSelectionTrace` | `step_key`, `selected[]`, `rejected[]`, `tokens_charged`; một bản ghi mỗi bước. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F069-1 | Thứ tự cổng: `when` → `requires.mcp` → `token_budget`; dừng ở lý do đầu tiên không thoả nên mỗi ứng viên chỉ có một `reason_code`. | selection | "chỉ chọn skill khi điều kiện when/requires.mcp/token_budget thoả"; thứ tự hai cổng cũ đóng băng ở `registry.py` |
| BR-F069-2 | Cổng là hàm thuần, chạy **trước** lời gọi model: bị loại vì bất kỳ lý do nào ⇒ 0 token, 0 lời gọi model. | selection | AC-F049-1/AC-F049-2 |
| BR-F069-3 | Mọi ứng viên xuất hiện đúng một lần trong `SelectionOutcome`; không có "im lặng bỏ qua". | selection | "kèm lý do khi không chọn" |
| BR-F069-4 | Không khai `when` ⇒ eligible; khai `when` rỗng (`{}` hoặc mọi list rỗng) ⇒ không khớp gì ⇒ `when_not_matched` (khai rõ là khai có ý). | selection | "when/requires.mcp/token_budget thoả" |
| BR-F069-5 | Ngân sách áp hai lớp: `token_budget` của từng skill và ngân sách còn lại của lượt chạy; biên `>` nên bằng đúng vẫn chạy; không có lời gọi model nào vượt ngân sách. | budget | AC-F049-5; "token_budget" |
| BR-F069-6 | Tập skill được chọn sắp theo `skill_id` để prompt và trace tất định giữa hai lần chạy cùng ngữ cảnh. | selection | "the skill selection the agent runtime performs per step" |

## Testing Strategy

Neo kiểm thử đề xuất cho design/QA (chưa tồn tại): `services/agent-orchestrator/tests/test/test_skill_selection.py` (pytest), đặt cạnh `tests/test/test_ext_skill_registry.py` đã có. Ca bắt buộc: ma trận 4 lý do (AC-15); biên `charge = budget` và `charge = budget + 1`; biên `token_budget` của skill; thứ tự cổng với skill vi phạm nhiều điều kiện (AC-16); `when` vắng ⇒ chọn; `when={}` ⇒ loại; bước có `selected=[]` vẫn chạy và trace đủ dòng; chạy lại cùng ngữ cảnh cho kết quả và thứ tự giống nhau. Không gọi model thật — dùng `ScriptedLLM` như test hiện có.
