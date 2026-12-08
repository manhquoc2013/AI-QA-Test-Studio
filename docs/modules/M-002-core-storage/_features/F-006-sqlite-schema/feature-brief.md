---
id: F-006
name: SQLite WAL + FTS5 Schema (9 tables)
slug: sqlite-schema
module-id: M-002
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:09:32Z
last-updated: 2026-12-07T08:05:22Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/storage/db.py
  - services/agent-orchestrator/tests/test/test_storage.py
  - services/agent-orchestrator/tests/test_storage.py
---
# Feature: SQLite WAL + FTS5 Schema (9 tables)

## Description

The storage layer creates the SQLite schema of §4.1 verbatim: exactly 9 tables —
`projects`, `source_documents`, `document_chunks`, `document_chunks_fts` (FTS5 virtual table with
`tokenize = 'unicode61 remove_diacritics 2'`), `test_stories`, `test_scenarios`, `test_cases`,
`execution_runs`, `healing_patches` — plus the 4 indexes on `test_cases` and `execution_runs`.
Initialization is idempotent (`CREATE ... IF NOT EXISTS`) and every connection is opened with
`PRAGMA journal_mode = WAL`, `synchronous = NORMAL`, `foreign_keys = ON`, `busy_timeout = 5000`
(§4.1).

## Business Intent

Provide the durable, corruption-resistant, searchable foundation every later stage writes into:
WAL mode keeps reads non-blocking while batch writes run, FTS5 with diacritic folding enables
Vietnamese full-text retrieval of document chunks, and enforced foreign keys keep the
`Story → Scenario → TestCase` tree of the GĐ1 exit criterion consistent in SQLite (§11, §4.1).

## Flow Summary

Main: on storage-layer startup, open the database and apply the four §4.1 PRAGMAs → execute the
idempotent DDL (tables, FTS5 virtual table, indexes) → schema is ready for F-007 repository
operations. Repeat: running initialization again on an existing database succeeds without error
or duplication (`IF NOT EXISTS`, §4.1). Error: with `foreign_keys = ON`, an insert referencing a
missing parent row is rejected and nothing is written (AC-10); concurrent writers wait up to
`busy_timeout = 5000` ms (§4.1).

## Acceptance Criteria

- AC-6 (Must): Given a fresh database file, when schema initialization runs, then exactly the 9 tables of §4.1 exist — projects, source_documents, document_chunks, document_chunks_fts, test_stories, test_scenarios, test_cases, execution_runs, healing_patches — and running initialization again on the same file succeeds without error or duplication. Source: §4.1.
- AC-7 (Must): Given a new database connection opened by the storage layer, when its PRAGMA values are inspected, then journal_mode is WAL, synchronous is NORMAL, foreign_keys is ON and busy_timeout is 5000. Source: §4.1.
- AC-8 (Must): Given the document_chunks_fts virtual table, when its definition is inspected, then it uses tokenize = 'unicode61 remove_diacritics 2' with chunk_id and project_id as UNINDEXED columns. Source: §4.1.
- AC-9 (Must): Given schema initialization, when indexes are inspected, then idx_cases_scenario, idx_cases_binding, idx_cases_run_status and idx_runs_project exist exactly as declared in §4.1. Source: §4.1.
- AC-10 (Must): Given foreign_keys is ON, when a test_cases row referencing a non-existent scenario_id is inserted, then the insert is rejected and no row is written. Source: §4.1.
- AC-11 (Must): Given a project with source_documents, document_chunks, test_stories (and their scenarios and cases), execution_runs and healing_patches, when the project row is deleted, then its documents, chunks, stories, scenarios, cases, runs and patches are cascade-deleted; and given an execution_run referencing a test_case that is deleted, the run row remains with case_id set to NULL. Source: §4.1.
- AC-12 (Must): Given inserts that omit columns with declared defaults, when the rows are read back, then test_cases.binding_status = 'UNBOUND', review_flag = 'VERIFIED', last_run_status = 'PENDING', projects.target_framework = 'playwright-python' and document_chunks.token_estimate = 0. Source: §4.1.

## In Scope

- The 9 tables and 4 indexes of §4.1, including the FTS5 virtual table and its tokenizer.
- The 4 PRAGMAs of §4.1 applied on every connection open.
- Idempotent initialization (`CREATE ... IF NOT EXISTS`) safe for repeated startup.
- Column defaults and foreign-key actions exactly as declared in §4.1.

## Out of Scope

- The single-writer queue and write-path separation — F-005 (§13).
- Repository CRUD/FTS5 query layer and SOP Pydantic models — F-007 (§4.2).
- Schema migration/alter machinery beyond idempotent DDL — not specified in §4.1.
- Data seeding or business data — GĐ1 ingestion/generation (M-003/M-004, §11).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Storage initializer (service startup) | owner | Opens connection, applies PRAGMAs, runs idempotent DDL (§4.1) |
| Repository writers/readers (F-007) | user | Operate under the schema's FK and default constraints (§4.1) |
| End user | none | Single local user, no auth/RBAC in MVP (§13 Q-04) |

## Entities

- `projects` — project root; cascade owner of all scoped data (§4.1).
- `source_documents`, `document_chunks`, `document_chunks_fts` — ingested documents, chunks and their FTS5 index (§4.1).
- `test_stories` → `test_scenarios` → `test_cases` — the ISO/IEEE 29119 tree with binding/review status (§4.1).
- `execution_runs`, `healing_patches` — run history and healing diffs (consumed GĐ2/GĐ3, §11).
- 4 indexes: idx_cases_scenario, idx_cases_binding, idx_cases_run_status, idx_runs_project (§4.1).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-006-BR-1 | Schema initialization is idempotent and safe on every startup | schema init | §4.1 |
| F-006-BR-2 | Every connection runs with WAL, synchronous=NORMAL, foreign_keys=ON, busy_timeout=5000 | connection open | §4.1 |
| F-006-BR-3 | FK actions: CASCADE down the project/document/story chain; execution_runs.case_id ON DELETE SET NULL | deletes | §4.1 |
| F-006-BR-4 | FTS5 index tokenizes with unicode61 remove_diacritics 2 | document_chunks_fts | §4.1 |

## Testing Strategy

(populated by qa stage)
