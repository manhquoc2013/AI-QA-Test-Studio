---
feature-id: M-002
stage: engineering-qa-engineer-wave-1
agent: engineering-qa-engineer
verdict: Pass
wave: 1
last-updated: 2026-11-30T06:20:00Z
---
| AC | Observable check (input that turns it red) | § | Test |
|---|---|---|---|
| AC-1 | 8 concurrent bumps via queue.submit → counter==8, no lost update | §13 | test_f005_single_writer_queue::test_ac1_queue_serializes_concurrent_writes_no_lost_update |
| AC-2 | save trace: test_cases INSERT, no rebuild/optimize; control ops issue them | §13 | test_f005_single_writer_queue::test_ac2_write_path_never_rebuilds_or_optimizes_fts5 |
| AC-3 | two 15-case batches → 30 rows, all UNBOUND, 2nd save ok | §3, §11 | test_f005_single_writer_queue::test_ac3_consecutive_batches_15_cases_each_all_persist |
| AC-4 | 500 cases + concurrent write/read → no errors, reads ≥500, final 525 | §12, §4.1 | test_f005_single_writer_queue::test_ac4_concurrent_batch_write_and_read_on_500_cases |
| AC-5 | DROP fts table → rebuild raises; next batch write persists 4 rows | §13 | test_f005_single_writer_queue::test_ac5_fts_rebuild_failure_does_not_block_batch_write |
| AC-6 | 9 §4.1 tables exactly (shadow excluded); re-init ok | §4.1 | test_f006_sqlite_schema::test_ac6_initialize_creates_exactly_9_tables_and_is_idempotent |
| AC-7 | journal_mode=wal, synchronous=1, foreign_keys=1, busy_timeout=5000 | §4.1 | test_f006_sqlite_schema::test_ac7_connection_pragmas_wal_normal_fk_on_busy_timeout |
| AC-8 | chunk_id/project_id UNINDEXED; tokenize unicode61 remove_diacritics 2 | §4.1 | test_f006_sqlite_schema::test_ac8_fts5_tokenizer_unicode61_remove_diacritics_2_and_unindexed_columns |
| AC-9 | 4 §4.1 indexes; index_info columns match declarations | §4.1 | test_f006_sqlite_schema::test_ac9_four_indexes_exist_as_declared |
| AC-10 | missing scenario_id → IntegrityError; 0 rows for that id | §4.1 | test_f006_sqlite_schema::test_ac10_foreign_key_rejects_missing_scenario_and_writes_nothing |
| AC-11 | project delete → chain rows gone; case delete → run kept, case_id NULL | §4.1 | test_f006_sqlite_schema::test_ac11_cascade_delete_chain_and_run_case_set_null |
| AC-12 | defaults: 'playwright-python', 0, ('UNBOUND','VERIFIED','PENDING') | §4.1 | test_f006_sqlite_schema::test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero |
| AC-13 | §4.2 example: exact parent links, 4 ISO payload keys, BOUND→UNBOUND | §3, §4.2, §11 | test_f007_repository_sop::test_ac13_save_artifact_links_and_unbound_status |
| AC-14 | no steps / test_type smoke → ValidationError; 0 rows | §3, §4.2 | test_f007_repository_sop::test_ac14_invalid_case_missing_steps_or_bad_test_type_rejected_nothing_written |
| AC-15 | json dump == source for all §4.2 fields | §4.2 | test_f007_repository_sop::test_ac15_example_artifact_roundtrip_preserves_all_fields |
| AC-16 | stored review_flag == ASSUMPTION_NEEDS_REVIEW / VERIFIED | §3, §4.3, §12 | test_f007_repository_sop::test_ac16_review_flag_persists_verified_and_assumption_needs_review |
| AC-17 | 'Tài khoản…' matches 'tai khoan' + rank; miss → [] | §3, §4.1 | test_f007_repository_sop::test_ac17_fts5_match_rank_and_diacritic_insensitive |
| AC-18 | 2 stories/3 scenarios/6 cases: exact id sets + parent links | §11 | test_f007_repository_sop::test_ac18_load_tree_reconstructs_hierarchy_exactly |
| AC-19 | binding default UNBOUND; invalid → ValidationError | §4.1, §4.3 | test_f007_repository_sop::test_ac19_binding_status_and_review_flag_enums_and_defaults |
## What ran — pytest -q tests/acceptance/test_f005_single_writer_queue.py tests/acceptance/test_f006_sqlite_schema.py tests/acceptance/test_f007_repository_sop.py (workdir services/agent-orchestrator)
exit 2: 3 collection errors, 0 passed, 0 skipped — ModuleNotFoundError: No module named 'app' (expected pre-dev red). Receipt run_call_01_CrJa6VCd95AsTmJqZ7e48029.
## Acceptance map — qa/acceptance-map.json: 19 entries (recounted)
## Failures
Expected wave-1 red: 3 files error at import (implementation absent); 19 oracles authored, none executed. Input to backend-developer-wave-1.
## Gaps
Assumed seams: app.storage.{open_connection,initialize_schema}; app.repository.queue.SingleWriterQueue.submit(fn,*args); app.repository.fts.rebuild_fts/optimize_fts.
app.repository.repo.Repository.{save_artifact(SopArtifact),load_tree,search_chunks}; app.models.sop.{SopArtifact,Story,Scenario,TestCase,TestStep,AutomationRef}; §4.2 key test_cases.
Design must conform or QA adjusts in wave 2. AC-1 red is probabilistic (8 racing threads); green deterministic. AC-4 overlap is thread-timed; asserts deterministic.
## Verdict
Pass (wave 1): 19/19 ACs mapped to runnable, non-tautological oracles; artifacts current; red run is expected pre-dev evidence.
