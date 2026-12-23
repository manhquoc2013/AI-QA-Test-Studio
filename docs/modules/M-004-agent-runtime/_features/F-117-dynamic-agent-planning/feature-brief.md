---
id: F-117
name: Dynamic Agent Planning (Orchestrator)
slug: dynamic-agent-planning
module-id: M-004
status: proposed
classification: local
priority: medium
created: 2026-12-22T09:01:59Z
last-updated: 2026-12-22T10:04:09Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/orchestrator.py
  - services/agent-orchestrator/tests/test/test_orchestrator_planning.py
---
# Feature: Dynamic Agent Planning (Orchestrator)

## Description

Orchestrator lập kế hoạch động trước khi tạo `TaskStep` DAG: từ intent/tài liệu đầu vào và một planner được tiêm (callable; bản LLM-backed chạy như một step qua `AgentRuntime.run_step`), Orchestrator sinh **plan** là danh sách mục tiêu con có thứ tự, kiểm tra tính hợp lệ rồi mới seed `task_steps` (`PENDING`, `step_index` 0..k-1 đúng thứ tự plan). Khi project memory (M-023) bật, plan được lưu thành một dòng `project_memories` theo `project_id` của run (kind `decision`, `source_kind="orchestrator_plan"`, `source_id=run_id`, đã qua `SecretMasker`) để batch/tiến trình sau `recall(...)` lại được và `resume(run_id)` không cần truyền lại plan; khi memory tắt (mặc định), plan chỉ sống trong tiến trình và đường `run(run_id, plan)` tường minh của F-028 giữ nguyên hành vi. Không thêm framework lập kế hoạch ngoài (`langgraph`/`metagpt`/`autogen` chỉ là tham khảo ý tưởng).

## Business Intent

Khắc phục điểm yếu của DAG tĩnh (report kiến trúc `:22`, `:69`): F-028 chỉ thực thi plan được trao, chưa có bước phân rã yêu cầu đặc thù thành các mục tiêu con, và `_plans` chỉ nằm trong bộ nhớ tiến trình nên context dễ sai lệch khi bị nén ở batch dài hoặc khi tiến trình khởi động lại. Lập kế hoạch động + lưu plan vào project memory giúp mỗi yêu cầu có lộ trình bước phù hợp, các batch sau giữ được context của plan, và resume xuyên tiến trình không phụ thuộc việc caller truyền lại plan.

## Flow Summary

1. Caller truyền `run_id`, `project_id`, văn bản intent/tài liệu và planner. 2. Orchestrator gọi planner đúng một lần (LLM-backed planner đi qua `AgentRuntime.run_step` với step key ổn định theo `run_id`, nên hook mask/budget F-012 và replay F-013 áp dụng) để nhận danh sách mục tiêu con có thứ tự (k ≥ 1, tên không rỗng sau trim). 3. Plan rỗng, tên rỗng hoặc planner ném lỗi → dừng trước khi seed: không có dòng `task_steps`, không phát event, không chạy action. 4. Plan hợp lệ → nếu `memory.enabled` bật, ghi một dòng `project_memories` theo `project_id` của run (best-effort: lỗi memory không chặn run). 5. `_ensure_run` rồi `_seed_steps` ghi k dòng `task_steps` `PENDING` tại `step_index` 0..k-1 đúng thứ tự plan (upsert không hạ state `DONE`/`CANCELLED`), phát `session.started` (`steps=k`) và chạy vòng `_execute` của F-028. 6. Batch/tiến trình sau đọc plan qua `recall(connection, project_id, query, settings=...)` hoặc gọi `resume(run_id)` không truyền plan → dựng lại step từ plan đã lưu và chạy tiếp tại step đầu tiên chưa `DONE`. Đường cũ `run(run_id, plan)` / `resume(run_id, plan)` / `cancel(run_id)` không đổi.

## Acceptance Criteria

- AC-25 (Must): Given một văn bản intent/tài liệu và planner trả danh sách `k ≥ 1` mục tiêu con có thứ tự với tên không rỗng, when Orchestrator chạy ở chế độ lập kế hoạch động cho `run_id` mới với `project_id`, then planner được gọi trước khi có bất kỳ dòng `task_steps` nào, và đúng `k` dòng `task_steps` được seed `PENDING` tại `step_index` `0..k-1` theo đúng thứ tự plan với `step_name` là tên mục tiêu con đã trim, tiếp theo là `session.started` hiện có (`steps=k`) và vòng `_execute` của F-028 trả `RunReport`. Source: report kiến trúc `:69` — "Orchestrator sinh **plan** (danh sách mục tiêu con từ intent/tài liệu) trước khi tạo `TaskStep` DAG"; phụ lục P9 `:43` — "plan động trước khi tạo `TaskStep` DAG"; `orchestrator.py:130-146` (`_seed_steps` tại `:107-112`).
- AC-26 (Must): Given planner trả plan rỗng, trả mục tiêu con có tên rỗng sau trim, hoặc ném lỗi (kể cả `StepFailed` của `AgentRuntime`), when run động bắt đầu, then không action nào được chạy, không dòng `task_steps` nào được ghi cho run, không event `session.started`/`test.progress`/`session.completed` nào được phát, và lỗi nổi lên caller (`ValueError` cho plan rỗng/tên rỗng, exception gốc cho planner crash). Source: report kiến trúc `:69` (plan đứng trước DAG — không có plan hợp lệ thì không có DAG); `orchestrator.py:140-145`, `:203-212`. [derived: nguồn không nói hợp đồng lỗi; phản chứng là run có `task_steps` không giải thích được]
- AC-27 (Must): Given `memory.enabled=true` và một plan hợp lệ, when Orchestrator seed run, then nó ghi đúng một dòng `project_memories` cho `project_id` của run (lấy từ dòng `execution_runs`, không bao giờ từ output planner/model) với kind thuộc `KINDS` của M-023 (`decision`), `source_kind="orchestrator_plan"`, `source_id=run_id`, nội dung liệt kê các mục tiêu con theo thứ tự (index + tên); nội dung lưu không chứa secret thô vì M-023 mask bằng `SecretMasker` trước khi fingerprint/lưu; ghi lại đúng plan đó không tạo dòng active thứ hai (dedupe của M-023). Given `memory.enabled=false` (mặc định), when run chạy, then run vẫn plan/seed/chạy y hệt và không dòng `project_memories` nào được ghi. Source: report kiến trúc `:69` — "plan được lưu vào project memory (M-023)"; phụ lục P9 `:43`; M-023 `app/memory/settings.py:16-37` (opt-in, default false), `app/memory/store.py:23-30` (`KINDS`), `:220-323` (mask trước fingerprint, dedupe active). [derived: kind/source_kind/source_id và hành vi khi memory tắt không có trong nguồn; mặc định lấy từ API M-023]
- AC-28 (Must): Given một run đã lưu plan dưới `project_id` của nó và một batch/tiến trình sau có cache plan trong tiến trình rỗng, when `resume(run_id)` được gọi không kèm đối số `plan`, then Orchestrator recall plan đã lưu cho `project_id` đó từ project memory, dựng lại đúng danh sách step có thứ tự và chạy tiếp tại step đầu tiên chưa `DONE`, không bao giờ chạy lại step `DONE` và không tạo dòng thứ hai cho mỗi `(run_id, step_index)`; một batch sau gọi `recall(connection, project_id, query, settings=...)` với văn bản mục tiêu con nhận được dòng plan đã lưu. Given memory tắt hoặc không có plan cho run, when `resume(run_id)` không truyền plan, then giữ `KeyError` như F-028. Source: report kiến trúc `:69` — "để các batch sau giữ context — khắc phục điểm yếu context bị nén ở batch dài"; `M-009/F-028` feature-brief `:57` (resume xuyên tiến trình phải truyền plan); `app/memory/recall.py:30-40`; `orchestrator.py:148-167`. [derived: nguồn nêu mục đích (batch sau giữ context) chứ không nêu cơ chế resume/recall; mặc định là resume đọc lại plan từ M-023]
- AC-29 (Must): Given caller hiện có gọi F-028 `run(run_id, plan, project_id=...)` với plan tường minh, `resume(run_id, plan)` hoặc `cancel(run_id)`, when chúng chạy, then không planner nào được gọi và mọi hợp đồng F-028 giữ nguyên (seed `PENDING`, bỏ qua `DONE`, event `session.started`/`test.progress`, trạng thái `RUNNING`/`DONE`/`FAILED`/`CANCELLED`, không đòi ghi memory), nên lập kế hoạch động là thay đổi cộng thêm. Source: phụ lục P9 `:43`, `:91` (F-117 chỉ mở rộng `orchestrator.py`, file tách biệt); `M-009/F-028` AC-1..AC-6; `orchestrator.py:130-182`.
- AC-30 (Must): Given một planner LLM-backed được truyền cho Orchestrator, when nó sinh plan, then nó gọi `AgentRuntime.run_step` với step key ổn định suy ra từ `run_id` để mọi prompt đi qua hook mask/budget pre-call của F-012 và một plan được gửi lại cho cùng `run_id` replay kết quả đã lưu mà không gọi model lần hai; và khi kiểm tra package `app/agents` cùng dependency của service, then không module `langgraph`, `metagpt` hay `autogen` nào được import hay khai báo, nên các framework ở nguồn chỉ là tham khảo. Source: report kiến trúc `:69` — "(tham khảo `langgraph`/`metagpt`)"; §13 Q-02 và AGENTS.md D-02 (không AutoGen); F-012/F-013. [derived: nguồn chỉ nhắc framework để tham khảo, không phải phụ thuộc; planner mặc định là callable hoặc step qua `AgentRuntime`]
- AC-31 (Must): Given `memory.enabled=true` nhưng lần ghi M-023 thất bại hoặc từ chối nội dung plan (ví dụ nội dung vượt `MAX_CONTENT_CHARS` = 16.000), when Orchestrator lưu plan, then run vẫn seed và chạy plan hợp lệ với đúng số step và thứ tự, trả `RunReport` của nó, và không để lại dòng memory active dở dang; lỗi memory không được biến một plan hợp lệ thành lỗi chết của run. Source: report kiến trúc `:69`; M-023 `app/memory/store.py:51` (`MAX_CONTENT_CHARS`), `:108-115` (từ chối nội dung vượt trần); memory là context liên batch, không phải plan thực thi. [derived: nguồn không nêu hành vi khi ghi memory lỗi; mặc định best-effort để memory opt-in không chặn luồng chạy]

## In Scope

- Điểm vào lập kế hoạch động trên `Orchestrator` trong `app/agents/orchestrator.py`: sinh plan (danh sách mục tiêu con có thứ tự) từ intent/tài liệu qua planner được tiêm trước khi seed `task_steps`.
- Validate plan (không rỗng, tên mục tiêu con không rỗng sau trim) trước mọi ghi DB / phát event.
- Lưu và đọc plan trong project memory (M-023) theo `project_id` của run, bật bởi `memory.enabled`; best-effort khi ghi lỗi.
- Dựng lại plan từ project memory khi `resume(run_id)` không truyền plan; giữ nguyên vòng thực thi F-028.
- Tương thích ngược với caller F-028 dùng plan tường minh.

## Out of Scope

- Tự re-plan giữa run hoặc sửa/thay mục tiêu con sau khi step đã bắt đầu (chỉ re-seed/replay plan hiện có; revision qua `supersedes` để feature sau).
- Tự sinh batch bù coverage / lập kế hoạch theo coverage gap — M-011/F-107 và M-035/F-114.
- Đăng ký role/prompt/profile (M-028/F-125) và model routing (M-034/F-112).
- Thay đổi M-023 memory store/schema, thêm `KINDS`, hoặc migration schema (`task_steps` + `project_memories` đã có ở schema v9); thay đổi hợp đồng F-028.
- Chất lượng/nội dung prompt của planner; thêm bất kỳ framework lập kế hoạch nào (`langgraph`/`metagpt`/`autogen`).
- UI hiển thị plan.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Caller / composition root (test-orchestrator, run controller) | operator | Truyền `run_id`, `project_id`, intent/tài liệu, planner; quyết định run/resume/cancel; run mới phải có `project_id` (F-028). |
| Orchestrator (in-process) | system | Chủ sở hữu duy nhất việc sinh/seed `task_steps` cho run và ghi dòng plan memory; phát session events. |
| Planner (callable; LLM-backed qua `AgentRuntime.run_step`) | system / untrusted output | Chỉ sinh sub-goal; output không được chọn hay ghi đè `project_id` và phải được validate trước khi dùng. |
| Project memory (M-023) | system | Lưu/recall dòng plan đã mask theo `project_id`; tôn trọng `memory.enabled`. |

## Entities

- `Plan` — danh sách `SubGoal` có thứ tự, `k ≥ 1`, sinh trước khi seed; giá trị trong tiến trình.
- `SubGoal` — `{name}` văn bản không rỗng sau trim; vị trí trong plan chính là `task_steps.step_index`.
- `task_steps` (bảng sẵn có của F-028/M-009) — `run_id`, `step_index`, `step_name`, `state` (`PENDING`/`RUNNING`/`DONE`/`FAILED`/`CANCELLED`), `attempt`.
- `project_memories` (bảng sẵn có của M-023) — `project_id`, `kind="decision"`, `content` (các sub-goal theo thứ tự), `source_kind="orchestrator_plan"`, `source_id=run_id`, `fingerprint` (dedupe), `status`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | Plan được sinh và validate xong mới ghi `task_steps`; plan rỗng/tên rỗng/planner crash ⇒ 0 dòng `task_steps`, 0 action, 0 event. | dynamic run | report `:69` |
| BR-2 | Một sub-goal → một dòng `task_steps`; `step_index` = vị trí trong plan; re-seed không hạ `DONE`/`CANCELLED` và không tạo dòng thứ hai cho `(run_id, step_index)`. | dynamic run, resume | report `:69`; F-028 |
| BR-3 | Dòng plan memory: `project_id` lấy từ `execution_runs` của run (không từ planner/model), `kind="decision"`, `source_kind="orchestrator_plan"`, `source_id=run_id`, mask bằng `SecretMasker` của M-023, dedupe theo fingerprint active. | memory write | report `:69`; `store.py:23-30, 220-323` |
| BR-4 | Project memory là opt-in (`memory.enabled`, mặc định false): tắt ⇒ không ghi, không recall, run vẫn chạy; lỗi ghi khi bật ⇒ best-effort, không chặn run. | memory write/recall | M-023 settings; derived |
| BR-5 | Đường F-028 `run/resume/cancel` với plan tường minh giữ nguyên hành vi: không gọi planner, không phụ thuộc memory. | all callers | F-028; phụ lục `:91` |
| BR-6 | Không thêm `langgraph`/`metagpt`/`autogen`; planner LLM chỉ chạy qua `AgentRuntime.run_step` (hook mask/budget/idempotency). | planner | report `:69`; Q-02; AGENTS.md D-02 |

## Testing Strategy

(populated by qa stage)
