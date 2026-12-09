---
feature-id: M-009
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-09T02:28:00Z
---
## Sampling rule
Every AC whose oracle changed in wave 2 (F-027-AC-2, F-027-AC-6, F-028-AC-1, F-029-AC-5, the F-027 fix) re-run and read in full; all 11 declared gate commands re-run as one full half; security oracles F-026-AC-4/5 and the F-029 contract test read before grading. Revision: `831c486d28e87c2123f4942e8444a7eb43cc1d94`, tree clean for `services/` and `crates/`.
## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "sai token … 1008 và `subscriber_count` vẫn là 0" | qa/07-qa-report-w2 §2 | F-026-AC-5 | `test_ws_bridge.py:99,112,126,140`; `oracle_gaps:73-76`; `hardening:44-71` | close 1008, count 0, no secret in log | token optional / wrong token accepted | reproduced |
| C2 | "ném `ValueError`/`UnknownEventError` và không subscriber nào nhận frame" | w2 §2 | F-026-AC-4 | `test_f026_oracle_gaps.py:60-64` | next frame is the valid event | refused name forwarded / no raise | reproduced |
| C3 | "F-026-AC-1/2/3/6 PASS" | w2 §2 | F-026 | `test_ws_bridge.py:47,58,69,87,154`; `oracle_gaps:46-53` | body/service/version, 7 names, file path | field, count or path wrong | reproduced |
| C4 | "F-027-AC-1/3/4/5 PASS" | w2 §2 | F-027 | `test_f027_project_lifecycle.py` (5 tests: ids, trim, cascade, reopen) | ISO ids, FK cascade, persistence | id shape, trim, cascade or reopen fails | reproduced |
| C5 | "M1 F-027-AC-2 (`updated_at` bump) — fixed" | w2 M1 | F-027-AC-2 | `lifecycle:65-74` pins row to `2020-01-01`; `:84-86` asserts `updated_at != before_update` | bump moves a pinned past stamp | stamp stale or rewritten | reproduced |
| C6 | "M2 F-027-AC-6 (PK rejects a duplicate) — fixed" | w2 M2 | F-027-AC-6 | `lifecycle:198-205` inserts `('R-V0',0,'DONE')` → `IntegrityError`; CHECK/FK cannot fire | second row refused by the key | PK absent / duplicate accepted | reproduced |
| C7 | "Markers: both `xfail(strict=False)` removed; 3 plain tests" | w2 M-fix | F-027 fix | `migration_rollback.py` has 3 `def test_`, 0 `xfail`; `migrations.py:96-119` BEGIN IMMEDIATE + rollback | step DDL+version roll back together | step DDL survives the raise | reproduced |
| C8 | "M3 F-028-AC-1 (`execution_runs` status) — fixed" | w2 M3 | F-028-AC-1 | `test_orchestrator_resume.py:81-82` stored `FAILED`, `:89` stored `DONE` | the durable row, not `RunReport` | write skipped, report still green | reproduced |
| C9 | "F-028-AC-2/3/4/5/6 PASS" | w2 §2 | F-028 | resume: attempts, keys, 4+4 frames, cancel/CANCELLED, KeyError/ValueError | lists, keys, frames, states | wrong attempt/key/frame/state | reproduced |
| C10 | "F-029-AC-2/4 PASS" | w2 §2 | F-029 | `tools_list.rs:222-314` (schema order, -32602, typed no-backend error) | order, required `["url"]`, `is_error` | order/param/error shape wrong | reproduced |
| C11 | "F-029-AC-1 PASS (schema declares 7 tools)" | w2 §2 | F-029-AC-1 | `contract_shape.rs:32-111`: `tools.len()==7`, `ALL_TOOL_NAMES` set equal, required pinned | constant set = schema set | extra/missing tool or param | reproduced |
| C12 | "M4 F-029-AC-5 … fixed with a live oracle" | w2 M4 | F-029-AC-5 | `tools_list.rs:439-511` link inside root → outside target refused, message "outside" | no outside content returned | containment check removed | reproduced |
| C13 | "F-029-AC-6 PASS (client seam)" | w2 §2 | F-029-AC-6 | `test_mcp_runner_client_snapshot.py` 9 passed (receipt + my full-run entry) | ValueError before send, `McpToolError`, no raw HTML | client sends blank url / returns HTML | corroborated |
| C14 | "8 pytest files 42 passed / 0 skipped; tools_list 6" | w2 §1 | battery | full run totals 1+10+5+3+5+3+6+9 = 42, skip 0; `#\[test\]` count = 6 | 42 executed, 0 skipped | a skip, fail or absent test | reproduced |
## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-009` | 831c486d2 | 02:27:05Z | "white_box: true … commands: 11 … failed: [] … stale_expected_red: []" | no | yes |
| `pytest …/test/acceptance/test_f027_project_lifecycle.py` | 831c486d2 | 02:26:08Z | "5 passed in 0.45s" | no | yes |
| `pytest …/test/test_orchestrator_resume.py` | 831c486d2 | 02:26:10Z | "6 passed in 0.33s" | no | yes |
| `pytest …/test/acceptance/test_f027_migration_rollback.py` | 831c486d2 | 02:26:14Z | "3 passed in 0.10s" (`...`, no `XX`) | no | yes |
| `cargo test -p qa-runner-mcp --test tools_list` | 831c486d2 | 02:26:15Z | exit 0, `runner: unparsed`; 6 `#[test]` in file | no | yes (exit + 6 fns) |
| `pytest …/test/api/test_ws_bridge.py` and `…_f026_hardening.py` (inside the full run) | 831c486d2 | 02:27:05Z | ws_bridge "pass: 10", hardening "pass: 5", skip 0 | no | yes |
## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1–M5 | audit-1 mismatches: F-027-AC-2 bump, F-027-AC-6 PK, F-028-AC-1 stored row, F-029-AC-5 symlink, §0 `git status` wording | all five fixed and re-verified in this pass (C5, C6, C8, C12, and §0 now cites `git diff --numstat`) | — | none |
| R1 | map row `F-029-AC-5` names `snapshot_fixture_outside_its_root_is_refused` only | symlink clause is covered by its sibling `snapshot_fixture_through_a_symlink_out_of_the_root_is_refused` in the same file; the map holds one oracle per AC | qa-engineer | optional: cite the symlink test in §2 prose (low, no blocker) |
