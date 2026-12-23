---
module: M-035
stage: engineering-backend-developer-wave-1
wave: 1
work_order: WO-m035-misunderstanding
verdict: Blocked
---
## Work orders delivered
- WO-m035-misunderstanding (F-115, AC-8..AC-13, AC-18): implemented (product slice) — `scan_misunderstandings` over frozen `evaluate_cases`; flagged-only entry write (masked hint, provenance+key dedupe), proposals advice-only, disabled/downstream-disabled/error paths 0 writes; route `POST /learning/misunderstanding-scan` behind existing bearer gate, `extra="forbid"` body, typed F-127 errors. Blocked on two frozen-oracle/F-127 items below that are outside this seat's write scope.

## Files changed
- NEW `services/agent-orchestrator/app/learning/misunderstanding.py`; NEW `.../tests/test/test_learning_misunderstanding_slice.py`; edited `.../app/api/learning_router.py` (body model + route + `CrossModelError` mapping).

## Tests owed (test seat / QA)
- cwd `services/agent-orchestrator`: `python -m pytest tests/test/test_f114_coverage_gap_synthesis.py tests/test/test_f115_misunderstanding_detector.py tests/test/test_learning_core_slice.py tests/test/test_learning_misunderstanding_slice.py -q` → receipt `run_call_00_GZeoYKKYYjJD1m0LDeZR9729`, 24 passed / 2 failed / 26, exit 1. Slice 5/5 green; F-114 7/7 green; F-115 AC-8/9/10/12 green; AC-11/AC-13 fail (details below).
- Slice guards: flagged-only one active row + provenance/masked hint (AC-8/12), key dedupe created=false + verdict drift new row (AC-9), disabled/error 0 writes (AC-10), default ids/no_cases, route body contract. No oracle edited.

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 `All checks passed!`.
- `python scripts/check_layers.py` (cwd `.`) → exit 0 `check_layers: OK — 219 file(s) scanned, imports clean`.
- typecheck: NONE (Python service). Acceptance pytest command exits 1 (two blockers below).

## Data and contract changes
- none: 0 DDL (`SCHEMA_VERSION` unchanged), 0 new deps, no M-023/M-030 edits, no commit. Reuses `project_memories` via `MemoryStore`, `source_kind="learning.misunderstanding"`.

## Method
Design plan `#seams-and-contracts` F-115: `evaluate_cases` is the only judge (no self LLM call/model pick); flagged results write `kind="decision"` entry with deterministic content + provenance (`key`+fields), dedupe via `find_active` on key before create.

## Open risks / blockers with owner
- **BLOCKER ORACLE_TEST_DEFECT (qa-engineer)** — AC-11 `test_f115_misunderstanding_detector.py:403` compares full `snapshot_counts` after a non-JSON judge error; AgentRuntime retries 3 attempts, each appends an `llm_usage` row (1→4) while cases/flags/entries stay untouched (cf. F-127 AC-19 asserts only `_case_row`). Fix: exclude `llm_usage` from that comparison.
- **BLOCKER GROUNDING_QUERY_MISMATCH (qa-engineer; F-127 owner if grounding should relax)** — AC-13 seed `:572-579` puts `api_key:` in title, `password:` in chunk; F-127 `_ground_case` (`app/evaluation/cross_model.py:210-219`) ANDs tokens per full/per-field query, so no field matches → `no_requirement_context` (0 judge calls, 0 entries), scanned==1. Fix seed so one field's tokens are in the chunk (F-127 AC-20 style), keeping masking assertions.
