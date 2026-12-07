---
feature-id: M-002
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 2
last-updated: 2026-12-07
---
# QA Report — wave 2 (re-verification against the committed final layout)

## Commit binding

This re-verification run binds to commit `ef5f0b613` — "test(m-002): move acceptance suite to tests/test/acceptance — final anchor-gate layout (byte-identical relocation, QA wave-2 receipts 13+19 green)" — landed together with the wave-2 validation candidate `13c2bc704`. The relocation is committed; the worktree equals HEAD for every layout file (only this report was pending). Nothing was restructured in this run — verified only.

## 1. Final layout on disk — verified

- `services/agent-orchestrator/tests/test/acceptance/`: `spec_data.py` (5104 B), `test_f005_single_writer_queue.py` (6489 B), `test_f006_sqlite_schema.py` (7771 B), `test_f007_repository_sop.py` (7282 B) — all four present, byte sizes identical to the pre-move originals.
- `services/agent-orchestrator/tests/acceptance/`: no `.py` remains (only `__pycache__/`) → pytest cannot double-collect.
- `qa/acceptance-map.json`: 19 entries; all 19 `file` values use the `services/agent-orchestrator/tests/test/acceptance/` prefix (grep: 19 new-prefix, 0 old-prefix); `ac_id`/`test_name` verbatim; `AC-12` `due_stage: engineering-code-reviewer` unchanged; valid JSON.
- `git status --short` (tests/ + qa/): clean except this report (previous copy archived by the machine, rewritten here). No other files changed.

## 2. Wave-2 battery at final paths — fresh receipts

cwd `D:\Works\Tools\AI-QA-Test-Studio`; direct runner, exact files, run once per battery.

| Battery | Exact files | Receipt | Result |
|---|---|---|---|
| Unit | `tests/test/test_storage.py`, `tests/test/test_sop_models.py` | `run_call_00_EFfnVSNcKfZn2pjADVvG9570` | **13 passed**, exit 0 |
| Acceptance | `tests/test/acceptance/test_f005_single_writer_queue.py`, `tests/test/acceptance/test_f006_sqlite_schema.py`, `tests/test/acceptance/test_f007_repository_sop.py` | `run_call_01_6UDUISN2lA95GSsybjum0897` | **19 passed**, exit 0 |

Earlier receipts on the pre-commit tree (`run_call_00_SZf2sBAqinvQSBSJHdEa7498` = 13, `run_call_01_DDow2EsjwkW4UXaMnIcI2819` = 19) match; the receipts above are the fresh, HEAD-bound ones.

## 3. Per-AC results (from the acceptance map, 19/19)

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

## 4. Findings against the QA-w1 oracles

- **None.** No test-logic changes; all 19 oracles pass at the committed final paths.
- **Note (pre-existing, cosmetic, grounded):** the acceptance run emits one `PytestCollectionWarning` at `app/schemas/sop_models.py:32` — `class TestCase(BaseModel)` (line read directly; the class is a pydantic model whose name looks like a test class, so pytest skips collecting it). Expected behaviour, not a failure, unrelated to the relocation.
- **No failure attributable to the move** — nothing was fixed; both batteries are green exactly as committed.

## Verdict — Pass

Final layout verified at HEAD `ef5f0b613`; both batteries green at the final paths (13 unit + 19 acceptance, exit 0); acceptance map consistent with 19 mapped ACs; no files changed beyond this report.
