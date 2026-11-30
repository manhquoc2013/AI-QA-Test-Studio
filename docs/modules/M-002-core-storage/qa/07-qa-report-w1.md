---
feature-id: M-002
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 1
last-updated: 2026-11-30
---
## What ran
- `pytest services/agent-orchestrator/tests/acceptance/test_f005_single_writer_queue.py services/agent-orchestrator/tests/acceptance/test_f006_sqlite_schema.py services/agent-orchestrator/tests/acceptance/test_f007_repository_sop.py -q` (repo root) → exit 0 — `19 passed, 1 warning in 0.47s` (receipt run_call_00_q7SiwriUMICrSfPnCtxC3676).
- AC-9 fix this wave: test_f006_sqlite_schema.py:68 `_index_columns` reads `r[2]` (index_info (seqno,cid,name)); asserts pin names.
## Acceptance map
- `qa/acceptance-map.json` — 19 entries (AC-1..AC-19), case total 19 recomputed; executed 19 passed / 0 failed / 0 skipped.
## Oracle map — per AC: check · § · pytest target
| AC | Observable check (red input) | § | File::test |
| --- | --- | --- | --- |
| AC-1 | 8 concurrent counter RMW ops: counter==8, no lost update | §13 | test_f005_single_writer_queue.py::test_ac1_queue_serializes_concurrent_writes_no_lost_update |
| AC-2 | SQL trace: test_cases INSERT, no FTS5 rebuild/optimize; control issues them | §13 | test_f005_single_writer_queue.py::test_ac2_write_path_never_rebuilds_or_optimizes_fts5 |
| AC-3 | two 15-case batches: COUNT==30, all 'UNBOUND' | §3, §11 | test_f005_single_writer_queue.py::test_ac3_consecutive_batches_15_cases_each_all_persist |
| AC-4 | 500 seeded + 25 written, concurrent reads: no errors, reads>=500, COUNT==525, busy_timeout==5000 | §12, §4.1 | test_f005_single_writer_queue.py::test_ac4_concurrent_batch_write_and_read_on_500_cases |
| AC-5 | fts table dropped → rebuild_fts raises; next batch persists (COUNT==4) | §13 | test_f005_single_writer_queue.py::test_ac5_fts_rebuild_failure_does_not_block_batch_write |
| AC-6 | exactly 9 §4.1 tables; re-init idempotent | §4.1 | test_f006_sqlite_schema.py::test_ac6_initialize_creates_exactly_9_tables_and_is_idempotent |
| AC-7 | journal_mode 'wal', synchronous 1 (NORMAL), foreign_keys 1, busy_timeout 5000 | §4.1 | test_f006_sqlite_schema.py::test_ac7_connection_pragmas_wal_normal_fk_on_busy_timeout |
| AC-8 | tokenize 'unicode61 remove_diacritics 2'; chunk_id/project_id UNINDEXED | §4.1 | test_f006_sqlite_schema.py::test_ac8_fts5_tokenizer_unicode61_remove_diacritics_2_and_unindexed_columns |
| AC-9 | 4 §4.1 indexes; index_info names scenario_id/binding_status/last_run_status/project_id+created_at | §4.1 | test_f006_sqlite_schema.py::test_ac9_four_indexes_exist_as_declared |
| AC-10 | missing scenario_id insert → IntegrityError, COUNT==0 | §4.1 | test_f006_sqlite_schema.py::test_ac10_foreign_key_rejects_missing_scenario_and_writes_nothing |
| AC-11 | DELETE project cascades all 7 child tables; DELETE case → run kept, case_id NULL, patch cascaded | §4.1 | test_f006_sqlite_schema.py::test_ac11_cascade_delete_chain_and_run_case_set_null |
| AC-12 | defaults read back: 'playwright-python', token_estimate 0, ('UNBOUND','VERIFIED','PENDING') | §4.1 | test_f006_sqlite_schema.py::test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero |
| AC-13 | rows link story→scenario→case; submitted 'BOUND' persists 'UNBOUND' | §3, §4.2, §11 | test_f007_repository_sop.py::test_ac13_save_artifact_links_and_unbound_status |
| AC-14 | missing steps or bad test_type → ValidationError, COUNT==0 | §3, §4.2 | test_f007_repository_sop.py::test_ac14_invalid_case_missing_steps_or_bad_test_type_rejected_nothing_written |
| AC-15 | §4.2 example round-trip preserves preconditions/test_data/steps/postconditions/automation_ref/title/objective | §4.2 | test_f007_repository_sop.py::test_ac15_example_artifact_roundtrip_preserves_all_fields |
| AC-16 | review_flag 'ASSUMPTION_NEEDS_REVIEW' and 'VERIFIED' persist per case | §3, §4.3, §12 | test_f007_repository_sop.py::test_ac16_review_flag_persists_verified_and_assumption_needs_review |
| AC-17 | MATCH 'tai khoan' hits 'Tài khoản', rank not None; no-term → [] | §3, §4.1 | test_f007_repository_sop.py::test_ac17_fts5_match_rank_and_diacritic_insensitive |
| AC-18 | exact story/scenario/case id sets + parent links, no re-parenting | §11 | test_f007_repository_sop.py::test_ac18_load_tree_reconstructs_hierarchy_exactly |
| AC-19 | enums {UNBOUND,BOUND} default UNBOUND; {VERIFIED,ASSUMPTION_NEEDS_REVIEW}; invalid → ValidationError | §4.1, §4.3 | test_f007_repository_sop.py::test_ac19_binding_status_and_review_flag_enums_and_defaults |
## Failures
None — exit 0.
## Gaps
None — 19/19 ACs have a runnable, non-tautological oracle in the 3 mapped files, collected by pytest.
## Verdict — Pass (wave-1 oracle authored; 19/19 executed green)
