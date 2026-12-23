---
feature-id: F-119
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23T10:30:00Z
---
# Code Review — F-119 Recurrent Failure Self-Healing (M-013)
**Validation revision**: `71f543986899bf00da15e4c88b1222dd81df85db` (= `HEAD`). `git diff --stat c18930e6d HEAD --` and `git diff --stat 52327d73d HEAD --` over `recurrent_healer.py`, `runner_healer.py`, `repository.py`, `test_f119_recurrent_failure_healing.py` are both empty — F-119 bytes are byte-identical to the dev delivery commit and the reviewed base.
## Gates cited (run fresh at 71f543986)
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 `All checks passed!`
- `python scripts/check_layers.py` (repo root) → exit 0 `check_layers: OK — 235 file(s) scanned, imports clean`
- QA wave-2 receipt (cited, not re-run by this seat): `qa/07-qa-report-w2.md` — oracle 19/19 (`run_call_01_Wk061IUhCB94WYYpNhs25373`), declared 7-file regression suite 83/83 (`run_call_02_r6arC5j4qFnyxvbUv1Fw6693`), recorded at `1d8c3a244` on identical F-119 bytes (diff empty vs HEAD).
## Scope inspected
`app/agents/recurrent_healer.py` (full, 245 lines), `app/agents/runner_healer.py:370-640`, `app/repository/repository.py:50-205,460-768`, `tests/test/test_f119_recurrent_failure_healing.py` (full, 19 tests / 1075 lines), plus consumer `app/learning/recurrent.py`. No sampling.
## AC conformance (AC-61..AC-67)
| AC | Verdict | Evidence |
|---|---|---|
| AC-61 | conforms | `recurrent_healer.py:38-68` signature + 3-run guard; `runner_healer.py:523-529,558-581` FAIL-only hook, `recurrent_healing` outcome, Analyzer-verified latest refs. |
| AC-62 | conforms | `recurrent_healer.py:55-62`; `runner_healer.py:559-571` all-FAIL + detect; `repository.py:637-654` latest-3 oldest→newest (`created_at DESC, rowid DESC`). |
| AC-63 | conforms | `recurrent_healer.py:81-82` locator short-circuit; `runner_healer.py:583-585` `delegated`, no row; F-045 branch/thresholds (`0.65/0.85`, `max_attempts`) untouched (`runner_healer.py:443-460`). |
| AC-64 | conforms | `recurrent_healer.py:71-116,139-157,174-245` logic classify, `step:<n>` target, masked diff; `repository.py:656-767` one `PENDING_APPROVAL` `PERSIST_DIFF_085` row with `repeat:v1:` envelope; list/set decode; verdict FAIL, payload untouched. |
| AC-65 | conforms | `recurrent_healer.py:101-116,160-171` data signals, `test_data:<key>` target, masked diff; stored `test_data` unchanged. |
| AC-66 | conforms | `runner_healer.py:612-620` any failure → `insufficient_evidence`, no row, verdict FAIL; `recurrent_healer.py:83-100,188-234` raise/None on unknown step or invalid candidate; Analyzer tamper check. |
| AC-67 | conforms | `repository.py:741-752` in-tx PENDING dedupe on (case, kind, signature); `repository.py:174-203` prefix-scoped decode keeps legacy 10-key locator shape. |
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| suggestion | medium × possible | `services/agent-orchestrator/app/agents/recurrent_healer.py:114` | a short `test_data` value (`1`, `USD`) occurring as a substring of the reason text classifies a `logic` defect as `data`, targeting the wrong document | raw `text in reason` match on `str(value)` | narrow to token/placeholder boundary match; design-sanctioned today | backend-developer (with solution-designer) |
| suggestion | low × possible | `services/agent-orchestrator/app/agents/runner_healer.py:564-568` | all 3 bundles are Analyzer-verified, so a missing older-run bundle yields `insufficient_evidence` even when the latest bundle is intact (stricter than AC-61/BR-23 minimum) | comprehension over all `rows`, not only `rows[-1]` | keep fail-closed (document) or verify latest only | backend-developer |
| suggestion | low × possible | `services/agent-orchestrator/app/agents/runner_healer.py:612-620` | a DB write failure on insert is reported as `insufficient_evidence`, conflating persistence fault with evidence failure | single broad `except Exception` | add a `persist_failed` branch around `insert_repeat_healing_patch` (tx already rolled back; verdict unchanged) | backend-developer |
No blocking findings. Security lane check (no separate security stage): SQL is bound-parameterized; persisted diff/target/signature/refs pass `mask()` (`recurrent_healer.py:232,241-243`); no new outbound seam, route or schema change (`migrations.py` untouched, 0 DDL); run/case/project ownership and idempotency re-checked inside the write transaction (`repository.py:726-752`).
## Verdict
**Pass** — AC-61..AC-67 conform on candidate `71f543986899bf00da15e4c88b1222dd81df85db`; fresh gates green (ruff exit 0, check_layers OK — 235 files); QA wave-2 Pass stands on byte-identical F-119 code; three non-blocking suggestions only.
## Untested edges
- `tests/test/test_f119_recurrent_failure_healing.py` reviewed statically and via QA wave-2 receipt; not re-executed by this seat (suite runs belong to the test seat).
- No rendered UI/HTTP surface newly introduced; `list_healing_patches`/`set_healing_patch_status` decode verified at repository contract only.
