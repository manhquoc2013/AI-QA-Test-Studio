---
feature-id: M-009
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-09T02:18:00Z
---
## Sampling rule
Full audit on security/data-integrity ACs (F-026-AC-4/5, F-027-AC-2/4/6, F-028-AC-1/5, F-029-AC-5) and on every claim the release rests on; one representative oracle sampled per remaining AC; all 11 M-009 gate commands covered.
## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "sai token … 1008 và `subscriber_count` vẫn là 0" | qa/07-qa-report-w2 §2 | F-026-AC-5 | `test_ws_bridge.py:99,112,126,140`; `test_f026_oracle_gaps.py:73-76` | close 1008, count 0 | token optional / wrong token accepted | reproduced |
| C2 | "ném `ValueError`/`UnknownEventError` và không subscriber nào nhận frame" | w2 §2 | F-026-AC-4 | `test_f026_oracle_gaps.py:60-64` | next frame is the valid event | refused name forwarded / no raise | reproduced |
| C3 | "F-026-AC-1/2/3/6 PASS" | w2 §2 | F-026 | `test_ws_bridge.py:47,58,69,87,154`; `oracle_gaps:46-53`; `server.py:43-51` | body/status/service/version; 7 names; file path | body field, count or path wrong | reproduced |
| C4 | "F-027-AC-1/3/4/5 PASS" | w2 §2 | F-027 | `test_f027_project_lifecycle.py` (5 tests, FK cascade, reopen) | ids, trim, ISO, cascade, persistence | id shape, trim, cascade or reopen fails | reproduced |
| C5 | "F-027-AC-2 PASS … update chỉ đổi field được truyền và bump `updated_at`" | w2 §2 | F-027-AC-2 | `lifecycle:60-71` asserts `created_at` kept; no `updated_at` comparison | bump unobserved | — (no assertion) | unsupported |
| C6 | "F-027-AC-6 PASS … khoá chính `(run_id, step_index)` từ chối dòng trùng" | w2 §2 | F-027-AC-6 | `lifecycle:173-182` IntegrityError is CHECK `state='SKIPPED`; PK row never attempted | PK rejection unobserved | — (no assertion) | unsupported |
| C7 | "F-027-01 confirmed closed (BEGIN IMMEDIATE per ladder step; both markers XPASS)" | w2 line 144 | F-027 fix | `migrations.py:96-119`; `1 passed, 2 xpassed in 0.12s` | DDL+version roll back together | step DDL survives the raise | corroborated |
| C8 | "`execution_runs` của run ở `FAILED`" / "would go red if the failed run is recorded DONE" | w2 §2 | F-028-AC-1 | `test_orchestrator_resume.py:69-96` asserts `RunReport.status`; report built at `orchestrator.py:192` after `:182` | DB row status unobserved | — (report and row are independent) | unsupported |
| C9 | "F-028-AC-2/3/4/5/6 PASS" | w2 §2 | F-028 | `test_orchestrator_resume.py` (attempts, keys, 4+4 frames, cancel, KeyError/ValueError) | lists, keys, frames, CANCELLED | wrong attempt/key/frame/state | reproduced |
| C10 | "F-029-AC-2/4 PASS" | w2 §2 | F-029 | `tools_list.rs:285-312,382+`; cargo target exit 0 | typed error, escape refused | error shape / path returned | reproduced |
| C11 | "F-029-AC-1/3/6 PASS" | w2 §2 | F-029 | `contract_shape`, `tools_contract`, `test_mcp_runner_client_snapshot.py` — 01:46Z receipt, exit 0 | schema/tool/client seams | schema or client mapping drifts | corroborated |
| C12 | "F-029-AC-5 PASS … ngoài `QA_SNAPSHOT_ROOT` (kể cả qua symlink)" | w2 §2 | F-029-AC-5 | `tools_list.rs:383-` writes a plain path outside root; no symlink case | directory escape only | — (symlink unobserved) | unsupported |
| C13 | "white_box gate 11/11 … exit 0 … `failed: []`" | w2 §0 | gate | re-run: `white_box: true`, `commands: 11`, `failed: []` | 11 declared commands green | any command red / undeclared | corroborated |
| C14 | "8 pytest files 40 passed + 2 xpassed (0 skipped)" | w2 §1 | battery | sum of 11 commands = 42 (40+2); xpass text confirmed | 42 executed, 0 skipped | a skip, fail or absent test | corroborated |
## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-009` | d7b8c433 | 02:15Z | "white_box: true … commands: 11 … failed: []" (`white_box_reused: true`, memo 767 418 ms) | yes | yes |
| `pytest …/test_f027_migration_rollback.py` (via `--command`) | d7b8c433 | 02:15:33Z | "1 passed, 2 xpassed in 0.12s" (`XX` shown) | yes — same 1473 ms as 01:46Z receipt | yes |
| `pytest …/test/api/test_ws_bridge.py` (via `--command`) | d7b8c433 | 02:17:07Z | "10 passed in 1.02s" | no | yes |
| `pytest …/test/api/test_f026_oracle_gaps.py` (via `--command`) | d7b8c433 | 02:17:10Z | "3 passed in 0.80s" | no | yes |
| `pytest …/test/test_orchestrator_resume.py` (via `--command`) | d7b8c433 | 02:17:15Z | "6 passed in 0.31s" | no | yes |
| `pytest …/test/acceptance/test_f027_project_lifecycle.py` (via `--command`) | d7b8c433 | 02:17:17Z | "5 passed in 0.33s" | no | yes |
| `cargo test -p qa-runner-mcp --test tools_list` (via `--command`) | d7b8c433 | 02:17:18Z | exit 0, `runner: unparsed` | no | yes (exit only) |
## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | F-027-AC-2 PASS incl. `updated_at` bump | `lifecycle:60-71` never compares `updated_at` (w2 §2.1 discloses) | qa-engineer | assert `updated["updated_at"] != created["updated_at"]` |
| M2 | F-027-AC-6 PK rejects duplicates | `lifecycle:173` IntegrityError comes from CHECK `state='SKIPPED`; duplicate `(run_id, step_index)` never inserted | qa-engineer | insert a duplicate pair, expect `IntegrityError` |
| M3 | F-028-AC-1 "would go red if the failed run is recorded DONE" | test asserts `RunReport` only; report is built at `orchestrator.py:192`, not read back from `execution_runs` | qa-engineer | assert `repository.get_execution_run(run_id)["status"] == "FAILED"` |
| M4 | F-029-AC-5 PASS "kể cả qua symlink" | only a plain outside-root path is tested; code has `refuse_symlink_components` (`main.rs:869`) with no oracle | qa-engineer (+BA) | add a symlink case, or narrow AC-5 with BA |
| M5 | w2 §0 "`git status --porcelain` → only run-claim + intake" | status lists hundreds of ` M` paths (mtime-only): `git diff --numstat -- services crates apps` is empty, so "byte-identical" holds | qa-engineer | cite the content diff, not `git status` (low) |
