---
module: M-004
feature: F-117
stage: engineering-business-analyst
output: lean
verdict: Pass
source: reports/.../ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md §1:22, §4.3:69, §5:101; docs/intel/_work/software-project-manager/phu-luc-P9-dang-ky-module-feature.md:43,66,91,121; TRI-1797929801218-4563; M-009/F-028 brief; M-023 memory code; AGENTS.md D-02
features: F-117
---
# Lean Spec — F-117 Dynamic Agent Planning (Orchestrator)
## Scope and non-goals
- **In scope.** `app/agents/orchestrator.py`: sinh plan động (danh sách mục tiêu con từ intent/tài liệu, qua planner được tiêm) trước khi tạo `TaskStep` DAG; lưu/recall plan trong project memory (M-023) theo `project_id` của run khi `memory.enabled`; `resume(run_id)` dựng lại plan từ memory sau restart; giữ nguyên đường `run(run_id, plan)` của F-028.
- **Non-goals.** Tự re-plan giữa run / sửa sub-goal sau khi đã chạy; tự sinh batch bù coverage (M-011/F-107, M-035/F-114); đăng ký role/prompt/profile (M-028/F-125) và model routing (M-034/F-112); đổi schema/store M-023, thêm `KINDS`, migration; UI xem plan; dùng framework ngoài (`langgraph`/`metagpt`/`autogen` chỉ tham khảo ý tưởng).
## Actors and flows
- **Actors.** Caller/composition root (truyền `run_id`, `project_id`, intent/tài liệu, planner); Orchestrator in-process (sinh + validate plan, ghi memory, seed `task_steps`, phát event); Planner (callable; LLM-backed qua `AgentRuntime.run_step`, output không tin cậy, không đổi được `project_id`); Project memory M-023 (lưu/recall dòng plan đã mask theo `project_id`, tôn trọng `memory.enabled`).
- **Main.** intent + planner → planner gọi 1 lần → plan `k ≥ 1` sub-goal tên không rỗng → (nếu `memory.enabled`) ghi 1 dòng `project_memories` → `_ensure_run` → seed `k` dòng `task_steps` `PENDING` tại `0..k-1` đúng thứ tự → `session.started {steps:k}` → `_execute` → `RunReport`. Batch sau: `recall(connection, project_id, query, settings=...)` trả dòng plan; `resume(run_id)` không truyền plan dựng lại step từ memory, chạy tiếp tại step đầu tiên chưa `DONE`.
- **Alternate.** `memory.enabled=false` (mặc định): không ghi/không recall, plan sống trong tiến trình, resume sau restart không truyền plan vẫn `KeyError`. Ghi memory lỗi/quá 16.000 ký tự: bỏ qua write, run vẫn chạy đủ plan. Đường F-028 truyền plan tường minh: giữ nguyên, không gọi planner.
- **Error.** Planner trả plan rỗng / sub-goal tên rỗng sau trim / ném lỗi (`StepFailed`): không seed dòng `task_steps` nào, không chạy action, không phát event; lỗi nổi lên caller (`ValueError` cho plan rỗng/tên rỗng, exception gốc cho crash). Resume khi memory tắt/không có plan và không truyền plan: `KeyError` như F-028.
## Acceptance index
| Feature | AC | Priority | Unhappy-path edge |
|---|---|---|---|
| F-117 | AC-25 | Must | — (main: plan trước DAG, đúng thứ tự) |
| F-117 | AC-26 | Must | invalid input / planner crash trước khi seed |
| F-117 | AC-27 | Must | disabled (memory tắt), duplicate (dedupe), tenant boundary |
| F-117 | AC-28 | Must | not-found / disabled ⇒ `KeyError`; resume xuyên tiến trình |
| F-117 | AC-29 | Must | regression: explicit-plan path F-028 |
| F-117 | AC-30 | Must | framework/egress boundary; replay không gọi model lần hai |
| F-117 | AC-31 | Must | memory write failure / content quá trần non-fatal |
## Business rules and NFRs
| ID | Rule / NFR | Target | Source |
|---|---|---|---|
| BR-1 | Plan sinh + validate xong mới ghi `task_steps`; plan không hợp lệ ⇒ 0 dòng, 0 action. | 0 row / 0 action | report `:69` |
| BR-2 | 1 sub-goal → 1 dòng `task_steps`; `step_index` = vị trí plan; re-seed không hạ `DONE`/`CANCELLED`, không dòng thứ hai. | 0 duplicate `(run_id, step_index)` | report `:69`; F-028 |
| BR-3 | Dòng plan: `project_id` từ `execution_runs` (không từ planner), `kind="decision"`, `source_kind="orchestrator_plan"`, `source_id=run_id`, mask bằng `SecretMasker` M-023, dedupe fingerprint active. | 0 raw secret; 1 active row/plan | report `:69`; `store.py:23-30, 220-323` |
| BR-4 | Memory opt-in (`memory.enabled`, default false); tắt ⇒ không ghi/không recall; write lỗi ⇒ best-effort. | run vẫn trả `RunReport` | M-023 settings; derived |
| BR-5 | Đường F-028 `run/resume/cancel` với plan tường minh không đổi; không gọi planner, không phụ thuộc memory. | giữ AC-1..AC-6 F-028 | F-028; phụ lục `:91` |
| BR-6 | Không thêm `langgraph`/`metagpt`/`autogen`; planner LLM chỉ qua `AgentRuntime.run_step`. | 0 package mới | report `:69`; Q-02; D-02 |
| NFR-1 | Reliability / idempotency: redeliver plan cùng `run_id` không gọi model lần hai, không tạo dòng memory/step thứ hai; resume không chạy lại step `DONE`. | 0 extra call / 0 duplicate row | report `:69`; D-04; M-023 |
| NFR-2 | Security / privacy: không secret thô trong prompt/`project_memories`; scope luôn `project_id` của run. | 0 raw secret; 0 cross-project row | §7.1:403; D-05 |
| NFR-3 | Cost / performance: tối đa 1 lần gọi planner cho mỗi `run_id` (replay khi redeliver); planner dùng tầng model rẻ (tier 1, report `:101`). | 1 planner call / run | report `:69`, `:101` |
## Constraints and data/permission boundaries
- Chỉ sửa `services/agent-orchestrator/app/agents/orchestrator.py` (phụ lục P9 `:43`, `:91`); không migration schema: `task_steps` (M-009) + `project_memories` (M-023) đã có ở schema v9.
- `task_steps` là nguồn sự thật bền của tiến độ; `project_memories` là context liên batch, không thay thế `task_steps`.
- Ranh giới tenant: dòng plan luôn thuộc `project_id` của `execution_runs`; output planner/model không quyết định `project_id`.
- `kind` thuộc `KINDS` của M-023; nội dung ≤ 16.000 ký tự; mọi ghi qua `MemoryStore.create` (mask trước fingerprint/FTS).
- Không dependency mới; không import framework agent (Q-02, AGENTS.md D-02).
## Open decisions
| ID | Decision point | Default taken | Owner |
|---|---|---|---|
| OD-1 | Planner production nối với role/prompt/tier nào | Planner được tiêm vào `Orchestrator`; LLM planner chạy step qua `AgentRuntime.run_step` với key ổn định theo `run_id`; đăng ký prompt/role để M-028/F-125 (không sửa `catalog.py`/`prompts.py` ở đây) — `[CẦN BỔ SUNG: prompt id/tier chính thức của planner]` | engineering-solution-designer / software-project-manager |
| OD-2 | Có trần số sub-goal cho một plan không | Không đặt trần trong spec này; designer có thể khai hằng `MAX_PLAN_STEPS` và từ chối/clamp plan vượt trần — `[CẦN BỔ SUNG: số mục tiêu con tối đa]` | engineering-solution-designer |
| OD-3 | Plan có được tự sửa/ghi đè giữa các batch không | Không: plan lưu một lần và đọc lại; sửa plan phải tạo plan mới (M-023 `supersedes`) ở feature sau | product owner |
