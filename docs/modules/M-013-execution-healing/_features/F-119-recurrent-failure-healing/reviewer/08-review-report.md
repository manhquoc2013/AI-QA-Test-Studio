---
feature-id: F-119
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
# Review — F-119 Recurrent Failure Self-Healing (M-013)

**Validation revision**: `d0fe867697d8e4463303395a21041e05cb47b6ec` (= HEAD). Byte check: `git diff --stat c18930e6d HEAD -- recurrent_healer.py runner_healer.py repository.py test_f119_recurrent_failure_healing.py` and `git diff --stat f5a10b169 HEAD -- <same 4 paths>` are both empty; `git diff --stat 0f6008400 HEAD -- <4 paths>` shows only `repository.py +124` (unrelated F-106/F-108/F-121 additive helpers; F-119 hunks unchanged). F-119 code and oracle bytes are identical to the previously reviewed revision.
**Gates (fresh, this seat, at `d0fe86769`)**: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`; `python scripts/check_layers.py` (repo root) → exit 0, `check_layers: OK — 235 file(s) scanned, imports clean`.
**QA receipts cited (QA owns acceptance execution; this seat did not re-run pytest)**: `qa/07-qa-report-w2.md` (archived at `.archive/2026-12-23T11-00-28Z/qa/07-qa-report-w2.md`, validated at `c18930e6d`, F-119 bytes identical to candidate) — oracle 19/19 (`run_call_00_SJPG1q51vf9OYONcWqYM7663`), 7-file declared suite 83/83 (`run_call_00_PP4dp14rsMYPuedgi3DB3516`), WO battery 74/74 (`run_call_00_0WrlKbd88YwuekP3afyq3758`), ruff 0, check_layers 0; `qa/acceptance-map.json` lists the 19 test names, all present in `tests/test/test_f119_recurrent_failure_healing.py:327-1049` and importing production `app.agents.runner_healer`/`app.repository.repository` (production reach holds).
**Scope inspected**: `app/agents/recurrent_healer.py` (full, 245 lines), `app/agents/runner_healer.py:27-31,495-634`, `app/repository/repository.py:60-209,630-780`, `tests/test/test_f119_recurrent_failure_healing.py` (imports + 19 test defs), `qa/acceptance-map.json` (full). No `AP-CODE-*` mark observed (the advisory `except Exception` at `runner_healer.py:612-620` is the design-mandated fail-closed guard).

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| AC-61 conform | — | `recurrent_healer.py:38-68`; `runner_healer.py:523-529,558-581` | — | signature = `error_kind \| collapsed casefolded reason`; 3 equal labels+signatures return latest `evidence_refs`; hook runs only on recorded `FAIL` and `status != HEALED`, attaches `recurrent_healing` to the run result with `run_id` | none | — |
| AC-62 conform | — | `recurrent_healer.py:55-62`; `repository.py:637-654`; `runner_healer.py:559-571` | — | <3 runs, non-FAIL row, PASS in window or drifting signature → `None`, no key, no row; `list_case_runs` ordered `created_at DESC, rowid DESC` and returned oldest→newest | none | — |
| AC-63 conform | — | `recurrent_healer.py:81-82`; `runner_healer.py:582-585` | — | `locator` → `status="delegated"`, no repeat row; F-045 loop/thresholds (`0.65`/`0.85`), `max_attempts` and `insert_healing_patch` untouched | none | — |
| AC-64 conform | — | `recurrent_healer.py:71-116,174-245`; `repository.py:656-767` | — | `logic` → one `PENDING_APPROVAL` `PERSIST_DIFF_085` row, `old_selector=step:<n>`, `repeat:v1:` envelope, masked diff over `steps`; verdict stays `FAIL`, payload untouched | none | — |
| AC-65 conform | — | `recurrent_healer.py:101-116,160-171,220-227`; `repository.py:682-690,741-767` | — | `data` → one `PENDING_APPROVAL` row, `target=test_data:<key>`, masked `test_data` diff; list/set decode adds 4 keys; verdict/payload unchanged | none | — |
| AC-66 conform | — | `recurrent_healer.py:83-103,188-237`; `runner_healer.py:562-568,612-620` | — | Analyzer re-verifies bundle; unknown step, bad payload or invalid candidate → `InsufficientEvidence`/`None`; guard returns `insufficient_evidence`, no row, no verdict flip | none | — |
| AC-67 conform | — | `repository.py:174-203,741-752` | — | in-tx dedupe on `(case_id, PENDING_APPROVAL, kind, signature)` returns existing row with `deduplicated=True`; legacy rows keep exact 10-key `_HEALING_KEYS` shape | none | — |
| S-1 suggestion | low × possible | `recurrent_healer.py:111-115` | short `test_data` value (e.g. `"1"`) occurring as a substring in an unrelated failure reason biases classification `logic`→`data` | `text in reason` substr check (design heuristic) | optional: token-boundary or min-length match in a follow-up | backend-developer (backlog) |
| S-2 suggestion | low × rare | `repository.py:69,695-697` | `step:[0-9]+` accepts `step:02`; `evidence_refs` elements are not required to be mappings | regex/validation breadth | optional: tighten if a consumer parses targets strictly | backend-developer (backlog) |

**Security (no separate stage)**: all SQL bound-parameterized; run/case/project ownership re-checked inside the write transaction (`repository.py:726-740`); persisted `target`, `failure_signature`, `evidence_refs` and `unified_diff` pass `mask()` (`recurrent_healer.py:232,241-243`); no new outbound network/process path; no secret handling change.

**Verdict: Pass** — AC-61..AC-67 conform on candidate `d0fe86769`; fresh ruff and check_layers green; QA wave-2 receipts green on byte-identical paths; no blocking findings; S-1/S-2 are non-blocking backlog suggestions.

**Untested edges**: provider output variety beyond fixtures; concurrent dedupe race (serialized by `SingleWriterQueue`, no dedicated oracle); same-campaign re-record upsert as the 3rd streak run; pytest not re-run by this seat (QA owns acceptance execution).
