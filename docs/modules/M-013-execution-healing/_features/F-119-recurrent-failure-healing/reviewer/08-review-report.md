---
feature-id: F-119
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
# Review — F-119 Recurrent Failure Self-Healing (M-013)

**Validation revision**: `6ef096e5a7cdca225eea90c79a0275c1253b8bbc` (= HEAD). Byte check: `git diff --stat c18930e6d HEAD -- services/agent-orchestrator/app/agents/recurrent_healer.py services/agent-orchestrator/app/agents/runner_healer.py services/agent-orchestrator/app/repository/repository.py services/agent-orchestrator/tests/test/test_f119_recurrent_failure_healing.py` is empty — F-119 source, oracle and reviewed hunks are byte-identical to `c18930e6d`/`698dcc6e4`/`0f6008400`.
**Gates (fresh, this seat, at `6ef096e5a`)**: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`; `python scripts/check_layers.py` (repo root) → exit 0, `check_layers: OK — 235 file(s) scanned, imports clean`.
**QA receipts cited (QA owns acceptance execution; this seat did not re-run pytest)**: `qa/07-qa-report-w2.md` (validated at `3ff9069b7`, F-119 bytes identical to `6ef096e5a`) — oracle 19/19 (`run_call_00_nURmpsFvwM2nNGQ5aKRY9451`), declared 7-file suite 83/83 (`run_call_02_ruDSe8gbUmf2iHTbX77C7722`), ruff 0, check_layers 0; intermediate reds reported by QA were classified as the `qa-runner-mcp` capture race, not F-119. `qa/acceptance-map.json` lists 19 test names, all present in `tests/test/test_f119_recurrent_failure_healing.py:327-1049`, each importing the production modules it covers (production reach holds).
**Scope inspected**: `app/agents/recurrent_healer.py` (full, 245 lines), `app/agents/runner_healer.py:27-31,495-634`, `app/repository/repository.py:60-209,630-780`, `tests/test/test_f119_recurrent_failure_healing.py` (imports + 19 test defs), `qa/acceptance-map.json` (full). No `AP-CODE-*` mark (the advisory `except Exception` at `runner_healer.py:612-620` is the design-mandated fail-closed guard).

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| AC-61 conform | — | `recurrent_healer.py:38-68`; `runner_healer.py:523-529,558-581` | — | signature = `error_kind \| collapsed casefolded reason`; 3 equal labels+signatures → latest `evidence_refs`; hook runs only on recorded `FAIL` and `status != HEALED`, attaches `recurrent_healing` with `run_id` | none | — |
| AC-62 conform | — | `recurrent_healer.py:55-62`; `repository.py:637-654`; `runner_healer.py:559-571` | — | <3 runs, non-FAIL row, PASS in window or drifting signature → `None`, no key, no row; `list_case_runs` ordered `created_at DESC, rowid DESC`, returned oldest→newest | none | — |
| AC-63 conform | — | `recurrent_healer.py:81-82`; `runner_healer.py:582-585` | — | `locator` → `status="delegated"`, no repeat row; F-045 loop/thresholds (`0.65`/`0.85`), `max_attempts`, `insert_healing_patch` untouched | none | — |
| AC-64 conform | — | `recurrent_healer.py:71-116,174-245`; `repository.py:656-767` | — | `logic` → one `PENDING_APPROVAL` `PERSIST_DIFF_085` row, `old_selector=step:<n>`, `repeat:v1:` envelope, masked diff over `steps`; verdict stays `FAIL`, payload untouched | none | — |
| AC-65 conform | — | `recurrent_healer.py:101-116,160-171,220-227`; `repository.py:682-690,741-767` | — | `data` → one `PENDING_APPROVAL` row, `target=test_data:<key>`, masked `test_data` diff; list/set decode adds 4 keys; verdict/payload unchanged | none | — |
| AC-66 conform | — | `recurrent_healer.py:83-103,188-237`; `runner_healer.py:562-568,612-620` | — | Analyzer re-verifies bundle; unknown step, bad payload or invalid candidate → `InsufficientEvidence`/`None`; guard returns `insufficient_evidence`, no row, no verdict flip | none | — |
| AC-67 conform | — | `repository.py:174-203,741-752` | — | in-tx dedupe on `(case_id, PENDING_APPROVAL, kind, signature)` returns existing row with `deduplicated=True`; legacy rows keep exact 10-key `_HEALING_KEYS` shape | none | — |
| S-1 suggestion | low × possible | `recurrent_healer.py:111-115` | short `test_data` value (e.g. `"1"`) occurring as substring in an unrelated failure reason biases `logic`→`data` | `text in reason` substr check | optional: token boundary or min-length match in follow-up | backend-developer (backlog) |
| S-2 suggestion | low × rare | `repository.py:69,695-697` | `step:[0-9]+` accepts `step:02`; `evidence_refs` elements are not required to be mappings | regex/validation breadth | optional: tighten if a consumer parses targets strictly | backend-developer (backlog) |

**Security (no separate stage)**: all SQL bound-parameterized; run/case/project ownership re-checked inside the write transaction (`repository.py:726-740`); persisted `target`, `failure_signature`, `evidence_refs`, `unified_diff` pass `mask()` (`recurrent_healer.py:232,241-243`); no new outbound network/process path.

**Verdict: Pass** — AC-61..AC-67 conform on candidate `6ef096e5a`; fresh ruff and check_layers green; QA wave-2 receipts green on identical bytes; no blocking findings; S-1/S-2 are non-blocking backlog suggestions.

**Untested edges**: provider output variety beyond fixtures; concurrent dedupe race (serialized by `SingleWriterQueue`, no dedicated oracle); same-campaign re-record upsert as the 3rd streak run; host-level `qa-runner-mcp` capture flake observed by QA on identical bytes; pytest not re-run by this seat (QA owns acceptance execution).
