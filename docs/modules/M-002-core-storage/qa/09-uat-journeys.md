---
feature-id: M-002
stage: engineering-qa-engineer
agent: engineering-qa-engineer
artifact: 09-uat-journeys
verdict: Pass
last-updated: 2026-12-07
---
# UAT Journeys — M-002 Core Storage (F-005 / F-006 / F-007)

Authoring for the UAT work order: one journey per feature minimum, grounded in the module's own
oracles — `qa/acceptance-map.json` (19 ACs), the three feature briefs, and the delivered code
(`app/storage/db.py`, `app/repository/queue.py`, `app/repository/repository.py`,
`app/repository/fts.py`, `app/schemas/sop_models.py`).

## Journey format

Every journey lists **Actor**, **Action** (numbered steps), **Expected outcome** (the acceptance
criterion's Then clause, **verbatim**, each with `checkpoint_no` = the step number that proves it),
a **machine check** per checkpoint (typed-value observation), and the **Failure path**. Checks that
need human judgment are marked `human`. These are storage-layer journeys: no HTTP or browser
surface exists yet, so machine checks are typed values observed at the Python/SQLite seam.

---

## F-005 — Single-Writer Queue & FTS5 Rebuild Separation

ACs covered: AC-1, AC-2, AC-3, AC-4, AC-5.

### Journey F-005-J1 — Concurrent writers serialize; reads stay correct under load (AC-1, AC-4)

- **Actor**: a batch-generation writer thread and a test-run status writer thread (repository
  callers), plus a concurrent reader thread.
- **Action**:
  1. Open the database with `storage.open_connection` (WAL, `busy_timeout = 5000`) and run
     `initialize_schema` (db.py:74-94).
  2. Build one `Repository` over that connection with one shared `SingleWriterQueue`
     (repository.py:87-91).
  3. From two caller threads, submit concurrent writes — e.g. `save_artifact` (a 15-case batch)
     and `update_case_run_state` — several times in a loop.
  4. While the writes run, a reader thread executes `load_tree` / `search_chunks` against the same
     database.
- **Expected outcome**:
  - checkpoint 3 (AC-1 Then, verbatim): *the single-writer queue serializes them and both writes
    are committed with no lost update and a consistent database.*
  - checkpoint 4 (AC-4 Then, verbatim): *the read returns correct results and the write commits;
    any lock wait respects `busy_timeout = 5000`.*
- **Machine checks**:
  - 3: every submitted write returns its result without exception; final row counts equal the sum
    of all writes (no lost update); `PRAGMA integrity_check` returns `ok`.
  - 4: reader results are correct while writes commit; no `SQLITE_BUSY` wait exceeds 5000 ms.
  - Oracles already green at these seams: `test_ac1_queue_serializes_concurrent_writes_no_lost_update`,
    `test_ac4_concurrent_batch_write_and_read_on_500_cases`.
- **Failure path**: one operation raises mid-write → its exception is captured into that
  operation's Future, prior committed writes stay intact, and the worker keeps serving
  (queue.py:62-63). After `close()`, `submit()` raises `QueueClosed` (queue.py:40-41).

### Journey F-005-J2 — Batch persistence keeps flowing; FTS5 maintenance stays off the write path (AC-2, AC-3, AC-5)

- **Actor**: the orchestrator driving Auto-Continuation batches (15–25 cases each), plus a
  maintenance operator for FTS5.
- **Action**:
  1. Validate and write batch #1 of 15–25 cases through `Repository.save_artifact`.
  2. Write consecutive batch #2 of 15–25 cases on the same connection.
  3. Record every SQL statement the write path issues (trace the connection) while both batches run.
  4. Run an explicit FTS5 `rebuild` via `fts.rebuild_fts` on a separate maintenance connection —
   not through the queue.
  5. Force the rebuild to fail or interrupt, then submit batch #3.
- **Expected outcome**:
  - checkpoint 3 (AC-2 Then, verbatim): *the path issues no FTS5 rebuild or optimize statement;
    rebuild/optimize is reachable only through a separate explicit operation.*
  - checkpoint 2 (AC-3 Then, verbatim): *all cases of both batches are persisted in SQLite and the
    second batch does not fail because of the first.*
  - checkpoint 5 (AC-5 Then, verbatim): *the batch write still succeeds because rebuild/optimize
    runs outside the write path.*
- **Machine checks**:
  - 3: the write-path trace contains no `VALUES('rebuild')` / `VALUES('optimize')` FTS5 special
    insert; `rebuild`/`optimize` are reachable only through `fts.rebuild_fts` / `fts.optimize_fts`
    on the caller's own connection (fts.py:11-30).
  - 2: `test_cases` row count equals the sum of both batches; `SaveSummary` counts match
    (repository.py:144-145).
  - 5: batch #3 commits (row count grows), no exception surfaces.
  - Oracles already green: `test_ac2_write_path_never_rebuilds_or_optimizes_fts5`,
    `test_ac3_consecutive_batches_15_cases_each_all_persist`,
    `test_ac5_fts_rebuild_failure_does_not_block_batch_write`.
- **Failure path**: an interrupted rebuild raises on the maintenance connection only; the next
  batch write commits normally. If a batch write itself fails mid-transaction, the whole batch
  rolls back with nothing partial left (repository.py:140-142) and earlier batches stay intact.

---

## F-006 — SQLite WAL + FTS5 Schema (9 tables)

ACs covered: AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12.

### Journey F-006-J1 — Startup initializes the §4.1 schema idempotently under the §4.1 PRAGMAs (AC-6, AC-7, AC-9, AC-12)

- **Actor**: the storage initializer at service startup.
- **Action**:
  1. `storage.open_connection(fresh_file)` then `initialize_schema`.
  2. Run `initialize_schema` again on the same file (startup replay).
  3. Inspect the connection's PRAGMA values.
  4. List tables and indexes; insert rows omitting defaulted columns and read them back.
- **Expected outcome**:
  - checkpoints 1, 2, 4 (AC-6 Then, verbatim): *exactly the 9 tables of §4.1 exist — projects,
    source_documents, document_chunks, document_chunks_fts, test_stories, test_scenarios,
    test_cases, execution_runs, healing_patches — and running initialization again on the same
    file succeeds without error or duplication.*
  - checkpoint 3 (AC-7 Then, verbatim): *journal_mode is WAL, synchronous is NORMAL, foreign_keys
    is ON and busy_timeout is 5000.*
  - checkpoint 4 (AC-9 Then, verbatim): *idx_cases_scenario, idx_cases_binding,
    idx_cases_run_status and idx_runs_project exist exactly as declared in §4.1.*
  - checkpoint 4 (AC-12 Then, verbatim): *test_cases.binding_status = 'UNBOUND',
    review_flag = 'VERIFIED', last_run_status = 'PENDING', projects.target_framework =
    'playwright-python' and document_chunks.token_estimate = 0.*
- **Machine checks**:
  - 3: `PRAGMA journal_mode` == `wal`, `PRAGMA synchronous` == 1 (NORMAL),
    `PRAGMA foreign_keys` == 1, `PRAGMA busy_timeout` == 5000 (db.py:11-16).
  - 4: `sqlite_master` holds exactly the 9 table names (db.py:20-71); exactly the 4 index names
    (db.py:66-70); re-run of `initialize_schema` raises nothing and duplicates no table; read-back
    values equal the declared defaults (db.py:48-51, 22-24, 31-32).
  - Oracles already green: `test_ac6_initialize_creates_exactly_9_tables_and_is_idempotent`,
    `test_ac7_connection_pragmas_wal_normal_fk_on_busy_timeout`,
    `test_ac9_four_indexes_exist_as_declared`,
    `test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero` (verified at the
    engineering-code-reviewer stage).
- **Failure path**: a PRAGMA application failure → `open_connection` closes the connection and
  re-raises (db.py:85-87), so no half-configured connection is returned. A DDL failure aborts
  startup. Re-initialization is `IF NOT EXISTS`, so replay can never duplicate.

### Journey F-006-J2 — Foreign keys reject orphans and cascade the project subtree (AC-10, AC-11)

- **Actor**: a repository writer / project owner.
- **Action**:
  1. Attempt an INSERT into `test_cases` whose `scenario_id` references a missing
     `test_scenarios` row.
  2. Build a project with documents, chunks, stories → scenarios → cases, an `execution_run`
     referencing a case, and a `healing_patch`.
  3. DELETE the project row.
  4. DELETE a `test_case` that an `execution_run` references.
- **Expected outcome**:
  - checkpoint 1 (AC-10 Then, verbatim): *the insert is rejected and no row is written.*
  - checkpoints 3, 4 (AC-11 Then, verbatim): *its documents, chunks, stories, scenarios, cases,
    runs and patches are cascade-deleted; and given an execution_run referencing a test_case that
    is deleted, the run row remains with case_id set to NULL.*
- **Machine checks**:
  - 1: the insert raises `sqlite3.IntegrityError`; `test_cases` count is unchanged.
  - 3: after the project delete, zero rows remain in `source_documents`, `document_chunks`,
    `test_stories`, `test_scenarios`, `test_cases`, `execution_runs`, `healing_patches` for that
    project.
  - 4: the `execution_runs` row survives with `case_id IS NULL` (db.py:55).
  - Oracles already green: `test_ac10_foreign_key_rejects_missing_scenario_and_writes_nothing`,
    `test_ac11_cascade_delete_chain_and_run_case_set_null`.
- **Failure path**: a connection opened outside `storage.open_connection` runs with
  `foreign_keys` OFF → orphan rows become possible; this is an invariant violation the storage
  layer must never emit, and the check above would catch it.

### Journey F-006-J3 — The FTS5 index tokenizes with unicode61 and diacritic folding (AC-8)

- **Actor**: a schema auditor.
- **Action**:
  1. Inspect the DDL of `document_chunks_fts` in `sqlite_master`.
- **Expected outcome**:
  - checkpoint 1 (AC-8 Then, verbatim): *it uses tokenize = 'unicode61 remove_diacritics 2' with
    chunk_id and project_id as UNINDEXED columns.*
- **Machine checks**:
  - 1: `sqlite_master.sql` for `document_chunks_fts` contains
    `tokenize = 'unicode61 remove_diacritics 2'` and `chunk_id UNINDEXED, project_id UNINDEXED`
    (db.py:33-35).
  - Oracle already green: `test_ac8_fts5_tokenizer_unicode61_remove_diacritics_2_and_unindexed_columns`.
- **Failure path**: if the tokenizer declaration were altered (or the load-bearing `tokenize =`
  spacing changed), Vietnamese diacritic folding would silently vanish and AC-17 retrieval would
  fail downstream.

---

## F-007 — Repository Layer & SOP Pydantic Models

ACs covered: AC-13, AC-14, AC-15, AC-16, AC-17, AC-18, AC-19.

### Journey F-007-J1 — A valid SOP artifact lands as an UNBOUND tree and loads back exactly (AC-13, AC-18)

- **Actor**: TestArchitectAgent (writer); a reader verifies the GĐ1 exit criterion.
- **Action**:
  1. Parse a §4.2 `SopArtifact` (Story → Scenario → TestCases) with the Pydantic models.
  2. `Repository.save_artifact(artifact)` over an existing project.
  3. `Repository.load_tree(project_id)`.
- **Expected outcome**:
  - checkpoint 2 (AC-13 Then, verbatim): *test_stories, test_scenarios and test_cases rows are
    created with correct parent-child links and every new case persisted with
    binding_status = 'UNBOUND'.*
  - checkpoint 3 (AC-18 Then, verbatim): *the hierarchy is reconstructed exactly — stories contain
    their scenarios, scenarios contain their cases — with no lost or re-parented nodes.*
- **Machine checks**:
  - 2: `SaveSummary` counts equal the artifact's node counts (repository.py:144-145); each child's
    FK matches its parent's id; every stored case has `binding_status = 'UNBOUND'` even when the
    payload claimed otherwise — the write path forces it (repository.py:126-127, 132).
  - 3: `load_tree` output equals the saved tree structurally — same stories, same scenario
    membership, same case membership, nothing re-parented (repository.py:185-213).
  - Oracles already green: `test_ac13_save_artifact_links_and_unbound_status`,
    `test_ac18_load_tree_reconstructs_hierarchy_exactly`.
- **Failure path**: a non-`SopArtifact` argument raises `TypeError` before anything runs
  (repository.py:97-98); a mid-tree exception rolls the whole batch back, leaving nothing partial
  (repository.py:140-142).

### Journey F-007-J2 — Invalid cases are rejected by validation, nothing is written (AC-14, AC-19)

- **Actor**: TestArchitectAgent at the validation boundary.
- **Action**:
  1. Parse a `TestCase` whose `steps` field is missing (required §3 field).
  2. Parse a `TestCase` with `test_type` outside the §3 closed list (e.g. `"exploratory"`).
  3. Parse cases with `binding_status` / `review_flag` outside the literals, and a valid case that
     omits both flags.
- **Expected outcome**:
  - checkpoints 1, 2 (AC-14 Then, verbatim): *validation fails and no row is written to SQLite.*
  - checkpoint 3 (AC-19 Then, verbatim): *binding_status accepts only 'UNBOUND' or 'BOUND' and
    defaults to 'UNBOUND', and review_flag accepts only 'VERIFIED' or
    'ASSUMPTION_NEEDS_REVIEW'.*
- **Machine checks**:
  - 1, 2: Pydantic raises `ValidationError` (steps is a required field — sop_models.py:44;
    `test_type` is a closed `Literal` — sop_models.py:36-38); `test_cases` count in SQLite is
    unchanged after the rejects.
  - 3: only `'UNBOUND'` / `'BOUND'` parse for `binding_status` (default `'UNBOUND'`); only
    `'VERIFIED'` / `'ASSUMPTION_NEEDS_REVIEW'` parse for `review_flag` (default `'VERIFIED'`)
    (sop_models.py:14-15, 40-41).
  - Oracles already green: `test_ac14_invalid_case_missing_steps_or_bad_test_type_rejected_nothing_written`,
    `test_ac19_binding_status_and_review_flag_enums_and_defaults`.
- **Failure path**: if a caller bypasses Pydantic with raw dicts, the repository's `TypeError`
  guard is the second boundary that stops the write (repository.py:97-98).

### Journey F-007-J3 — Roundtrip preserves fields; review flags and diacritic-insensitive search persist (AC-15, AC-16, AC-17)

- **Actor**: a reader and TestArchitectAgent exercising persistence semantics.
- **Action**:
  1. Roundtrip the §4.2 example artifact: parse into the models, `model_dump(mode="json")` back
     to JSON.
  2. Save one case generated from ambiguous chat input with
     `review_flag = 'ASSUMPTION_NEEDS_REVIEW'` and one case matching explicit requirements with
     `'VERIFIED'`.
  3. `add_document_chunks` for a document whose content carries Vietnamese diacritics, then
     `search_chunks(project_id, <diacritic-less term>)`.
- **Expected outcome**:
  - checkpoint 1 (AC-15 Then, verbatim): *all fields — preconditions, test_data, steps
    (step_no/action/input_data/expected_result), postconditions and automation_ref — are preserved
    unchanged.*
  - checkpoint 2 (AC-16 Then, verbatim): *review_flag = 'ASSUMPTION_NEEDS_REVIEW' is persisted;
    and given a case that clearly matches explicit requirements or document content,
    review_flag = 'VERIFIED'.*
  - checkpoint 3 (AC-17 Then, verbatim): *the matching chunks are returned with rank, and a query
    term without diacritics matches indexed content containing the diacritic form of the same
    word.*
- **Machine checks**:
  - 1: the roundtripped JSON equals the input field-for-field, including nested `steps` and
    `automation_ref` (sop_models.py:18-47).
  - 2: the stored rows' `review_flag` equals the declared flag (the write path passes it through —
    repository.py:133-135).
  - 3: `search_chunks` returns rows carrying `rank` (`bm25`) ordered ascending, and a
    diacritic-less query term matches diacritic content (repository.py:219-229).
  - Oracles already green: `test_ac15_example_artifact_roundtrip_preserves_all_fields`,
    `test_ac16_review_flag_persists_verified_and_assumption_needs_review`,
    `test_ac17_fts5_match_rank_and_diacritic_insensitive`.
- **Failure path**: if a review flag were dropped, `ASSUMPTION_NEEDS_REVIEW` cases would silently
  enter the VERIFIED flow and skip the human review queue; if rank were absent or unordered, the
  retrieval would hand irrelevant chunks to `TestArchitect` (§3).

---

## Seeding into Test Studio (work-order task 3) — seed refused, quoted verbatim

Attempted routes, in order:

1. **Typed tool**: none exists for this seat. `tool_search` (select:ai-kit-uat-seed) returned:
   `No deferred tool matches "select:ai-kit-uat-seed". Not available to this seat: ai-kit-uat-seed.`
2. **`ai-kit` tool wrapper**: verb `uat-seed` rejected:
   `[ai-kit.InvalidInput] Invalid tool input: `verb` at ["verb"] got "uat-seed". It accepts
   "query" | "resolve" | "describe" | "similarity" | "verify" | "health-check" | "uat-reconcile".`
3. **CLI route** `ai-kit sdlc uat-seed --workspace . --module M-002 --dry-run` — executes
   (exit 1) and refuses with a named precondition:

```text
{"ok":false,"error":{"code":"MCP_E_NOT_FOUND","message":"No seedable acceptance map for M-002: docs/modules/M-002-core-storage/qa/acceptance-map.json binds each AC to its technical test but carries no Given/When/Then steps, and no test/acceptance/<module-slug>/acceptance-map.json collection map exists.","details":{"module":"M-002","stage_map":"docs/modules/M-002-core-storage/qa/acceptance-map.json","map":null},"fix_hint":"Hand the module scope to test-manager: its case designer (test-author) authors the Test Studio cases from the frozen acceptance criteria in the module's feature briefs. Seed from a collection map only when one exists.","help_command":"ai-kit sdlc uat-seed --help","error_fingerprint":"uat-seed:MCP_E_NOT_FOUND:impl"}}
```

**Named precondition I cannot meet**: the seed requires a collection map carrying
Given/When/Then steps (`test/acceptance/<module-slug>/acceptance-map.json`), or a module map with
BDD steps. M-002's map has neither, and this work order's boundary — *no acceptance-map.json
edits* — forbids me from creating or enriching one. Per the work order: *"quote its text verbatim
in your report and stop — do not improvise a seeding workaround."* **No seeding workaround was
performed; `uat_cases` was not written.**

**Next owner** (per the seed's own `fix_hint`): **test-manager / test-author** authors the Test
Studio cases from the frozen acceptance criteria in the feature briefs — this document's journeys
(8 journeys across the three features, all 19 ACs grounded) are the handoff for that authoring, at which point a collection
map can exist and `uat-seed` becomes runnable.
