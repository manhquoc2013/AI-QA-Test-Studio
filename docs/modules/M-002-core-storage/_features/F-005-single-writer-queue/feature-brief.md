---
id: F-005
name: Single-Writer Queue & FTS5 Rebuild Separation
slug: single-writer-queue
module-id: M-002
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:09:26Z
last-updated: 2026-12-07T07:57:09Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/repository/queue.py
  - services/agent-orchestrator/app/repository/fts.py
  - services/agent-orchestrator/tests/test/test_storage.py
---
# Feature: Single-Writer Queue & FTS5 Rebuild Separation

## Description

A single-writer queue at the repository layer serializes every write to the SQLite database, so
concurrent writers — a batch-generation write and a test-run status update, for example — are
applied one at a time with no interleaving, lost update or corruption (§13). FTS5 rebuild and
optimize are deliberately separated from the batch write path: they run only as an explicit
separate operation, never inside the write path, so index maintenance can neither slow down nor
fail a batch of 15–25 generated test cases (§13, §3).

## Business Intent

Guarantee that GĐ1 batch persistence never breaks — the stage exit criterion requires a valid
`Story → Scenario → TestCase` tree in SQLite "không đứt gãy batch (15–25 case/batch)" (§11) —
and that the storage layer stays correct under the §12 scenario of 500+ test cases with one
batch-generation thread and one test-run thread active concurrently, by keeping FTS5 maintenance
off the hot write path (§13).

## Flow Summary

Main: a caller (batch writer via F-007 repository, or any later writer) submits a write operation
→ the single-writer queue applies it serially → the caller receives per-operation success or
failure. Batch loop: each Pydantic-validated batch of 15–25 cases is written through the queue and
persisted with `binding_status = "UNBOUND"` (§3, §11); consecutive Auto-Continuation batches keep
flowing without restart. Separate maintenance: an explicit FTS5 rebuild/optimize operation runs
outside the write path (§13). Error: a failed write reports its error without corrupting prior
committed writes, and an FTS5 rebuild failure does not affect the write queue (AC-5).

## Acceptance Criteria

- AC-1 (Must): Given two or more concurrent write requests from different callers (e.g. a batch-generation write and a run-status update), when both are submitted to the repository layer, then the single-writer queue serializes them and both writes are committed with no lost update and a consistent database. Source: §13.
- AC-2 (Must): Given a batch write executing through the repository, when the statements issued by that write path are inspected, then the path issues no FTS5 rebuild or optimize statement; rebuild/optimize is reachable only through a separate explicit operation. Source: §13.
- AC-3 (Must): Given two consecutive Auto-Continuation batches of 15–25 test cases each, when each batch is validated and written, then all cases of both batches are persisted in SQLite and the second batch does not fail because of the first. Source: §3, §11 (GĐ1).
- AC-4 (Must): Given a database holding 500+ test cases, when one batch-generation write and one read/query run concurrently, then the read returns correct results and the write commits; any lock wait respects `busy_timeout = 5000` (§4.1). Source: §12, §4.1.
- AC-5 (Should): Given the FTS5 rebuild/optimize operation fails or is interrupted, when a new batch write arrives, then the batch write still succeeds because rebuild/optimize runs outside the write path. Source: §13 [derived: consequence of the §13 separation requirement].

## In Scope

- Single-writer queue at the repository layer; every SQLite write routes through it (§13).
- Serialization of concurrent write requests with per-operation success/failure reporting.
- Explicit separate FTS5 rebuild/optimize operation, never invoked from the batch write path (§13).
- Support for consecutive 15–25-case batches (Auto-Continuation) without break (§3, §11).
- Correct concurrent read/write behavior on 500+ stored cases (§12, §4.1 WAL mode).

## Out of Scope

- FTS5 table definition, tokenizer and schema DDL — F-006 (§4.1).
- Repository CRUD operations and SOP Pydantic models — F-007 (§4.2).
- Batch size policy and idempotency keys `batch_key`/`step_key` — orchestration, §13 D-04.
- `execution_runs` / `healing_patches` write operations and evidence storage — GĐ2/GĐ3 (§11).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Repository callers (batch writer, later writers) | writer | All writes go through the single-writer queue (§13) |
| Repository readers (FTS5 queries, tree loads) | reader | Reads do not queue behind writes (WAL, §4.1) |
| End user | none | Single local user, no auth/RBAC in MVP (§13 Q-04) |

## Entities

- Operates on the tables defined by §4.1 (test_cases, document_chunks, execution_runs, …) — schema owned by F-006.
- No new persistent entity: the queue is an in-process mechanism at the repository layer (§13).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-005-BR-1 | Every SQLite write is submitted through the single-writer queue at the repository layer | repository layer | §13 |
| F-005-BR-2 | The batch write path never executes FTS5 rebuild/optimize | batch write path | §13 |
| F-005-BR-3 | FTS5 rebuild/optimize runs only as a separate explicit operation | FTS5 maintenance | §13 |

## Testing Strategy

(populated by qa stage)
