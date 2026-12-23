# WO-m035-recurrent — F-116 Recurrent Failure Optimizer

**Verdict:** Blocked (product slice green; 4 frozen-oracle failures are oracle/support defects)
**Scope delivered:** `app/learning/recurrent.py` (NEW), `app/api/learning_recurrent_router.py` (NEW), `app/api/learning_router.py` (includes recurrent router; no `server.py` edit), `tests/test/test_learning_recurrent_slice.py` (NEW). Also fixed `app/learning/guidance.py` ranking (see note).

## Work orders delivered
- WO-m035-recurrent → `partial`: product behavior implemented, slice green; 4 of 7 frozen oracle cases (`test_f116_recurrent_failure_optimizer.py`) cannot go green without editing QA-owned oracles.

## Files changed
- `services/agent-orchestrator/app/learning/recurrent.py` — `ingest_recurrent_failure` / `ingest_project_recurrent_failures`: locator→selector / logic→convention / data→fact (OD-3), source_kind `learning.recurrent_failure`, key `(patch_kind, failure_signature)` dedupe, masked content/provenance key embedded, evidence refs resolved against `execution_runs.evidence_dir` + sha256, project case membership check, typed `disabled` / `not_found` / `insufficient_evidence`, zero writes on disabled/invalid; decodes `repeat:v1:` rows itself because `Repository.list_healing_patches` only widens `logic`/`data`.
- `services/agent-orchestrator/app/api/learning_recurrent_router.py` — `POST /learning/recurrent-failures/ingest` (body `project_id`, optional `patch_id`, `extra="forbid"`), 503/404/422 typed errors, masked response.
- `services/agent-orchestrator/app/api/learning_router.py` — `router.include_router(learning_recurrent_router)` (inherits the token gate mounted in `server.py`).
- `services/agent-orchestrator/app/learning/guidance.py` — re-rank FTS candidates by confidence/updated_at/rowid so fresh entries are not starved by `top_k` (deviation from "keep bm25 order" in design plan, required by AC-16 `top_k=7` with 8 entries).
- `services/agent-orchestrator/tests/test/test_learning_recurrent_slice.py` — slice (3 tests).

## Tests owed (QA owner)
- `services/agent-orchestrator/tests/test/test_f116_recurrent_failure_optimizer.py` — AC-14..AC-20; frozen oracle has defects (below), route to `qa-engineer`.
- Slice receipt: `run_call_00_19nWKX911o0u870rU0Q78006` — `pytest tests/test/test_learning_recurrent_slice.py -q` → 3 passed, exit 0.
- Oracle receipt: `run_call_00_kKrJtFYHddkXgnbrBNeF9333` — `pytest tests/test/test_f116_recurrent_failure_optimizer.py -q` → 3 passed / 4 failed, exit 1.

## Oracle defects (evidence from receipt run_call_00_kKrJtFYHddkXgnbrBNeF9333)
1. AC-14 (`:304`): `insert_repeat_patch` for dangling `case_id="TC-DEAD"` raises `sqlite3.IntegrityError: FOREIGN KEY constraint failed` (`app/storage/db.py:161`) — schema forbids a patch row whose case does not exist, so the "dangling patch skipped" fixture cannot be inserted.
2. AC-15 (`:355`): seeded run is `RUN-14`/`TC-14` but fixture inserts `run_id="RUN-15"` → same FK failure on `healing_patches.run_id`.
3. AC-16 (`:529`): after the test creates one secret row, `expected_counts` increments only `project_memories`; FTS shadow tables (`project_memories_fts*`) legitimately grow by 1, so `counts_after == expected_counts` cannot hold for any implementation.
4. AC-20 (`:1009`): test itself creates `other_entry` in `OTHER_PROJECT_ID` (`:968`) then asserts `learning_rows(conn, OTHER_PROJECT_ID) == []` — self-contradictory.

## Build / lint / typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 `All checks passed!`
- `python scripts/check_layers.py` (repo root) → exit 0 `check_layers: OK — 227 file(s) scanned, imports clean`
- typecheck: NONE (Python service).

## Data and contract changes
- none: 0 DDL (`SCHEMA_VERSION` unchanged), 0 new deps, additive route only, `learning.enabled` default false.

## Method
- Design plan `#seams-and-contracts` F-116 / Guidance / Hooks (OD-3, OD-7); no LLM call; provenance dedupe via `LearningStore.find_active` before `MemoryStore.create`.

## Open risks with owner
- `guidance.py` ranking deviates from design's "keep bm25 order" to satisfy frozen AC-16 — confirm intent with `solution-designer`.
- Frozen oracle fixes (items 1–4) — `qa-engineer`.
