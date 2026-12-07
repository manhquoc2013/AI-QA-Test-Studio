---
feature-id: M-002
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 2
last-updated: 2026-12-07
---
# QA Report — wave 2 (final test layout / acceptance relocation verification)

Validation revision: `f72e5835f31f70063c9d7e4e9fc6d8a11ae1c0b7` (handed over; dev wave-1 delivery committed).

## Scope

Wave-2 verification of the FINAL test layout the machine anchor gate forced:

1. Relocate the four QA-owned acceptance files to `services/agent-orchestrator/tests/test/acceptance/`, byte-identically, old copies removed — per `docs/modules/M-002-core-storage/dev/05-dev-w1-core-storage-w1-test-restructure-recovery.md`.
2. Re-prefix every `file` value in `qa/acceptance-map.json` (19 entries).
3. Re-run both batteries once at the final paths and record receipts.

## 1. Acceptance file relocation — byte-identical

| File | Old path | New path | Bytes (pre == post) |
|---|---|---|---|
| spec_data.py | tests/acceptance/ | tests/test/acceptance/ | 5104 |
| test_f005_single_writer_queue.py | tests/acceptance/ | tests/test/acceptance/ | 6489 |
| test_f006_sqlite_schema.py | tests/acceptance/ | tests/test/acceptance/ | 7771 |
| test_f007_repository_sop.py | tests/acceptance/ | tests/test/acceptance/ | 7282 |

Method and evidence:

- `apply_patch` pure rename (`Move to`, no hunks) — the tool copies the original bytes untouched; no content round-trip was involved.
- Byte sizes before and after the move are identical for all four files (table above).
- Full content re-read before and after: identical for all four files.
- Pre-move `git status --short` showed the four old copies unmodified versus HEAD (worktree bytes == committed bytes).
- Post-move `git status --short -- services/agent-orchestrator/tests/` shows exactly the four deletions plus the new directory; the old directory retains only `__pycache__/` — no `.py` files remain, so pytest cannot double-collect.

## 2. Acceptance map update

- 19/19 `file` values re-prefixed: `services/agent-orchestrator/tests/acceptance/` → `services/agent-orchestrator/tests/test/acceptance/` (single substring replacement, 19 replacements).
- Structure untouched: 19 `ac_id` entries, all `test_name` values verbatim, `AC-12` `due_stage: engineering-code-reviewer` unchanged. A substring-only edit inside string literals preserves JSON validity by construction.
- grep verification: new prefix = 19 matches in `acceptance-map.json`; old prefix = 0 matches in the map.
- Note (intentional, non-blocking): three old-prefix strings remain in `qa/07-qa-report-w1.md` — that is the historical record of the wave-1 execution paths and is left unchanged per wave-2 scope.

## 3. Wave-2 battery at final paths — run once

cwd: `D:\Works\Tools\AI-QA-Test-Studio` (workspace root). Exact affected files, direct runner (see note below).

| Battery | Exact files | Receipt | Result |
|---|---|---|---|
| Unit | `tests/test/test_storage.py`, `tests/test/test_sop_models.py` | `run_call_00_SZf2sBAqinvQSBSJHdEa7498` | **13 passed**, exit 0 |
| Acceptance | `tests/test/acceptance/test_f005_single_writer_queue.py`, `tests/test/acceptance/test_f006_sqlite_schema.py`, `tests/test/acceptance/test_f007_repository_sop.py` | `run_call_01_DDow2EsjwkW4UXaMnIcI2819` | **19 passed**, exit 0 |

Baseline comparison (wave-1 receipts, same files at pre-move paths):

- Unit: `run_call_7d70a1b830b24040b5fa83e0` = 13 passed → wave 2 = 13 passed. Matched.
- Acceptance: `run_call_dd430ea2426a48faa91779b9` = 19 passed → wave 2 = 19 passed. Matched.

No failure attributable to the move; nothing needed repair.

## 4. Per-AC results (from the acceptance map, 19/19)

All 19 mapped oracles collected and passed at the final paths:

| ac_id | test_name | Result |
|---|---|---|
| AC-1 | test_ac1_queue_serializes_concurrent_writes_no_lost_update | passed |
| AC-2 | test_ac2_write_path_never_rebuilds_or_optimizes_fts5 | passed |
| AC-3 | test_ac3_consecutive_batches_15_cases_each_all_persist | passed |
| AC-4 | test_ac4_concurrent_batch_write_and_read_on_500_cases | passed |
| AC-5 | test_ac5_fts_rebuild_failure_does_not_block_batch_write | passed |
| AC-6 | test_ac6_initialize_creates_exactly_9_tables_and_is_idempotent | passed |
| AC-7 | test_ac7_connection_pragmas_wal_normal_fk_on_busy_timeout | passed |
| AC-8 | test_ac8_fts5_tokenizer_unicode61_remove_diacritics_2_and_unindexed_columns | passed |
| AC-9 | test_ac9_four_indexes_exist_as_declared | passed |
| AC-10 | test_ac10_foreign_key_rejects_missing_scenario_and_writes_nothing | passed |
| AC-11 | test_ac11_cascade_delete_chain_and_run_case_set_null | passed |
| AC-12 | test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero (due_stage: engineering-code-reviewer) | passed |
| AC-13 | test_ac13_save_artifact_links_and_unbound_status | passed |
| AC-14 | test_ac14_invalid_case_missing_steps_or_bad_test_type_rejected_nothing_written | passed |
| AC-15 | test_ac15_example_artifact_roundtrip_preserves_all_fields | passed |
| AC-16 | test_ac16_review_flag_persists_verified_and_assumption_needs_review | passed |
| AC-17 | test_ac17_fts5_match_rank_and_diacritic_insensitive | passed |
| AC-18 | test_ac18_load_tree_reconstructs_hierarchy_exactly | passed |
| AC-19 | test_ac19_binding_status_and_review_flag_enums_and_defaults | passed |

## 5. Findings against the QA-w1 oracles

- **None.** No test-logic changes were made; all 19 wave-1 oracles execute green from the final layout.
- **Note (pre-existing, cosmetic):** the acceptance run emits one `PytestCollectionWarning` at `app/schemas/sop_models.py:32` — pytest cannot collect pydantic model class `TestCase` because it defines `__init__`. Cosmetic only (the class is a schema model, not a test); present in the delivered code, unrelated to the move.
- **Note (runner mechanism):** the gate's `test_runner` accepts only a direct runner, so the battery ran as `pytest <exact files> -q` (pytest 9.2.0, console script of the workspace Python) rather than `python -m pytest`. Same exact files, same interpreter environment as the wave-1 runs — evidenced by successful `app.*` import collection and identical counts; `python` (not `python3`) is the environment interpreter per AGENTS.md.

## Verdict — Pass

Wave-2 relocation is byte-identical, the acceptance map points at the final layout with every `ac_id`/`test_name`/`due_stage` preserved, and both batteries are green at the final paths (13 unit + 19 acceptance, exit 0), matching the wave-1 baselines.
