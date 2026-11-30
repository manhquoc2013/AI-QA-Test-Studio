---
module: M-002
stage: engineering-business-analyst
output: lean
source: docs/MASTER_SPECIFICATION.md (v2.0.0-DETAILED) §3, §4.1–§4.3, §11–§13
features: F-005, F-006, F-007
---

# Lean Spec — M-002 Core Storage (SQLite WAL + FTS5)

## Scope & Non-Goals

Scope: SQLite schema exactly per §4.1 (9 tables, 4 indexes, 4 PRAGMAs); repository-layer single-writer queue with FTS5 rebuild/optimize separated from the batch write path (§13); repository CRUD + FTS5 query for projects, source_documents, document_chunks, test_stories/test_scenarios/test_cases; Pydantic SOP models per §4.2 (Story → Scenario → TestCase).
Non-goals: auth/RBAC (single local user, §13 Q-04); SecretMasker, IntentRouter, Chunker, TestArchitect logic (M-003/M-004); execution_runs/healing_patches write operations and evidence storage (GĐ2/GĐ3, §11); any UI surface.

## Actors & Flows

Actors: OrchestratorAgent (batch writes), Chunker/Ingestion (document chunks), TestArchitectAgent (SOP artifact producer), repository readers (FTS5 queries); one local end user, no roles (§13 Q-04).
Main: generate batch (15–25 cases) → Pydantic validate (§3) → write via single-writer queue → rows persist with binding_status='UNBOUND' (§11); FTS5 rebuild/optimize only via a separate operation (§13).
Alternate: document ingestion → chunk → store chunks + FTS5 index → FTS5 MATCH + rank returns relevant chunks (§3).
Error: validation failure ⇒ nothing written (§3); write contention ⇒ busy_timeout=5000 (§4.1); rebuild failure ⇒ batch write unaffected (AC-5).

## Acceptance Index

F-005 Single-Writer Queue & FTS5 Rebuild Separation — AC-1 (Must, concurrency), AC-2 (Must, data), AC-3 (Must, repetition), AC-4 (Must, data/concurrency), AC-5 (Should, time/failure-isolation).
F-006 SQLite WAL + FTS5 Schema — AC-6 (Must, data-empty), AC-7 (Must, data-config), AC-8 (Must, data-config), AC-9 (Must, data-config), AC-10 (Must, data-invalid), AC-11 (Must, data-delete), AC-12 (Must, data-default).
F-007 Repository Layer & SOP Models — AC-13 (Must, main), AC-14 (Must, data-invalid), AC-15 (Must, data), AC-16 (Must, actor/data), AC-17 (Must, data-query), AC-18 (Must, data-integrity), AC-19 (Should, data-enum).

## Cross-feature Business Rules

BR-1: every SQLite write flows through the repository-layer single-writer queue (F-005); F-007 repository methods are its only write entry. Source §13.
BR-2: the batch write path never executes FTS5 rebuild/optimize; separate operation only. Source §13.
BR-3: new test cases persist with binding_status='UNBOUND'; review_flag per source clarity (§3, §4.3, §11).
BR-4: schema init is idempotent — CREATE ... IF NOT EXISTS, safe on every startup (§4.1).
BR-5: all data is project-scoped via the project_id FK chain (§4.1); no auth, single local user (§13 Q-04).

## NFRs

NFR-1 Performance/time behavior: ≥500 stored cases with a concurrent batch write and read complete without corruption or busy failure (WAL; lock waits bounded by busy_timeout=5000). Source §12, §4.1.
NFR-2 Reliability/recoverability: a 15–25-case batch persists fully or its failure is reported; 0 silently lost cases ("không đứt gãy batch"). Source §11.

## Constraints & Boundaries

- PRAGMAs fixed to §4.1: WAL, synchronous=NORMAL, foreign_keys=ON, busy_timeout=5000.
- MVP targets playwright-python only (§13 Q-06); platforms macOS + Windows (§13 Q-05).
- SOP artifacts are Pydantic-validated (v2, per task brief) before any write (§3).
- Feature dependency: F-007 consumes F-005 (queue) and F-006 (schema); declare in design plan.
- No implementation code under services/ from this stage (analysis only).

## Open Decisions

- Q-07 §13 names column projects.evidence_root_dir TEXT NULL, absent from the §4.1 DDL; §13 preamble says the appendix wins. Owner: engineering-solution-designer — ship the column with F-006 or defer to the GĐ3 evidence feature; no AC depends on it.
- Pydantic v2 pinning: task brief states v2; spec §3 names only "Pydantic". Owner: engineering-solution-designer.
