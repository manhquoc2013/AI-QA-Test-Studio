---
id: F-007
name: Repository Layer & SOP Pydantic Models
slug: repository-sop-models
module-id: M-002
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:09:36Z
last-updated: 2026-12-07T08:05:23Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/repository/repository.py
  - services/agent-orchestrator/app/schemas/sop_models.py
  - services/agent-orchestrator/tests/test/test_sop_models.py
  - services/agent-orchestrator/tests/test_sop_models.py
---
# Feature: Repository Layer & SOP Pydantic Models

## Description

The repository layer exposes CRUD over the §4.1 schema (projects, source_documents,
document_chunks, test_stories/test_scenarios/test_cases) and an FTS5 query API that retrieves
relevant document chunks via `MATCH` + rank, so `TestArchitect` pulls only the related sections
instead of stuffing whole files into prompts (§3). SOP Pydantic models mirror the §4.2 artifact
schema (`Story → Scenario → TestCase`, with preconditions, test_data, steps, postconditions and
automation_ref), validate every artifact before any write (§3), and default new cases to
`binding_status = "UNBOUND"` with `review_flag` set to `VERIFIED` or `ASSUMPTION_NEEDS_REVIEW`
according to source clarity (§4.1, §4.3).

## Business Intent

Make the GĐ1 exit criterion true at the storage boundary: whether input arrives from a short chat
or a large document, a valid `Story → Scenario → TestCase` tree lands in SQLite in `UNBOUND`
state without breaking the 15–25-case batch loop (§11), and later document-heavy generation can
query FTS5 for context instead of re-reading whole files (§3).

## Flow Summary

Main: an SOP artifact is received → Pydantic models parse and validate it against the §4.2 shape
→ on success the repository saves stories, scenarios and cases through the F-005 single-writer
queue with correct parent-child links and `binding_status = "UNBOUND"` (§3, §11); on failure a
validation error is raised and nothing is written (§3). Query: FTS5 `MATCH` + rank over
`document_chunks_fts` returns the relevant chunks for a Story/Scenario, diacritic-insensitive
(§4.1, §3). Read: the repository loads a project's full Story→Scenario→TestCase tree intact.

## Acceptance Criteria

- AC-13 (Must): Given a valid SOP artifact (Story → Scenario → TestCase per §4.2) and an existing project, when saved through the repository layer, then test_stories, test_scenarios and test_cases rows are created with correct parent-child links and every new case persisted with binding_status = 'UNBOUND'. Source: §3, §4.2, §11 (GĐ1).
- AC-14 (Must): Given a TestCase payload missing a required ISO/IEEE 29119 field (e.g. steps) or carrying an invalid value (e.g. a test_type outside the §3 Step-4 list), when parsed by the Pydantic SOP models, then validation fails and no row is written to SQLite. Source: §3, §4.2.
- AC-15 (Must): Given the §4.2 example artifact, when parsed into the Pydantic models and serialized back to JSON, then all fields — preconditions, test_data, steps (step_no/action/input_data/expected_result), postconditions and automation_ref — are preserved unchanged. Source: §4.2.
- AC-16 (Must): Given a case generated from ambiguous chat input where the agent inferred branches the user did not state, when the case is saved, then review_flag = 'ASSUMPTION_NEEDS_REVIEW' is persisted; and given a case that clearly matches explicit requirements or document content, review_flag = 'VERIFIED'. Source: §3 (Bước 1), §4.3, §12.
- AC-17 (Must): Given document chunks indexed in document_chunks_fts, when the repository runs an FTS5 MATCH query, then the matching chunks are returned with rank, and a query term without diacritics matches indexed content containing the diacritic form of the same word. Source: §3 (Bước 2), §4.1.
- AC-18 (Must): Given a saved Story→Scenario→TestCase tree, when the repository loads it for a project, then the hierarchy is reconstructed exactly — stories contain their scenarios, scenarios contain their cases — with no lost or re-parented nodes. Source: §11 [derived: the GĐ1 exit criterion requires a valid tree in SQLite].
- AC-19 (Should): Given the TestCase Pydantic model, when parsed, then binding_status accepts only 'UNBOUND' or 'BOUND' and defaults to 'UNBOUND', and review_flag accepts only 'VERIFIED' or 'ASSUMPTION_NEEDS_REVIEW'. Source: §4.1, §4.3.

## In Scope

- Pydantic SOP models mirroring §4.2: SopArtifact, Story, Scenario, TestCase, TestStep, AutomationRef.
- Validation of every artifact before any write, per §3 Step 3.
- Repository CRUD for projects, source_documents, document_chunks and test_stories/test_scenarios/test_cases.
- FTS5 `MATCH` + rank query API over document_chunks_fts (§3, §4.1).
- Full-tree read per project supporting the GĐ1 exit check (§11).

## Out of Scope

- Single-writer queue mechanism and FTS5 rebuild separation — F-005 (§13).
- Schema DDL and tokenizer definition — F-006 (§4.1).
- Repository write operations for execution_runs and healing_patches — GĐ2/GĐ3 consumers (§11).
- Generation logic (IntentRouter, Chunker, TestArchitect prompts) and SecretMasker — M-003/M-004 (§11).
- Binding (UNBOUND → BOUND), script generation and evidence storage — GĐ2/GĐ3 (§11).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| TestArchitectAgent | writer | Submits validated SOP artifacts (§3, §4.2) |
| Chunker / ingestion | writer | Stores documents and chunks; updates the FTS5 index (§3) |
| OrchestratorAgent | writer | Drives the Auto-Continuation batch loop (15–25 cases/batch, §3) |
| Repository readers | reader | FTS5 queries and tree loads (§3) |
| End user | none | Single local user, no auth/RBAC in MVP (§13 Q-04) |

## Entities

- SOP model classes from §4.2: SopArtifact (sop_version, project_id, stories), Story, Scenario, TestCase, TestStep, AutomationRef.
- Repository interfaces over the §4.1 tables: projects, source_documents, document_chunks (+ FTS5), test_stories, test_scenarios, test_cases.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-007-BR-1 | Validate with Pydantic first; write only after validation passes | every save | §3 |
| F-007-BR-2 | New test cases persist with binding_status = 'UNBOUND' | test_cases | §4.1, §11 |
| F-007-BR-3 | Inferred branches the user did not state carry review_flag = 'ASSUMPTION_NEEDS_REVIEW' | chat-generated cases | §3, §12 |
| F-007-BR-4 | Document context retrieval goes through FTS5 MATCH + rank, not whole-file reads | queries | §3 |

## Testing Strategy

(populated by qa stage)
