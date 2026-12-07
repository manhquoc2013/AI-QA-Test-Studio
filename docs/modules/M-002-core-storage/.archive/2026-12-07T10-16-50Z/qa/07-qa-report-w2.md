---
feature-id: M-002
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 2
last-updated: 2026-12-07
---
# QA Report — wave 2 (re-verification, attempt 2, bound to current HEAD)

## Commit binding

This run binds to HEAD `2937e8631` (full: `2937e863145886bf65de8366e9b172c61e6f48aa`), the current commit at execution time (`git log -1 --format=%h`). The wave-2 acceptance relocation is committed and the worktree equals HEAD for every layout file — this run verified, did not restructure. The code-reviewer stage recorded Pass at this revision (AC-12 verified in schema; two non-blocking code findings routed to engineering-backend-developer).

## 1. Final layout on disk — confirmed

- `services/agent-orchestrator/tests/test/acceptance/`: `spec_data.py` (5104 B), `test_f005_single_writer_queue.py` (6489 B), `test_f006_sqlite_schema.py` (7771 B), `test_f007_repository_sop.py` (7282 B) — all four present, byte sizes identical to the pre-move originals.
- `services/agent-orchestrator/tests/acceptance/`: no `.py` remains (only `__pycache__/`) → pytest cannot double-collect.
- `qa/acceptance-map.json`: 19 entries, all `file` values under the `services/agent-orchestrator/tests/test/acceptance/` prefix (grep: 19 new-prefix, 0 old-prefix); `ac_id`/`test_name` verbatim; `AC-12` `due_stage: engineering-code-reviewer` unchanged; valid JSON.
- `git status --short` (tests/ + qa/): clean except this report (previous copy archived by the machine, rewritten here).

## 2. Wave-2 battery at final paths — fresh receipts

cwd `D:\Works\Tools\AI-QA-Test-Studio`; direct runner `pytest`, exact files, run once per battery, forced fresh to escape content-dedupe and bind to the new HEAD.

| Battery | Exact files | Receipt | Result |
|---|---|---|---|
| Unit | `services/agent-orchestrator/tests/test/test_storage.py`, `services/agent-orchestrator/tests/test/test_sop_models.py` | `run_call_00_5LsEHmSk0CVwaz0HdX1i7359` | **13 passed**, exit 0 |
| Acceptance | `services/agent-orchestrator/tests/test/acceptance/test_f005_single_writer_queue.py`, `services/agent-orchestrator/tests/test/acceptance/test_f006_sqlite_schema.py`, `services/agent-orchestrator/tests/test/acceptance/test_f007_repository_sop.py` | `run_call_01_Fu7LO91pFZlvPLolGr1e3806` | **19 passed**, exit 0 |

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
- **Note (pre-existing, cosmetic, grounded):** one `PytestCollectionWarning` at `app/schemas/sop_models.py:32` — `class TestCase(BaseModel)` (pydantic model whose name looks like a test class; pytest skips collecting it). Expected, not a failure, unrelated to the relocation.
- **No failure attributable to the move** — nothing fixed; both batteries green exactly as committed.

## Verdict — Pass

Final layout verified at HEAD `2937e8631`; both batteries green at the final paths (13 unit + 19 acceptance, exit 0); acceptance map consistent with 19 mapped ACs; no files changed beyond this report.
