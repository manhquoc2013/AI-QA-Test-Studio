---
feature-id: M-006
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Changes-requested
last-updated: 2026-12-07
---

**Gates cited (receipt, rev f72e5835f):** `pytest tests/test_browser_coder.py -q` → **9 passed, exit 0** (run_call_7af21879eeb74c56981ce08c — dev chạy fresh sau fix, rev hiện hành); `pytest tests/test_healing_patch_persistence.py tests/test/test_storage.py -q` → **22 passed, exit 0** (run_call_7ac514158f874b77bd128b67); regression seam `pytest tests/acceptance/test_f005/f006/f007 tests/test_test_architect.py -q` → **30 passed** (run_call_e3222e246b664acaa27f9970); 5 lân cận (a11y_snapshot, pom_codegen, self_healing, evidence_store, ipc_contract) → **41 passed** (run_call_46f2db6824f94923bdfef926); QA baseline G1 **40 passed** (run_call_00_rcbfbdVxG5HGV7uwICrd0364), G3 **103 passed** (run_call_01_YjJg4BvdIymaYk12JmoG2372 — lệnh không tái lập được ở HEAD, xem blocker). Tôi chạy: `python scripts/check_layers.py` → exit 0, dòng cuối nguyên văn: `check_layers: OK — 32 file(s) scanned, imports clean`; `git diff f72e5835f~1..f72e5835f -- services/agent-orchestrator/app/storage/db.py` → **rỗng (0 DDL)**. Tự chạy lại pytest bị POLICY-DENIED (seat không có test_runner, pattern `*pytest*` ngoài grants) → dẫn chứng receipt ở trên.

**Scope inspected:** f72e5835f — `app/browser/browser_coder.py` (414d), `app/browser/playwright_binding.py` (437d, NEW), `app/repository/repository.py` (+351 additive, nằm ở commit cha 040adb2cc), `tests/test_browser_coder.py` (9 test), `tests/test_healing_patch_persistence.py` (15 test); đọc full 5 file + `app/storage/db.py` DDL + `crates/qa-runner-mcp/src/main.rs` + `crates/qa-core-py/contracts/ipc.schema.json`. Không sample.

**Findings:**

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| QA-ACCEPTANCE-MAP-STALE-PATH (blocker) | high × certain | qa/acceptance-map.json:27,38; qa/07-qa-report-w1.md:16 | Gate release `acceptance_case_file_missing` đỏ: file map trỏ tới không tồn tại ở HEAD | `git ls-files` tại f72e5835f: chỉ có `tests/test/test_storage.py` (M-002 33697f221 đã chuyển vào `tests/test/`); receipt 22-passed chỉ phủ đường dẫn thật | Cập nhật map AC-19/AC-27 → `tests/test/test_storage.py`, sửa lệnh G3 (và test_sop_models) theo đường dẫn thật, chạy lại G3 lấy receipt rev hiện hành | test seat (qa-engineer) |
| AP-CODE-SPECULATIVE | low × certain | browser_coder.py:151,295 | `max_nodes=…` không hiệu lực — `_reduce` luôn dùng DEFAULT_MAX_NODES | grep: `_max_nodes` chỉ gán, không đọc | Dùng `self._max_nodes` ở `_reduce` hoặc bỏ tham số | dev |
| UNESCAPED-APOSTROPHE | medium × possible | browser_coder.py:342-344 | data-testid/placeholder chứa `'` → `BoundElement.locator` (metadata) là Python hỏng | `_expression` literal ngoài nháy đơn; `_quote` chỉ escape `"`/`\`; file thật qua pom_codegen vẫn đúng | Đổi sang nháy kép ngoài + `_quote`, hoặc escape `'` | dev |
| SILENT-EMPTY-RUN-ID | low × possible | playwright_binding.py:269 | Bỏ `run_id` → server tự sinh nhưng không echo (main.rs:499-535) → `RunResult.run_id=""` âm thầm, collect_evidence không dùng được | Đối chiếu field content server | Fail-closed: raise khi cả content lẫn arg thiếu run_id | dev |
| STALE-TEST-COMMENT | low × certain | tests/test_browser_coder.py:265 | Comment "module gọi _plan 2 lần" sai sau fix dev | grep: đúng 1 call-site `self._plan(` + 1 `run_step(` | Sửa comment | QA |

**Verdict line:** Changes-requested — 1 blocker ở artifact QA (map/report), code 0 blocker. 7 trọng tâm ĐẠT: (1) 0 DDL ✓; (2) `insert_healing_patch` ép PENDING_APPROVAL, không có bypass ✓ (repository.py:283); (3) schema one-way door tôn trọng — signature cũ nguyên vẹn, 7 method additive, parameterized, ghi qua queue ✓; (4) prompt 0 byte HTML, đúng 1 LLM step ✓ (browser_coder.py:170,194,369-389); (5) JSON-RPC newline frames khớp wire: json+"\n"+flush (179-180) vs main.rs:3,1017-1019, `\r` stripped (main.rs:105); env QA_WORKSPACE_ROOT/AI_QA_EVIDENCE_ROOT khớp main.rs:79,896; RunResult field khớp server ✓; (6) UNBOUND fail-closed: StepFailed/exception/ref lạ → UNBOUND + reason (191-208,210-220), repository chấp nhận UNBOUND (repository.py:47,461) — assumption dev XÁC NHẬN, contract-tested ✓; (7) risks dev: pom_codegen nội suy thô CÓ THẬT (pom_codegen.py:52-60) — escape ở seam đúng cho `"`/`\`; `snapshot` raise McpToolError đúng (schema 6 tool, không a11y-snapshot) — R-1 chờ PM; UNBOUND gọi update_case_binding(UNBOUND) an toàn ✓.

**Untested edges:** G3 full ở đường dẫn thật (giao test seat trong blocker); Ruff chưa chạy (env thiếu module — lệnh: `python -m ruff check app/browser/*.py app/repository/repository.py tests/test_healing_patch_persistence.py`); McpRunnerClient e2e vs binary qa-runner-mcp thật (dev dùng stdio stub, wire đã đối chiếu tại nguồn) — thuộc GĐ3/AC-21 (QA defer); 2 entry map `due_stage: engineering-qa-engineer-wave-2` (AC-14, AC-21) cần wave 2 được dispatch.
