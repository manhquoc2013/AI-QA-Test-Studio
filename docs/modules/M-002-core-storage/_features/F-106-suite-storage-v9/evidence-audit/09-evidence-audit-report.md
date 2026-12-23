---
feature-id: F-106
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-23
---

# F-106 Evidence Audit — revision 3ff9069b7
**Provenance.** HEAD `3ff9069b7bbb08af6cec2f3c257a80342561ba76` = validation revision; `git status --porcelain` empty on the 8 F-106/gate paths; `git diff --name-only 9b132ed59 HEAD` over them shows only `docs/intel/_gates.json` (F-123 scope, `455969f08`), so F-106 product+tests equal the QA fresh-receipt revisions `9b132ed59`/`e063aee45`; F-106 white_box scope intact at `docs/intel/_gates.json:180-182`. Env: win32; this seat's bash grant is read-only git and no `ai-kit-gate`/test-runner tool is loaded, so no command could be executed here. F-106 `_evidence.json` records `ai-kit-gate --scope white_box` at `2026-12-23T11:31:15.284Z`: `white_box: false`, `pass: false` (30 commands) because of unrelated failing commands `npx tsc --noEmit -p apps/desktop-ui/tsconfig.json` (TypeScript not installed) and the settings exact-file pytest command; neither F-106 declared command is in that run; QA receipts live only in report text.
**Sampling rule.** All 4 material claims and AC-20..AC-26 decider reads audited; no sampling.
## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | `pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q` → "18 passed" (`run_call_00_AkMdpjmYokaUPJiXSpu77357` @ e063aee45; `run_call_00_OIh0arcxpRZYFyHUdOYl0200` @ 9b132ed59) | qa/07-qa-report-w2.md:20,49 | AC-20..26 | 6+12 `test_ac*` read: PRAGMA table_info/FK/index, sqlite_master object diff, user_version, exact v11 RuntimeError, SQL row counts, `_RecordingQueue.calls==6`, corrupt-row rollback | tests add to 18; QA fresh receipts at byte-identical revision; not executed here | oracle asserts only that code ran, or red test | corroborated |
| C2 | 14 AC-24 pin files → "96 passed / 96 total" (`run_call_01_um2q2gFEqCyade2o0fLm5462`, `run_call_01_8AsHRhOufUVhC9p4BbQT5529`) | qa/07-qa-report-w2.md:21,49; `_gates.json:182` | AC-24 | 14 paths match declared `white_box_scopes.M-002/F-106` command 2; files present; AC-24 test checks blob sha1 + stale head-9 scan | QA fresh receipts at byte-identical revision; not executed here | any pin red/absent | corroborated |
| C3 | `python -m ruff check app tests` → `All checks passed!` exit 0; `python scripts/check_layers.py` → `check_layers: OK — 235 file(s) scanned, imports clean` exit 0 | qa/07-qa-report-w2.md:22-23,49 | NFR-4 | owner exit-0 reports (QA, developer, reviewer); `check_layers.py` unchanged since `0d3ca18b1` | 3 seats agree; dev earlier saw 207 files (growth to 235); no runner grant here | lint/layer violation | corroborated |
| C4 | AC-20/AC-25 schema v10 additive, rollback to v9, v11 refusal | migrations.py:39,659-700,709-741; test_suite_migration_v10.py:182-399 | AC-20/25 | `SCHEMA_VERSION=10`, plain `CREATE` `_V10_DDL`, `_LADDER[10]`, `BEGIN IMMEDIATE`+rollback, exact RuntimeError text | read at HEAD; matches claimed behaviour; oracles assert objects/versions | untransactional step or altered v1-v9 objects | corroborated |
| C5 | AC-21..23,26 repository suite methods; explicit `suite_id` trim; corrupt-row rollback | repository.py:249-291,1582-1937; test_suite_storage.py:314,481,660 | AC-21..23,26 | `_update_suite_tx` decodes `_suite_row` in `try` before `commit()` (:1718-1724); `suite_id.strip()` (:1596-1599); project guards (:1644,:1705-1712,:1771-1781); oracles assert DB row state/counts | read at HEAD; oracles examine persisted rows, not exception only | commit before decode, missing trim, wrong-project access | corroborated |
| C6 | `test_suite_migration_v10.py:374` CRLF→LF; oracles `test_suite_storage.py:314,:481` | test_suite_migration_v10.py:372-376; test_suite_storage.py:314-331,481-513 | AC-24/21/23 | `.replace(b"\r\n", b"\n")` before blob sha1; trim oracle asserts stored id; corrupt oracle asserts `name`/`criteria_json`/`updated_at` unchanged | edits present since `0d3ca18b1`; read at HEAD | raw-bytes hash, exception-only oracle | corroborated |
## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q` (cwd `services/agent-orchestrator`) | HEAD `3ff9069b7` | not executed | blocked: seat bash grant is read-only git; no gate/test-runner tool loaded | QA `run_call_00_AkMdpjmYokaUPJiXSpu77357` @ e063aee45 | unverified by this seat |
| 14-file AC-24 pins pytest (cwd `services/agent-orchestrator`) | HEAD `3ff9069b7` | not executed | blocked: same grant gap | QA `run_call_01_um2q2gFEqCyade2o0fLm5462` @ e063aee45 | unverified by this seat |
| `python -m ruff check app tests` | HEAD `3ff9069b7` | not executed | blocked: same grant gap | QA/developer/reviewer exit-0 reports | unverified by this seat |
| `python scripts/check_layers.py` | HEAD `3ff9069b7` | not executed | blocked: same grant gap | QA/developer/reviewer exit-0 reports | unverified by this seat |
| `git diff --name-only 9b132ed59 HEAD -- <8 F-106/gate paths>` | HEAD `3ff9069b7` | 2026-12-23 | exit 0; only `docs/intel/_gates.json` | no | yes: F-106 code/tests = QA-tested bytes |
| `git status --porcelain -- <8 paths>` | HEAD `3ff9069b7` | 2026-12-23 | empty, exit 0 | no | yes |
## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | F-106 gate evidence recorded green | `_evidence.json` at HEAD: `white_box: false`, `2026-12-23T11:31:15.284Z`, 30-command run failed on `npx tsc --noEmit -p apps/desktop-ui/tsconfig.json` (TypeScript missing) and settings exact-file pytest; no F-106 command in run; QA receipts only in report text | qa-engineer | run declared `white_box_scopes.M-002/F-106` at HEAD `3ff9069b7` through ai-kit-gate to record fresh `white_box: true` |
| M2 | evidence-auditor reproduces 18 / 96 / ruff / check_layers | no execution capability this session (bash git-only; no ai-kit-gate/test_runner tool) | software-project-manager | grant ai-kit-gate to evidence-auditor or publish fresh qa-engineer receipts at `3ff9069b7` |
<verdict>Changes-requested</verdict>
<confidence>medium</confidence>
<structured_summary>
<key_findings><item>C1-C6: all corroborated (QA fresh receipts at 9b132ed59/e063aee45; bytes identical at HEAD 3ff9069b7; oracles read and discriminate); zero reproduced because this seat has no execution grant.</item><item>M1/M2: F-106 _evidence.json white_box=false at 2026-12-23T11:31:15.284Z (failed npx tsc + settings exact-file pytest; no F-106 command in run); re-run owed to software-project-manager.</item></key_findings>
<artifacts_produced><item>docs/modules/M-002-core-storage/_features/F-106-suite-storage-v9/evidence-audit/09-evidence-audit-report.md</item></artifacts_produced>
</structured_summary>
<blockers><blocker><code>NEED_ENVIRONMENT</code><description>Missing execution grant: evidence-auditor bash is git read-only and no ai-kit-gate/test_runner tool is loaded, so the four claimed commands cannot be re-run and F-106 white_box evidence stays false. Next: software-project-manager grants ai-kit-gate, or has qa-engineer run the exact-file commands `pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q` and the 14-file AC-24 pins at HEAD 3ff9069b7, so _evidence.json records white_box:true.</description><route_to>software-project-manager</route_to><observable_change>none</observable_change><check>ai-kit-gate --scope white_box → white_box=false at 2026-12-23T11:31:15.284Z (failed: npx tsc --noEmit -p apps/desktop-ui/tsconfig.json; pytest settings exact-file command); F-106 declared commands not in run; evidence-auditor has no runner grant</check></blocker></blockers>
</verdict_envelope>
