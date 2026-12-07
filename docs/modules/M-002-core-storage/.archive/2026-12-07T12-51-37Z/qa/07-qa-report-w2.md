---
feature-id: M-002
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 2
last-updated: 2026-12-07
---

# QA Report Wave 2 — M-002 Core Storage (re-verification + UAT seed)

## Binding

- Validation revision: `b9ba79e1538c8ceb54e11c743d0da24fd1bf884a`
- Binding note (`git log -1 --format=%h` at run time): **`b9ba79e15`**
- Working tree at run time carried only the archived-report deletions (` D docs/modules/M-002-core-storage/qa/07-qa-report-w2.md`, ` D docs/modules/M-002-core-storage/reviewer/08-review-report.md`) plus unrelated `docs/intel` intake churn; no `app/` or `tests/` source changed between the validation revision and this run.

## What ran (battery, once)

| Battery | Command (exact files) | Cwd | Outcome | Receipt |
|---|---|---|---|---|
| Unit | `pytest tests/test/test_storage.py tests/test/test_sop_models.py -q` | `services/agent-orchestrator` | exit 0 — `13 passed in 0.75s` | `run_call_00_vLg9ADjdNK8RQBy7PJVs5292` |
| Acceptance | `pytest tests/test/acceptance/test_f005_single_writer_queue.py tests/test/acceptance/test_f006_sqlite_schema.py tests/test/acceptance/test_f007_repository_sop.py -q` | `services/agent-orchestrator` | exit 0 — `19 passed, 1 warning in 2.39s` | `run_call_01_orEKCuPuG9X7TPKuM6K43759` |

- assumption: the dispatch's literal cwd (workspace root) with `tests/test/...` paths resolves to nothing on disk — there is no root `tests/` directory; per the workspace Project shape the Python package owns these files, so both commands ran from `services/agent-orchestrator` with the same relative targets.
- Both runs were forced fresh (`fresh=true`, requeue reason): the machine requeued this stage and the prior receipts were bound to the archived report; fresh receipts are re-bound to this report.
- The one warning is a `PytestCollectionWarning`: `TestCase` in `app/schemas/sop_models.py:32` is skipped for collection because the class has an `__init__` — a collection notice, not a failure; it does not affect the 19 results.

## Per-AC results (19 rows)

| AC | Feature | Observable check | File::test | Result |
|---|---|---|---|---|
| AC-1 | F-005 | 8 concurrent counter RMW ops: counter==8, no lost update | test_f005_single_writer_queue.py::test_ac1_queue_serializes_concurrent_writes_no_lost_update | Passed |
| AC-2 | F-005 | SQL trace: test_cases INSERT, no FTS5 rebuild/optimize on the write path | test_f005_single_writer_queue.py::test_ac2_write_path_never_rebuilds_or_optimizes_fts5 | Passed |
| AC-3 | F-005 | two 15-case batches: COUNT==30, all 'UNBOUND' | test_f005_single_writer_queue.py::test_ac3_consecutive_batches_15_cases_each_all_persist | Passed |
| AC-4 | F-005 | 500 seeded + 25 written under concurrent reads: no errors, reads>=500, COUNT==525, busy_timeout==5000 | test_f005_single_writer_queue.py::test_ac4_concurrent_batch_write_and_read_on_500_cases | Passed |
| AC-5 | F-005 | FTS5 rebuild failure does not block the next batch (COUNT==4) | test_f005_single_writer_queue.py::test_ac5_fts_rebuild_failure_does_not_block_batch_write | Passed |
| AC-6 | F-006 | exactly 9 §4.1 tables; re-init idempotent | test_f006_sqlite_schema.py::test_ac6_initialize_creates_exactly_9_tables_and_is_idempotent | Passed |
| AC-7 | F-006 | journal_mode 'wal', synchronous 1 (NORMAL), foreign_keys 1, busy_timeout 5000 | test_f006_sqlite_schema.py::test_ac7_connection_pragmas_wal_normal_fk_on_busy_timeout | Passed |
| AC-8 | F-006 | tokenize 'unicode61 remove_diacritics 2'; chunk_id/project_id UNINDEXED | test_f006_sqlite_schema.py::test_ac8_fts5_tokenizer_unicode61_remove_diacritics_2_and_unindexed_columns | Passed |
| AC-9 | F-006 | 4 §4.1 indexes exist exactly as declared | test_f006_sqlite_schema.py::test_ac9_four_indexes_exist_as_declared | Passed |
| AC-10 | F-006 | missing scenario_id insert → IntegrityError, COUNT==0 | test_f006_sqlite_schema.py::test_ac10_foreign_key_rejects_missing_scenario_and_writes_nothing | Passed |
| AC-11 | F-006 | DELETE project cascades all 7 child tables; DELETE case keeps run row with case_id NULL | test_f006_sqlite_schema.py::test_ac11_cascade_delete_chain_and_run_case_set_null | Passed |
| AC-12 | F-006 | defaults read back: 'playwright-python', token_estimate 0, ('UNBOUND','VERIFIED','PENDING') | test_f006_sqlite_schema.py::test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero | VERIFIED |
| AC-13 | F-007 | rows link story→scenario→case; submitted 'BOUND' persists 'UNBOUND' | test_f007_repository_sop.py::test_ac13_save_artifact_links_and_unbound_status | Passed |
| AC-14 | F-007 | missing steps or bad test_type → ValidationError, COUNT==0 | test_f007_repository_sop.py::test_ac14_invalid_case_missing_steps_or_bad_test_type_rejected_nothing_written | Passed |
| AC-15 | F-007 | §4.2 example round-trip preserves all fields incl. nested steps | test_f007_repository_sop.py::test_ac15_example_artifact_roundtrip_preserves_all_fields | Passed |
| AC-16 | F-007 | review_flag 'ASSUMPTION_NEEDS_REVIEW' and 'VERIFIED' persist per case | test_f007_repository_sop.py::test_ac16_review_flag_persists_verified_and_assumption_needs_review | Passed |
| AC-17 | F-007 | MATCH 'tai khoan' hits 'Tài khoản', rank not None; no-term → [] | test_f007_repository_sop.py::test_ac17_fts5_match_rank_and_diacritic_insensitive | Passed |
| AC-18 | F-007 | exact story/scenario/case id sets + parent links, no re-parenting | test_f007_repository_sop.py::test_ac18_load_tree_reconstructs_hierarchy_exactly | Passed |
| AC-19 | F-007 | enums {UNBOUND,BOUND} default UNBOUND; {VERIFIED,ASSUMPTION_NEEDS_REVIEW}; invalid → ValidationError | test_f007_repository_sop.py::test_ac19_binding_status_and_review_flag_enums_and_defaults | Passed |

Note: AC-12 is VERIFIED twice over — green in this battery (19/19) and confirmed line-exact by the code-reviewer's fresh verification at HEAD b9ba79e15: db.py:22 `target_framework DEFAULT 'playwright-python'`, db.py:32 `token_estimate DEFAULT 0`, db.py:48 `binding_status DEFAULT 'UNBOUND'`, db.py:49 `review_flag DEFAULT 'VERIFIED'`, db.py:51 `last_run_status DEFAULT 'PENDING'` (reviewer/08-review-report.md). Its map `due_stage` is now `"release"`.

## Failures

None — both batteries exit 0 (13/13 unit, 19/19 acceptance).

## UAT seed

- Command: `ai-kit sdlc uat-seed --module M-002` (no `--dry-run`), cwd workspace root → **exit 1, refused**.
- Machine text verbatim:

```json
{"ok":false,"error":{"code":"MCP_E_NOT_FOUND","message":"No seedable acceptance map for M-002: docs/modules/M-002-core-storage/qa/acceptance-map.json binds each AC to its technical test but carries no Given/When/Then steps, and no test/acceptance/<module-slug>/acceptance-map.json collection map exists.","details":{"module":"M-002","stage_map":"docs/modules/M-002-core-storage/qa/acceptance-map.json","map":null},"fix_hint":"Hand the module scope to test-manager: its case designer (test-author) authors the Test Studio cases from the frozen acceptance criteria in the module's feature briefs. Seed from a collection map only when one exists.","help_command":"ai-kit sdlc uat-seed --help","error_fingerprint":"uat-seed:MCP_E_NOT_FOUND:impl"}}
```

- Seeded ids per feature by this command: **F-005: 0 · F-006: 0 · F-007: 0** (nothing was seeded).
- On-disk evidence for the release record (read-only; no map edits performed — outside this dispatch's scope):
  - The collection map `test/acceptance/core-storage/acceptance-map.json` **does exist on the tree** (15 988 bytes; `module_id: M-002`, `module_slug: core-storage`) with 8 cases carrying given/when/then — F-005 `M002-F005-UAT-J1`, `M002-F005-UAT-J2`; F-006 `M002-F006-UAT-J1`, `M002-F006-UAT-J2`, `M002-F006-UAT-J3`; F-007 `M002-F007-UAT-J1`, `M002-F007-UAT-J2`, `M002-F007-UAT-J3` — while the machine reported `"map": null`.
  - The canonical Test Studio store `docs/intel/_tests/suite.json` (`ready: true`, `revision: 1`, `updated_at: 2026-12-07T10:42:15.967Z`) already holds those same 8 `tc_id`s under the three feature groups, each with Given/When/Then steps and expected checkpoints.
- Per the work order, the refusal is quoted and left for the release record to decide; no corrective action was attempted.

## Gaps

None in the executed battery. Open item: the `uat-seed` map-resolution discrepancy above (0 newly seeded ids this run; the 8 journeys are already present in the Test Studio canonical suite).

## Verdict — Pass

Wave-2 re-verification green on `b9ba79e15`: 13/13 unit + 19/19 acceptance, both exit 0, both fresh receipts re-bound to this report. `uat-seed` refused (recorded verbatim above) — the release record decides.
