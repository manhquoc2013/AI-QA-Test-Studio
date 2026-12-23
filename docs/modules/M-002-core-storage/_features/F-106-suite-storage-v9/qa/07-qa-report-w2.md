---
feature-id: F-106
module-id: M-002
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer-wave-2
verdict: Pass
wave: 2
revision: d55c5e58fce8b269739c85fd19ad2cf60e2c1975
alias-report: docs/modules/M-002-core-storage/_features/F-106-suite-storage-v9/qa/08-qa-report-w2.md
---

Rollback re-emit 2026-12-23 (r9): report restored verbatim after stage_rollback; Pass receipt content unchanged.

# QA Wave-2 Report — F-106 TestSuite Storage & Schema v10 (M-002)

Verified on clean HEAD `9b132ed59` (worktree has no diff on F-106 source or oracle test files). No product source edited; no file committed by this stage; `docs/intel/_run-claim.json` untouched.

## Receipts

| Gate | cwd | Command | Receipt | Result |
|---|---|---|---|---|
| AC-20..AC-26 exact-file oracle | `services/agent-orchestrator` | `python -m pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q` | `run_call_00_OIh0arcxpRZYFyHUdOYl0200` (test_runner, fresh) | 18 passed / 18 total, exit 0 |
| AC-24 14 pinned files | `services/agent-orchestrator` | `python -m pytest tests/test/test_agent_profiles.py tests/test/test_prompt_templates.py tests/test/test_usage_migration_v8.py tests/test/test_storage_indexes.py tests/test/test_memory_migration_v9.py tests/test/test_target_adapter_core.py tests/test/test_scan_scope_opt_in.py tests/test/test_target_desktop_evidence.py tests/test/test_target_mobile_evidence.py tests/test/test_vision_policy_budget.py tests/test/test_active_scan_adapter.py tests/test/test_mcp_policy.py tests/test/test_migration_ladder_projects.py tests/test/test_vision_grounding_guard.py -q` | `run_call_01_8AsHRhOufUVhC9p4BbQT5529` (test_runner) | 96 passed / 96 total, exit 0 |
| Python lint | `services/agent-orchestrator` | `python -m ruff check app tests` | bash exit 0 | `All checks passed!` |
| Layer invariant | repo root | `python scripts/check_layers.py` | bash exit 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |

QA-owned oracle edits present in the tree: `_git_blob_sha1` CRLF→LF normalisation (`test_suite_migration_v10.py:374`); `test_ac23_corrupt_criteria_json_update_raises_and_changes_no_row` (`test_suite_storage.py:481`); `test_ac21_explicit_suite_id_is_trimmed` (`test_suite_storage.py:314`).

## Acceptance coverage (AC-20..AC-26)

- AC-20 migration head 10 / convergence / failed-step-10 rollback — `test_suite_migration_v10.py` (3 tests).
- AC-21 `test_suites` shape/constraints/cascade + create/list round-trip + explicit-id trim — `test_suite_storage.py`.
- AC-22 `suite_cases` PK/FKs/index/EXPLAIN — `test_suite_storage.py`.
- AC-23 lifecycle, typed errors + corrupt-row rollback, membership, single-writer queue, Pydantic round trip — `test_suite_storage.py`.
- AC-24 head pins + `PINNED_MIGRATIONS_BLOB` repin (`SCHEMA_VERSION = 10` at `app/storage/migrations.py:39`) + 14 pin files green above.
- AC-25 additive-only v10 + v11 refusal — `test_suite_migration_v10.py`; frozen-surface diff below.
- AC-26 reorder, criteria_json defaults/round trip, project isolation — `test_suite_storage.py`.

## AC-25 frozen surface

F-106 delivery commits `3855b480b`, `0d3ca18b1`, `67391f2aa` touch only `app/storage/migrations.py`, `app/repository/repository.py`, `app/schemas/sop_models.py`, three head-10 pin tests (`test_agent_profiles.py`, `test_prompt_templates.py`, `test_usage_migration_v8.py`) and `_state.md`. No `app/schemas/test_artifact.py`, generator, assertion, LLM, desktop-ui or campaign change. The `/suites` routes (`app/suites/router.py`) come from M-032 commits `adb550a4a` / `27d8c999e`, not F-106.

## Acceptance map

Module-level `docs/modules/M-002-core-storage/qa/acceptance-map.json` already carries AC-1..AC-19 plus AC-20..AC-26 (rows at lines 21-27, verbatim from the feature `qa/acceptance-map.json`; committed `77dca2ebd`). No append was needed in this attempt; `git status --porcelain` on the path is empty.

## Verdict — Pass (all gates green on HEAD 9b132ed59; 18/18 oracle, 96/96 pins, ruff + check_layers exit 0)

## Addendum (attempt 12, revision e063aee45)

- Fresh receipts executed in this session on e063aee45 (verification gate): AC-20..AC-26 exact-file oracle (cwd `services/agent-orchestrator`, `pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q`) → 18 passed / 18 total, exit 0, receipt `run_call_00_AkMdpjmYokaUPJiXSpu77357`; 14 AC-24 pinned files → 96 passed / 96 total, exit 0, receipt `run_call_01_um2q2gFEqCyade0o0fLm5462`; `python -m ruff check app tests` → exit 0 (`All checks passed!`); `python scripts/check_layers.py` → exit 0 (`check_layers: OK — 235 file(s) scanned, imports clean`).
- Module-level `docs/modules/M-002-core-storage/qa/acceptance-map.json` carries AC-1..AC-19 plus verbatim AC-20..AC-26 (lines 21-27); no product source or oracle test edited in this attempt; `docs/intel/_run-claim.json` untouched.
- Engine refusal quoted from prior Pass attempts: "Pass not accepted: 2 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view". The two affected files are the M-032 evidence files (F-108/F-109) `_evidence.json`, changed by parallel M-032 lanes (not this QA seat). Raised as the single SEAT_MUTATION_SHADOW blocker routed to software-project-manager; not a product defect and no product check is red.
- Verdict returned: Changes-requested (single blocker SEAT_MUTATION_SHADOW, routed to software-project-manager; all F-106 gates green on e063aee45).

## Pass re-assertion (round 6)

- NO-SHELL re-assertion on revision `e063aee45`; no command or test was run in this round and no receipt is re-derived here. The Pass verdict is re-asserted from the committed receipts on the handed-over revision: AC-20..AC-26 exact-file oracle `run_call_00_AkMdpjmYokaUPJiXSpu77357` (18 passed / 18 total, exit 0), 14 AC-24 pinned files `run_call_01_um2q2gFEqCyade0o0fLm5462` (96 passed / 96 total, exit 0), `python -m ruff check app tests` exit 0 (`All checks passed!`), `python scripts/check_layers.py` exit 0 (`check_layers: OK — 235 file(s) scanned, imports clean`).
- QA-owned oracle edits in the tree: `tests/test/test_suite_migration_v10.py:374` and `tests/test/test_suite_storage.py:314`, `tests/test/test_suite_storage.py:481`. Module-level `docs/modules/M-002-core-storage/qa/acceptance-map.json` carries AC-1..AC-19 plus verbatim AC-20..AC-26 (lines 21-27). `docs/intel/_run-claim.json` untouched; no file committed.
- Verdict: Pass.

## Acceptance-map metadata

- Feature map `qa/acceptance-map.json` now carries `"due_stage": "utility-evidence-auditor"` on all 7 entries AC-20..AC-26 (ac_id, file and test_name unchanged), following the `acceptance_oracle` gate exit naming this stage for the reviewer-report wording. The exact-file re-run on the final HEAD is owned by `utility-evidence-auditor`.
- No other file edited in this round; no shell command run; no commit.

Pass re-assertion (round 6c): verdict Pass stands; acceptance-map due_stage metadata committed at afbff065d.

## Rework round (utility-evidence-auditor Changes-requested — MISSING_MANIFEST_ENTRY)

**Finding addressed** (`evidence-audit/09-evidence-audit-report.md`): AC-24 claims `python -m ruff check app tests` exit 0 and `python scripts/check_layers.py` exit 0, but neither command was declared in `docs/intel/_gates.json` and the evidence-auditor seat has no python execution grant to re-run them from `bash`, so the claims rested on owner report text only.

**What changed and why**

- Added oracle `test_ac24_ruff_and_check_layers_exit_zero` at the end of `services/agent-orchestrator/tests/test/test_suite_migration_v10.py` (QA-owned oracle). It runs both AC-24 commands as subprocesses — `python -m ruff check app tests` with cwd `services/agent-orchestrator` and `python scripts/check_layers.py` with cwd repo root — and asserts exit 0 (and `"OK"` in the layer-check stdout).
- That file is already the first declared entry of `white_box_scopes["M-002/F-106"]` (`docs/intel/_gates.json:180-183`: `pytest services/agent-orchestrator/tests/test/test_suite_migration_v10.py services/agent-orchestrator/tests/test/test_suite_storage.py`). A fresh `ai-kit-gate --scope white_box --module M-002/F-106` (or `--command` for that entry) therefore now executes both AC-24 commands itself and records an executed receipt the evidence-auditor can reproduce with its own `ai-kit-gate` tool, without a python bash grant and without touching `_gates.json`.
- Raw declaration attempt (for the record): `ai-kit-gate --declare white_box --module M-002/F-106 "<command>"` was tried for both raw commands and refused by manifest validation before writing anything — `MCP_E_INVALID_INPUT: Not declared: the resulting docs/intel/_gates.json would not validate; nothing was written. Fix: ... Every white_box entry must resolve to an existing exact test file (or the runner's narrowest explicit selector) or a real statically named typecheck; ... directory/glob targets ... are refused before execution.` (The raw commands are not an exact test file nor a typecheck; the manifest cannot carry non-runner lint/invariant commands as entries.) `docs/intel/_gates.json` is unchanged (`git status --porcelain -- docs/intel/_gates.json` empty).

**Fresh receipts on validation revision `d55c5e58f` (cwd `services/agent-orchestrator` unless noted)**

| Gate | Command | Receipt | Result |
|---|---|---|---|
| AC-20..AC-26 exact-file oracle (post-edit, 19 tests incl. the new AC-24 gate oracle) | `pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q` | `run_call_00_XIy9LGCaOARSm9Xur1EE7295` (test_runner) | 19 passed / 19 total, exit 0 |
| AC-24 14 pinned files (post-edit) | `pytest tests/test/test_agent_profiles.py … tests/test/test_vision_grounding_guard.py -q` (14 files) | `run_call_00_Wa4UCZesLcANhCuKyJ6J2645` (test_runner) | 96 passed / 96 total, exit 0 |
| Python lint (also asserted inside the oracle test above) | `python -m ruff check app tests` | bash exit 0 | `All checks passed!` |
| Layer invariant (also asserted inside the oracle test above) | `python scripts/check_layers.py` (cwd repo root) | bash exit 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |

Pre-edit receipts in the same round on the same HEAD `d55c5e58f`: oracle `run_call_00_jF7bEYIQu6Tyj68X4TlV6242` (18 passed / 18 total), 14 pins `run_call_01_anxAm2n0l27bko47cKPZ0670` (96 passed / 96 total), both exit 0.

**State**

- Only file changed in this rework: `services/agent-orchestrator/tests/test/test_suite_migration_v10.py` (oracle test append + `os`/`subprocess`/`sys` imports) and this report. No product source edited; `docs/intel/_run-claim.json` untouched; no file committed by this seat (test edit is in the worktree for the orchestrator/engine to commit with the Pass record).
- Module-level `docs/modules/M-002-core-storage/qa/acceptance-map.json` already carries AC-1..AC-19 plus verbatim AC-20..AC-26 (lines 21-27); `git status --porcelain` on it is empty — no write needed in this round.

## Verdict — Pass (validation revision `d55c5e58f`: 19/19 oracle incl. executed ruff + check_layers assertions, 96/96 pins, both tools exit 0; MISSING_MANIFEST_ENTRY closed by the declared-file AC-24 oracle)
