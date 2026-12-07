---
feature-id: M-002
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 2
last-updated: 2026-12-07
revision: a4380e916fedcb8d391155515fbc809fa7777996
---
## Binding note
This wave-2 re-verification is bound to revision `a4380e916` (current HEAD at run time;
`git log -1 --format=%h` → a4380e916). The report is committed by the lane's record
step — this attempt runs no git add/commit.

## What ran (once, at the final committed layout)
cwd `D:\Works\Tools\AI-QA-Test-Studio` (workspace root); direct runner `pytest`, exact files.

| Battery | Command | Receipt | Result |
| --- | --- | --- | --- |
| Unit | `pytest services/agent-orchestrator/tests/test/test_storage.py services/agent-orchestrator/tests/test/test_sop_models.py -q` | run_call_00_qJDJbgQgJ0Z6R3OsitW97718 | 13 passed, exit 0 |
| Acceptance | `pytest services/agent-orchestrator/tests/test/acceptance/test_f005_single_writer_queue.py services/agent-orchestrator/tests/test/acceptance/test_f006_sqlite_schema.py services/agent-orchestrator/tests/test/acceptance/test_f007_repository_sop.py -q` | run_call_00_sgRF5xzAZMnnqziiGvhS0964 | 19 passed, exit 0 |

The acceptance run prints the same `PytestCollectionWarning` seen since wave 1
(sop_models.py:32 — `TestCase` has an `__init__` constructor, so pytest skips
collecting it as a test class): 19 passed, 1 warning. No new warning introduced.

## Final-layout verification
- The four acceptance files exist only at `services/agent-orchestrator/tests/test/acceptance/`
  (spec_data.py, test_f005_single_writer_queue.py, test_f006_sqlite_schema.py,
  test_f007_repository_sop.py); the old `services/agent-orchestrator/tests/acceptance/`
  directory holds no copies, so pytest cannot double-collect.
- `qa/acceptance-map.json`: 19 entries, every `file` value under
  `services/agent-orchestrator/tests/test/acceptance/`, valid JSON; ac_id, test_name and
  due_stage unchanged. Verified read-only this attempt — map edits are outside this
  dispatch's boundary.

## Per-AC results (19 entries from qa/acceptance-map.json)
| ac_id | test_name | file | due_stage | result |
| --- | --- | --- | --- | --- |
| AC-1 | test_ac1_queue_serializes_concurrent_writes_no_lost_update | test_f005_single_writer_queue.py | — | Passed |
| AC-2 | test_ac2_write_path_never_rebuilds_or_optimizes_fts5 | test_f005_single_writer_queue.py | — | Passed |
| AC-3 | test_ac3_consecutive_batches_15_cases_each_all_persist | test_f005_single_writer_queue.py | — | Passed |
| AC-4 | test_ac4_concurrent_batch_write_and_read_on_500_cases | test_f005_single_writer_queue.py | — | Passed |
| AC-5 | test_ac5_fts_rebuild_failure_does_not_block_batch_write | test_f005_single_writer_queue.py | — | Passed |
| AC-6 | test_ac6_initialize_creates_exactly_9_tables_and_is_idempotent | test_f006_sqlite_schema.py | — | Passed |
| AC-7 | test_ac7_connection_pragmas_wal_normal_fk_on_busy_timeout | test_f006_sqlite_schema.py | — | Passed |
| AC-8 | test_ac8_fts5_tokenizer_unicode61_remove_diacritics_2_and_unindexed_columns | test_f006_sqlite_schema.py | — | Passed |
| AC-9 | test_ac9_four_indexes_exist_as_declared | test_f006_sqlite_schema.py | — | Passed |
| AC-10 | test_ac10_foreign_key_rejects_missing_scenario_and_writes_nothing | test_f006_sqlite_schema.py | — | Passed |
| AC-11 | test_ac11_cascade_delete_chain_and_run_case_set_null | test_f006_sqlite_schema.py | — | Passed |
| AC-12 | test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero | test_f006_sqlite_schema.py | engineering-code-reviewer | Passed |
| AC-13 | test_ac13_save_artifact_links_and_unbound_status | test_f007_repository_sop.py | — | Passed |
| AC-14 | test_ac14_invalid_case_missing_steps_or_bad_test_type_rejected_nothing_written | test_f007_repository_sop.py | — | Passed |
| AC-15 | test_ac15_example_artifact_roundtrip_preserves_all_fields | test_f007_repository_sop.py | — | Passed |
| AC-16 | test_ac16_review_flag_persists_verified_and_assumption_needs_review | test_f007_repository_sop.py | — | Passed |
| AC-17 | test_ac17_fts5_match_rank_and_diacritic_insensitive | test_f007_repository_sop.py | — | Passed |
| AC-18 | test_ac18_load_tree_reconstructs_hierarchy_exactly | test_f007_repository_sop.py | — | Passed |
| AC-19 | test_ac19_binding_status_and_review_flag_enums_and_defaults | test_f007_repository_sop.py | — | Passed |

## Findings against the QA-w1 oracles (07-qa-report-w1.md)
- The only delta versus the wave-1 oracle map is the file prefix forced by the machine
  anchor gate: `tests/acceptance/` → `tests/test/acceptance/`. Every observable check,
  § reference and test name is unchanged, and all 19 oracles execute green at the final
  paths (receipt run_call_00_sgRF5xzAZMnnqziiGvhS0964).
- No other finding: 19/19 acceptance cases passed, 0 failed, 0 skipped; unit battery
  13/13 passed.

## Verdict
Pass — wave-2 re-verification on a4380e916: 13 passed (unit), 19 passed (acceptance),
exit 0, at the final committed layout.
