---
module: M-006
stage: engineering-solution-designer
output: design-plan
source: ba/00-lean-spec.md, feature-brief F-019..F-022, MASTER_SPECIFICATION §4.1/§6.1-6.3/§11 GĐ2-GĐ3/§13 Q-06-Q-07, mã đã giao (browser/, repository/, storage/db.py, agents/), crates/qa-runner-mcp + crates/qa-core-py/contracts/ipc.schema.json
features: F-019, F-020, F-021, F-022
---
# Design Plan — M-006 Browser Automation & Self-Healing (phần còn giao)

## Decision Record
- D1 BrowserCoderAgent: LLM step qua `AgentRuntime.run_step` (schema `BindingPlan`) + hậu kiểm deterministic — mọi `ref` trả về phải ∈ `snapshot.nodes`, lệch → loại + `missing_screen_or_element`. Chọn vì D-05 (mask/budget/retry) là seam agent chuẩn (test_architect.py) và nhãn tiếng Việt cần model, không fuzzy-match. Rejected: matcher heuristic thuần (sai nhãn tiếng Việt, thiếu bối cảnh bước test). Reversal: binding flaky → thay bằng matcher deterministic cùng interface. Method: schema-validated LLM step (D-05, runtime.py) + re-check ref.
- D2 playwright_binding = `Protocol BrowserBinding` + `McpRunnerClient` (JSON-RPC 2.0 stdio, newline frames → initialize/tools/call `run_tests`/`collect_evidence` của qa-runner-mcp) + `FakeBrowserBinding` (sandbox/test, không subprocess). Rejected: python-sdk `mcp` (thêm dependency — pyproject chỉ pin pydantic); tự sửa tool contract của qa-runner-mcp (M-005 sở hữu). Reversal: khi @playwright/mcp có thật → thêm client cùng interface, không đổi seam. Method: JSON-RPC 2.0 over stdio — verified tại crates/qa-runner-mcp/src/main.rs + tests/tools_contract.rs + contracts/ipc.schema.json.
- D3 Schema one-way door: KHÔNG đổi DDL (healing_patches/execution_runs đã ship trong storage/db.py, M-002 F-006) — chỉ thêm method mới trên `Repository`, additive-only. Rejected: ALTER TABLE (vi phạm one-way door triage); SQL rời ngoài repository (BR-6, AP-LEAKY). Reversal: cần cột mới → re-triage schema, owner M-002.
- D4 Open decisions của BA (auto-apply; thuật toán chấm confidence): M-006 không auto-apply — mọi insert ép `PENDING_APPROVAL`, chuyển trạng thái chỉ qua `set_healing_patch_status` (Approve/Reject = M-007) nên test_type nhạy cảm luôn có duyệt (AC-20 đạt cấu trúc); `confidence` là đầu vào caller (seam `build_patch(confidence=...)` đã giao), thuật toán chấm điểm thuộc luồng RunnerHealer (ngoài 3 mục wave này). Reversal: §6.2 yêu cầu auto-apply cụ thể kèm danh sách test_type an toàn → owner business-analyst.
- Security self-check: MCP = subprocess local, không credential (Q-04 single user); qa-runner-mcp tự tái kiểm param (TM-6) + confine evidence path (đã verify tools_contract.rs); repository ghi qua single-writer queue + FK + tenant scope; LLM qua SecretMasker (D-05 đã giao); evidence validate segment + root confine (đã giao). Không open security decision.

## Quality-Attribute Scenarios
- NFR-1 Performance: binding 1 case, snapshot ≤150 node → prompt LLM chỉ chứa `render_compact`, 0 byte HTML (nguồn AC-3/BR-1). Oracle: test_browser_coder.py (không "outerHTML"/"<div" trong prompt).
- NFR-2 Security: runner_log chứa api_key → `mask()` trước khi `record`; segment xấu → `EvidenceError` (AC-25 đã giao). Oracle: test_browser_coder.py + test_evidence_store.py.
- NFR-3 Reliability: tier 0.65 → `build_patch=None`, 0 dòng heal được insert; 100% insert ở `PENDING_APPROVAL`. Oracle: test_healing_patch_persistence.py.
- NFR-4 Audit: đọc lại patch theo run_id/case_id/approval_status (AC-19); manifest có sha256 (AC-24 đã giao).

## Seams & Contracts
- Verified: qa-runner-mcp wire — `run_tests{command*, timeout_sec* int≥1, args[], cwd, project_id, run_id, case_id}` → content `{timed_out, exit_code?, passed?, failed?, stdout_tail, duration_ms, evidence_dir}`; `collect_evidence{run_id*}` → `{run_id, artifact_paths[]}`; tool error = `{is_error:true, content:{error}}`; JSON-RPC -32601/-32602. Repository queue (save_artifact/load_tree giữ nguyên). EvidenceStore `record/record_text/list_evidence/case_dir`; `secret_masker.mask`; `AgentRuntime.run_step`; `flatten_snapshot/render_compact`; `pom_codegen`; `self_healing.tier_for/build_patch/HealingPatch`.
- NEW browser_coder.py: `class BrowserCoderAgent(runtime, binding: BrowserBinding, repository)` — `bind_case(case: TestCase, *, project_id: str, url: str, include_iframes: bool=False) -> BindingOutcome{case, missing_reasons: list[str]}`; `BindingPlan(BaseModel){elements: [{ref, role, name, locator{role|name|selector}, matched_step_no}], missing: [str]}`; sau LLM: ref lạ bị loại; đủ bước cốt lõi → `case.binding_status="BOUND"`, `case.automation_ref = AutomationRef(framework="playwright-python", page_object="pages/<slug>.py", test_file="tests/test_<slug>.py", bound_elements=[...])` → `generate_page_object/generate_test_file/compile_check` → `repository.update_case_binding(...)`; thiếu → giữ UNBOUND, `payload["binding_notes"]["missing_screen_or_element"]=missing_reasons`.
- NEW playwright_binding.py: `BrowserBinding(Protocol){snapshot(url)->dict; run_tests(*, command, args, cwd, timeout_sec, run_id=None, project_id=None, case_id=None)->RunResult; collect_evidence(run_id)->list[str]}`; `RunResult{run_id, timed_out, exit_code|None, passed|None, failed|None, stdout_tail, duration_ms, evidence_dir}`; `McpRunnerClient(binary_path, workspace_root, evidence_root)` — spawn + newline-frame JSON-RPC, `is_error:true`/-32601/-32602 → `McpToolError`; `FakeBrowserBinding` scripted; `record_run_evidence(store, *, project_id, run_id, case_id, run, a11y_raw=None, screenshot=None, patch_diff=None)` → ghi `runner_log.txt` (đã mask), `a11y_snapshot.json` (flatten_snapshot), `screenshot.png`, `patch.diff` (AC-26).
- NEW repository.py (additive, 0 DDL): `insert_healing_patch(*, run_id, case_id, confidence, loop_tier ∈ {RUN_LOOP_065, PERSIST_DIFF_085}, old_selector, new_selector, unified_diff, patch_id=None) -> dict` — ValueError nếu confidence∉[0,1]/diff rỗng/tier lạ; LUÔN ghi `approval_status="PENDING_APPROVAL"` (không tham số bỏ qua); `list_healing_patches(*, run_id=None, case_id=None, approval_status=None) -> list[dict]` (read, không queue); `set_healing_patch_status(patch_id, status ∈ {PENDING_APPROVAL, APPLIED, REJECTED})`; `record_execution_run(*, run_id, project_id, case_id, runner_type, status, exit_code, duration_ms, summary_text, evidence_dir)`; `update_execution_run(run_id, *, status, exit_code, duration_ms, summary_text, evidence_dir)`; `update_case_binding(case_id, *, payload: dict, binding_status="BOUND", script_path=None)` — đường BOUND riêng vì `save_artifact` ép UNBOUND (GĐ1 projection, repository.py:83); `update_case_run_state(case_id, *, last_run_status, heal_confidence)`. Ghi qua queue (pattern save_artifact), đọc trên connection caller.

## Compatibility & Rollback
Additive-only: 0 DDL đổi (không đụng storage/db.py), 0 signature cũ đổi. Rollback = xoá method/file mới, dữ liệu không đổi. Expand→migrate→contract: expand (thêm API cạnh API cũ) → migrate (caller wave này dùng API mới) → contract: không bước xoá nào.

## Work Orders
| WO | Owner | Files | Contract | AC | Verify | Done when |
|---|---|---|---|---|---|---|
| WO-browser-coder | engineering-backend-developer-wave-1 | `app/browser/browser_coder.py` (NEW), `app/browser/playwright_binding.py` (NEW), `services/agent-orchestrator/tests/test_browser_coder.py` (NEW) | #seams-and-contracts: BrowserBinding, McpRunnerClient, FakeBrowserBinding, BrowserCoderAgent, record_run_evidence; `repository.update_case_binding` mock tại seam (sibling NEW) | AC-8, AC-9, AC-10, AC-13, AC-14, AC-26 | `python -m pytest services/agent-orchestrator/tests/test_browser_coder.py -q` | khớp đủ → BOUND + automation_ref (playwright-python, page_object, test_file, bound_elements) + codegen compile được; thiếu → UNBOUND + missing_screen_or_element; prompt chỉ a11y compact (0 HTML); adapter fake chạy run_tests/collect_evidence + record đủ 4 loại evidence với log đã mask; test xanh |
| WO-healing-patch-repo | engineering-backend-developer-wave-1 | `app/repository/repository.py` (edit, additive-only), `services/agent-orchestrator/tests/test_healing_patch_persistence.py` (NEW) | #seams-and-contracts: 7 method repository (insert/list/set-status, record/update run, update binding, update case run state) | AC-19, AC-20, AC-27 (+ persistence AC-8/9, AC-16/17/21) | `python -m pytest services/agent-orchestrator/tests/test_healing_patch_persistence.py tests/test_storage.py -q` | insert ép PENDING_APPROVAL (không insert thẳng APPLIED); đọc theo run_id/case_id/approval_status đúng; transition status hợp lệ; execution_runs + case run state roundtrip; `git diff -- app/storage/db.py` rỗng (0 DDL); test xanh |

## Acceptance Mapping (AC → design element → oracle)
- AC-1..AC-7 → a11y_snapshot.py (đã giao) → oracle: `services/agent-orchestrator/tests/test_a11y_snapshot.py` xanh.
- AC-8, AC-9, AC-10, AC-13, AC-14, AC-26 → WO-browser-coder → `tests/test_browser_coder.py` (FakeBrowserBinding + mock repository).
- AC-11, AC-12 → pom_codegen.py (đã giao) → `tests/test_pom_codegen.py` xanh.
- AC-15..AC-18 → self_healing.py (đã giao) → `tests/test_self_healing.py` xanh.
- AC-19, AC-20, AC-27 → WO-healing-patch-repo → `tests/test_healing_patch_persistence.py`.
- AC-21 → tier_for/build_patch (đã giao) + WO-healing-patch-repo (update_case_run_state + insert) → test_healing_patch_persistence (roundtrip build_patch 0.9 → PENDING_APPROVAL); phần chạy lại thực thi = deferred (xem R-2).
- AC-22..AC-25, AC-28 → evidence/store.py (đã giao) → `tests/test_evidence_store.py` xanh.

## Risks & Open Decisions
- R-1: @playwright/mcp chưa tồn tại trong workspace → `snapshot()` chỉ có fake trong wave này; AC-14 đạt qua FakeBrowserBinding + wire contract thật (M-005 tools_contract.rs xanh). Owner: software-project-manager (route M-005).
- R-2: runner_healer.py (thử lại bước với locator mới trong phiên) nằm ngoài 3 mục được giao — phần thực thi AC-21 deferred; đã đủ logic ngưỡng + persistence. Owner: business-analyst (đề xuất wave tiếp).
- OD D4: auto-apply + thuật toán chấm confidence — hướng đã chốt trên, reversal trigger ghi ở D4. Owner: business-analyst.
- Assumption: đường dẫn `app/browser/*` theo brief giao việc (đặc tả vẽ `app/agents/`); brief là hợp đồng thực thi.
