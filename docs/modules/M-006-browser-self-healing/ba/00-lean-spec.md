---
module: M-006
stage: engineering-business-analyst
output: lean
source: MASTER_SPECIFICATION §4.1/§4.2/§5/§6.1-6.3/§7.2/§11 GĐ2-GĐ3/§13 Q-06-Q-07, MODULE_PLAN §3, TRI-1796625195970-e4fb
features: F-019, F-020, F-021, F-022
---
# Lean Spec — M-006 Browser Automation & Self-Healing
## Scope & Non-Goals
Scope: F-019 rút gọn a11y snapshot (max_nodes ≤ 150, iframe opt-in); F-020 BrowserCoderAgent UNBOUND→BOUND + playwright_binding + POM codegen playwright-python; F-021 dual-loop self-healing 0.65/0.85 + healing_patches qua repository; F-022 evidence store layout Q-07 (screenshot/a11y/log/diff + manifest sha256). Đã giao: a11y_snapshot.py, pom_codegen.py, self_healing.py, evidence/store.py + 4 test file. Còn giao (wave dev): browser_coder.py, playwright_binding.py, API healing_patches của repository.py, tích hợp ghi evidence vào luồng chạy/heal.
Non-goals: gửi DOM/HTML thô cho LLM (ADR-003); playwright-ts/dotnet (Q-06); UI duyệt diff & EvidenceTab (M-007); chạy test qua qa-runner-mcp (M-005); sinh case (M-004); auth/RBAC (Q-04).
## Actors & Flows
Actors: BrowserCoderAgent (bind), RunnerHealerAgent (heal), qa-runner-mcp (chạy test), người dùng/QA (duyệt Approve/Reject), LLM (chỉ nhận a11y compact). Single local user (Q-04).
F-019: raw a11y tree → flatten_snapshot (DFS [e1],[e2]..., gộp wrapper vô danh, chặn 150 + truncated, iframe/shadowroot opt-in) → render_compact 1 dòng/node. Alternate: include_iframes/target_roles mở iframe. Error: non-dict → TypeError; max_nodes<1 → ValueError.
F-020: UNBOUND + snapshot → BrowserCoderAgent qua playwright_binding (@playwright/mcp; MCP chưa chạy → adapter tường minh + fake) → BOUND + bound_elements + automation_ref → generate_page_object/test_file → compile_check. Alternate: thiếu phần tử → UNBOUND + missing_screen_or_element; trùng locator → dedupe. Error: locator thiếu role/name/selector → ValueError; không compile → SyntaxError.
F-021: step fail (locator/timeout) → thu ngữ cảnh (action+expected+old locator+a11y+screenshot) → tier_for → <0.65 REJECT (FAILED+evidence) | ≥0.65 RUN_LOOP (chạy tiếp, HEALED, không ghi đè, cờ QA) | ≥0.85 PERSIST_DIFF (unified diff → healing_patches PENDING_APPROVAL → duyệt). Alternate: auto-apply nếu cấu hình. Error: confidence ngoài [0,1] → ValueError; guard role+name lệch → HealingRejected; diff rỗng → HealingRejected.
F-022: run/heal → case_dir(<root>/<project>/<run>/<case>) → record(file + manifest sha256/size/created_at) → list_evidence. Alternate: manifest thiếu → []; root per-project + .gitignore nếu trong repo đích. Error: segment xấu → EvidenceError, không ghi ngoài root.
## Acceptance Index (id gốc trong feature-brief; edge = cạnh bất thường theo taxonomy)
### F-019 (AC-1..AC-7)
AC-1, AC-2, AC-5 (Must) — hạnh phúc: DFS [eN] + gộp wrapper + render compact cho LLM.
AC-3 (Must) — boundary: chặn đúng 150 + truncated. · AC-4 (Must) — opt-in: iframe/shadowroot chỉ mở khi nhắm đúng. · AC-6 (Must) — invalid-input: TypeError/ValueError. · AC-7 (Must) — oracle: test_a11y_snapshot.py xanh.
### F-020 (AC-8..AC-14)
AC-8 (Must) — hạnh phúc + missing-element: BOUND khi khớp, UNBOUND + missing_screen_or_element khi thiếu.
AC-9, AC-10 (Must) — dữ liệu + boundary phạm vi: automation_ref §4.2; chỉ playwright-python. · AC-11, AC-12 (Must) — codegen POM/test (dedupe, skip UNBOUND, compile_check).
AC-13 (Must) — invalid-input + repeat: identifier bỏ dấu, deterministic re-bind. · AC-14 (Must) — tiêu chí GĐ2: ≥1 case chạy qua qa-runner-mcp.
### F-021 (AC-15..AC-21)
AC-15 (Must) — boundary: ngưỡng 0.65/0.85; ngoài [0,1] → ValueError. · AC-16 (Must) — hạnh phúc LOOP 1: HEALED, không ghi đè, không persist.
AC-17 (Must) — hạnh phúc LOOP 2: diff PENDING_APPROVAL; diff rỗng → từ chối. · AC-18 (Must) — sai-target: guard role+name → HealingRejected (§7.2).
AC-19 (Must) — dữ liệu: healing_patches §4.1 theo run_id/case_id/approval_status [GAP dev]. · AC-20 (Must) — policy: test_type nhạy cảm luôn cần duyệt. · AC-21 (Must) — tiêu chí GĐ3.
### F-022 (AC-22..AC-28)
AC-22, AC-23 (Must) — layout Q-07 + root ngoài repo đích (+.gitignore khi trỏ vào repo).
AC-24 (Must) — manifest sha256/size/created_at; manifest thiếu → [] (missing-data). · AC-25 (Must) — security: traversal/segment xấu → EvidenceError.
AC-26 (Must) — đủ 4 loại §6.3, log đã SecretMasker. · AC-27 (Must) — tiêu chí GĐ3: execution_runs + evidence đầy đủ. · AC-28 (Must) — oracle: test_evidence_store.py xanh.
## Cross-feature Business Rules & NFRs
BR-1: Không bao giờ gửi HTML/DOM thô cho LLM — chỉ a11y snapshot rút gọn (ADR-003; §6.1). [F-019, F-020]
BR-2: max_nodes ≤ 150; iframe/ShadowDOM chỉ mở khi bước test nhắm đúng vùng (§13 bổ sung). [F-019]
BR-3: Chỉ sinh playwright-python trong MVP (Q-06). [F-020]
BR-4: Ngưỡng 0.65/0.85: dưới 0.65 không tự sửa; 0.65–0.85 chạy tiếp không ghi đè; ≥0.85 sinh diff PENDING_APPROVAL chờ duyệt (§6.2). [F-021]
BR-5: Locator chữa phải khớp role + accessible name; test_type nhạy cảm luôn cần duyệt (§7.2). [F-021]
BR-6: healing_patches ghi/đọc qua repository theo schema §4.1; approval_status ∈ PENDING_APPROVAL|APPLIED|REJECTED (§4.1). [F-021]
BR-7: Bằng chứng theo layout Q-07, root ngoài repo đích, mọi segment validate, mọi entry có sha256 (§13 Q-07). [F-022]
BR-8: Log lưu trữ phải qua SecretMasker (§7.1). [F-022]
NFR-1 Performance (token budget): snapshot ≤ 150 node, 1 dòng/node — không bao giờ vượt trần do DOM (§13; AC-3).
NFR-2 Security (confidentiality/integrity): 0 lần gửi HTML thô cho LLM; 100% segment xấu bị chặn; log đã che trước khi lưu (ADR-003; §7.1; AC-25/AC-26).
NFR-3 Reliability (recovery discipline): 0 lần ghi đè file test ở tier 0.65; 100% patch tier 0.85 ở PENDING_APPROVAL trừ auto-apply cấu hình (§6.2; AC-16/AC-17).
NFR-4 Audit (traceability): bằng chứng định vị run_id/case_id + sha256; patch định vị run_id/case_id/approval_status (§4.1, §6.3; AC-19/AC-24).
## Constraints & Boundaries
- Mã đã giao là bằng chứng hành vi (BA chỉ đọc): a11y_snapshot.py, pom_codegen.py, self_healing.py, evidence/store.py + 4 test file cùng tên.
- Boundary BA: chỉ docs/modules/M-006-browser-self-healing/** (4 feature-brief + ba/00-lean-spec.md); không sửa apps/**, crates/**, docs/intel/_intake/**, docs/JOURNAL.md, module-brief.md, _state.md.
- Schema §4.1 là one-way door (seam triage): mọi đọc/ghi healing_patches qua repository layer, không SQL rời; dữ liệu SQLite WAL local — single user, không RBAC (Q-04).
- D-10: không copy mã từ knowledges/. Sandbox win32: dùng `python -m pytest` (không có python3); @playwright/mcp có thể chưa chạy → adapter tường minh + fake.
## Open Decisions
- Cột projects.evidence_root_dir (Q-07): đã chốt — M-002 F-006 (sqlite-schema) ship cột TEXT NULL additive-only (thân §4.1 DDL chưa có); F-022 chỉ tiêu thụ (AC-23). Không còn việc cho M-006.
- Thuật toán chấm confidence cho locator ứng viên: §6.2 chỉ nêu ngưỡng, không nêu cách chấm điểm. Owner: engineering-solution-designer.
- Vị trí/cách cấu hình auto-apply ("nếu cấu hình bật" §6.2) chưa xác định. Owner: engineering-solution-designer.
