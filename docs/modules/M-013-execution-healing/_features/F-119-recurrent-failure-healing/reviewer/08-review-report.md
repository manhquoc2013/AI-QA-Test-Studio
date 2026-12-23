---
feature-id: F-119
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
# Review — F-119 Recurrent Failure Self-Healing (M-013)

**Validation revision**: `f5a10b1692441610f2f3d056cce3f171252f5a40` (HEAD `e7451bb564`; diffs `f5a10b169..HEAD`, `f70dff7d3..HEAD`, `c18930e6d..HEAD` over the 4 F-119 paths are all empty — bytes identical).

**Gates (fresh, this seat)**: `python -m ruff check app tests` (cwd services/agent-orchestrator) → exit 0 `All checks passed!`; `python scripts/check_layers.py` (repo root) → exit 0 `check_layers: OK — 235 file(s) scanned, imports clean`. Upstream: qa/07-qa-report-w1.md oracle 19/19 on these bytes; `qa/acceptance-map.json` lists 19 test names, all present in `tests/test/test_f119_recurrent_failure_healing.py:327-1049` and importing `RunnerHealer`/`Repository` (production reach holds). QA wave-2 receipt pending — due at release.

**Scope inspected**: `app/agents/recurrent_healer.py` (full), `app/agents/runner_healer.py:27-31,400-620`, `app/repository/repository.py:19,64-203,470-767`, `tests/test/test_f119_recurrent_failure_healing.py` (imports + 19 test defs).

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| AC-61 conform | — | `recurrent_healer.py:38-68`; `runner_healer.py:558-581` | — | signature = `error_kind \| collapsed casefolded reason`; 3 equal labels+signatures; returns latest `evidence_refs` | none | — |
| AC-62 conform | — | `recurrent_healer.py:55-62`; `repository.py:637-654`; `runner_healer.py:560-571` | — | <3 runs / PASS in window / verdict≠FAIL → no key, no row; `list_case_runs` oldest→newest, `created_at DESC, rowid DESC` | none | — |
| AC-63 conform | — | `recurrent_healer.py:81-82`; `runner_healer.py:443-460,583-585` | — | locator label → `delegated`, no repeat row; F-045 thresholds/`max_attempts` unchanged | none | — |
| AC-64/65 conform | — | `recurrent_healer.py:71-116,174-245`; `repository.py:656-767` | — | one `PENDING_APPROVAL` `PERSIST_DIFF_085` row, `repeat:v1:` envelope, `old_selector=step:<n>`/`test_data:<key>`, masked diff/refs, run+case+project ownership checked in-tx; verdict/payload untouched | none | — |
| AC-66 conform | — | `recurrent_healer.py:83-103,188-237`; `runner_healer.py:558-620` | — | Analyzer re-verifies bundle; unknown step/bad payload/candidate → `InsufficientEvidence` or `None`; guard returns `insufficient_evidence`, no row, no verdict flip | none | — |
| AC-67 conform | — | `repository.py:174-203,741-752` | — | in-tx dedupe on `(case_id, PENDING_APPROVAL, kind, signature)`; legacy rows keep exact 10-key `_HEALING_KEYS` shape | none | — |
| Suggestion | low × possible | `recurrent_healer.py:114` | short `test_data` value (e.g. `"1"`) matching inside an unrelated reason biases `logic`→`data` | plain substring `text in reason`, design heuristic | word-boundary/min-length match in a follow-up | backend-developer |
| Suggestion | low × rare | `repository.py:69,695-697` | `step:[0-9]+` accepts `step:02`; `evidence_refs` elements not required to be mappings | regex/validation breadth | tighten if a consumer parses targets strictly | backend-developer |

**Security (no separate stage)**: SQL parameterized; run ownership re-checked inside write tx; persisted target/signature/refs/diff pass `mask()`; no new outbound path; no `AP-CODE-*` marks (catch at `runner_healer.py:612-620` is the design-mandated advisory guard).

**Verdict: Pass** — AC-61..AC-67 conform on `f5a10b169`; no blocking findings.

**Untested edges**: provider output variety beyond fixtures; concurrent dedupe race (serialized by SingleWriterQueue, no dedicated oracle); QA wave-2 combined battery (pending, due at release).
