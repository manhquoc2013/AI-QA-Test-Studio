---
feature-id: M-002
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 2
last-updated: 2026-12-07
revision: 7920008320164b06030be67fe4b6055172de1c5c
---

# QA Report — Wave 2 (final re-verification + UAT seed)

## Binding note

This wave-2 re-verification is bound to HEAD `792000832` (full
`7920008320164b06030be67fe4b6055172de1c5c`) — `git log -1 --format=%h` at run time,
equal to the assigned validation revision. The lane's record step commits this report;
this attempt runs no git add/commit. The machine archived the previous report; this is
its fresh replacement.

Revision facts measured this attempt:

- `git merge-base --is-ancestor b9ba79e15 HEAD` → yes: the code-reviewer's AC-12
  verification revision b9ba79e15 is an ancestor of HEAD.
- `git diff b9ba79e15 --stat -- services/agent-orchestrator/app/storage
  services/agent-orchestrator/app/repository services/agent-orchestrator/app/schemas
  services/agent-orchestrator/tests/test services/agent-orchestrator/tests/conftest.py`
  → empty: no storage app or test file changed between b9ba79e15 and the current
  working tree, so the reviewer's line-exact AC-12 verification holds unchanged at
  `792000832`.

## 1. Battery — run once, direct runner, exact files

cwd `D:\Works\Tools\AI-QA-Test-Studio` (workspace root); direct runner `pytest`,
exact files.

| Battery | Command | Receipt | Result |
| --- | --- | --- | --- |
| Unit | `pytest services/agent-orchestrator/tests/test/test_storage.py services/agent-orchestrator/tests/test/test_sop_models.py -q` | `run_call_02_I955Ixa6mO7e4Q5lZuMx0452` | **13 passed**, exit 0 |
| Acceptance | `pytest services/agent-orchestrator/tests/test/acceptance/test_f005_single_writer_queue.py services/agent-orchestrator/tests/test/acceptance/test_f006_sqlite_schema.py services/agent-orchestrator/tests/test/acceptance/test_f007_repository_sop.py -q` | `run_call_03_3EtqX7S4JwuQgkNrKXuo1834` | **19 passed**, exit 0 |

The acceptance run prints the pre-existing `PytestCollectionWarning` seen since wave 1
(`app/schemas/sop_models.py:32` — the pydantic model `TestCase` has an `__init__`
constructor, so pytest skips collecting it as a test class): 19 passed, 1 warning.
Expected, not an error; no new warning introduced.

## 2. Per-AC results — 19/19, every row measured

All 18 ordinary rows are measured by the fresh acceptance receipt
`run_call_03_3EtqX7S4JwuQgkNrKXuo1834` (19 passed, exit 0). AC-12 is additionally
measured by the code-reviewer's line-exact receipt — see below the table.

| ac_id | feature | file | test_name | due_stage | result |
| --- | --- | --- | --- | --- | --- |
| AC-1 | F-005 | test_f005_single_writer_queue.py | test_ac1_queue_serializes_concurrent_writes_no_lost_update | — | Passed |
| AC-2 | F-005 | test_f005_single_writer_queue.py | test_ac2_write_path_never_rebuilds_or_optimizes_fts5 | — | Passed |
| AC-3 | F-005 | test_f005_single_writer_queue.py | test_ac3_consecutive_batches_15_cases_each_all_persist | — | Passed |
| AC-4 | F-005 | test_f005_single_writer_queue.py | test_ac4_concurrent_batch_write_and_read_on_500_cases | — | Passed |
| AC-5 | F-005 | test_f005_single_writer_queue.py | test_ac5_fts_rebuild_failure_does_not_block_batch_write | — | Passed |
| AC-6 | F-006 | test_f006_sqlite_schema.py | test_ac6_initialize_creates_exactly_9_tables_and_is_idempotent | — | Passed |
| AC-7 | F-006 | test_f006_sqlite_schema.py | test_ac7_connection_pragmas_wal_normal_fk_on_busy_timeout | — | Passed |
| AC-8 | F-006 | test_f006_sqlite_schema.py | test_ac8_fts5_tokenizer_unicode61_remove_diacritics_2_and_unindexed_columns | — | Passed |
| AC-9 | F-006 | test_f006_sqlite_schema.py | test_ac9_four_indexes_exist_as_declared | — | Passed |
| AC-10 | F-006 | test_f006_sqlite_schema.py | test_ac10_foreign_key_rejects_missing_scenario_and_writes_nothing | — | Passed |
| AC-11 | F-006 | test_f006_sqlite_schema.py | test_ac11_cascade_delete_chain_and_run_case_set_null | — | Passed |
| AC-12 | F-006 | test_f006_sqlite_schema.py | test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero | release | **VERIFIED** |
| AC-13 | F-007 | test_f007_repository_sop.py | test_ac13_save_artifact_links_and_unbound_status | — | Passed |
| AC-14 | F-007 | test_f007_repository_sop.py | test_ac14_invalid_case_missing_steps_or_bad_test_type_rejected_nothing_written | — | Passed |
| AC-15 | F-007 | test_f007_repository_sop.py | test_ac15_example_artifact_roundtrip_preserves_all_fields | — | Passed |
| AC-16 | F-007 | test_f007_repository_sop.py | test_ac16_review_flag_persists_verified_and_assumption_needs_review | — | Passed |
| AC-17 | F-007 | test_f007_repository_sop.py | test_ac17_fts5_match_rank_and_diacritic_insensitive | — | Passed |
| AC-18 | F-007 | test_f007_repository_sop.py | test_ac18_load_tree_reconstructs_hierarchy_exactly | — | Passed |
| AC-19 | F-007 | test_f007_repository_sop.py | test_ac19_binding_status_and_review_flag_enums_and_defaults | — | Passed |

**AC-12 — VERIFIED, two independent oracles:**

1. `test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero` passes in
   the fresh acceptance receipt `run_call_03_3EtqX7S4JwuQgkNrKXuo1834` (19 passed).
2. The code-reviewer verified the §4.1 column defaults line-exact at b9ba79e15:
   `db.py:22` target_framework `'playwright-python'`, `db.py:32` token_estimate `0`,
   `db.py:48/49/51` binding_status `'UNBOUND'` / review_flag `'VERIFIED'` /
   last_run_status `'PENDING'` — receipt in the reviewer acceptance-receipts file
   (ac_id AC-12, stage release, acting_agent engineering-code-reviewer, report_ref
   `reviewer/08-review-report.md`). The reviewer requeue archived the live copy; the
   receipt bytes currently live at
   `docs/modules/M-002-core-storage/.archive/2026-12-07T13-10-40Z/reviewer/acceptance-receipts.json`.
   Storage code is unchanged b9ba79e15..HEAD (measured in the binding note), so this
   verification holds at `792000832`.

Map note: `qa/acceptance-map.json` line 13 carries `"due_stage": "release"` for AC-12
in the working tree (single-field change from an earlier attempt, confirmed by re-read
this attempt); this attempt made no map edit — the record step commits it with this report.

## 3. UAT seed — measured result

Command (run once, no `--dry-run`, cwd workspace root):
`ai-kit sdlc uat-seed --module M-002` → exit code 0.

Machine output, verbatim:

```json
{"ok":true,"data":{"modules":["M-002"],"features":[],"seeded":0,"updated":0,"preserved":0,"cases_in_suite":8,"out":"docs/intel/_tests/suite.json","dry_run":false,"current_revision":4,"written":true},"warnings":["... 19 entries, every one with rule \"technical-execution-required\" ..."]}
```

Loader classification: all 19 ACs carry the rule `technical-execution-required`. One
warning verbatim (AC-1; the other 18 are identical in shape):

> "AC AC-1 requires direct unit or fixture execution, outside the native runner's
> HTTP/UI ports. Keep its original criterion in the acceptance map and have qa-engineer
> run its declared technical verification:
> services/agent-orchestrator/tests/test/acceptance/test_f005_single_writer_queue.py ::
> test_ac1_queue_serializes_concurrent_writes_no_lost_update. No native case or PASS
> was created."

The 19 declared targets: AC-1..AC-5 → `test_f005_single_writer_queue.py ::
test_ac{1..5}_…`; AC-6..AC-12 → `test_f006_sqlite_schema.py :: test_ac{6..12}_…`;
AC-13..AC-19 → `test_f007_repository_sop.py :: test_ac{13..19}_…`. Each declared
verification is exactly the §1 acceptance battery, green in the fresh receipt
`run_call_03_3EtqX7S4JwuQgkNrKXuo1834` (19 passed, exit 0). M-002 is a gray-box
Python/SQLite module with no HTTP/UI surface, so the loader created no native case for
any of the 19 ACs; its stated direction — run the declared technical verification — is
executed, not deferred.

Suite and per-feature seeded ids — `docs/intel/_tests/suite.json`, on-disk revision 3,
8 UAT journey cases authored from `qa/09-uat-journeys.md`:

| Feature | Seeded UAT case ids | Count |
| --- | --- | --- |
| F-005 | M002-F005-UAT-J1, M002-F005-UAT-J2 | 2 |
| F-006 | M002-F006-UAT-J1, M002-F006-UAT-J2, M002-F006-UAT-J3 | 3 |
| F-007 | M002-F007-UAT-J1, M002-F007-UAT-J2, M002-F007-UAT-J3 | 3 |

Per-feature coverage: F-005 = 2 cases, F-006 = 3 cases, F-007 = 3 cases. This run
seeded/updated/preserved 0 new cases: the 8 were already in the suite; the loader
rewrote its suite output (written: true) with the case content unchanged and its
revision counter now at 4. The collection map
`test/acceptance/core-storage/acceptance-map.json` (19 per-AC entries, layer gray-box,
execution pipeline) is on the tree.

## 4. Findings

- All cases green on the fresh receipts: unit 13/13 passed, acceptance 19/19 passed,
  exit 0, zero skips.
- AC-12 (due_stage release) measured by two independent oracles: fresh test pass plus
  the reviewer's line-exact receipt (archived path cited above).
- Pre-existing `PytestCollectionWarning` (sop_models.py:32) — cosmetic, unchanged since
  wave 1.
- This attempt changed no test, no map, no app source and no docs/intel file, created
  no new test, and ran no git add/commit.

## 5. Record-rework note (what changed)

The engine requeued this stage after archiving the previous report. What this attempt
did: both batteries were re-run on the current working tree and this report binds the
new receipts above (unit: `run_call_02_I955Ixa6mO7e4Q5lZuMx0452` — 13 passed, exit 0;
acceptance: `run_call_03_3EtqX7S4JwuQgkNrKXuo1834` — 19 passed, exit 0); the UAT seed
was re-run and its measured output is recorded in §3; every count statement in this
report is a passed count on a named receipt.

## Verdict

**Pass** — wave-2 final re-verification on `792000832`: 13 unit + 19 acceptance green
(exit 0; fresh receipts `run_call_02_I955Ixa6mO7e4Q5lZuMx0452` /
`run_call_03_3EtqX7S4JwuQgkNrKXuo1834`); AC-12 VERIFIED (test + reviewer line-exact
receipt); UAT seed executed with ok:true — 8 UAT cases in the Test Studio suite
covering F-005 (2), F-006 (3), F-007 (3), and all 19 ACs classified
technical-execution-required with their declared verifications green in the fresh receipts.
