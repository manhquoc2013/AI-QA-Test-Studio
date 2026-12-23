---
feature-id: F-119
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-22T11:10:00Z
---
## Gates cited
- QA wave-2 `qa/07-qa-report-w2.md` on rev `d68d261e9`: 19 F-119 oracles + 55 regression → 74 passed; ruff clean; check_layers clean (release joins this receipt; no pending QA).
- Reviewer ran on `d68d261e9` (cwd services/agent-orchestrator): `python -m ruff check app tests` → exit 0, `All checks passed!`; `python scripts/check_layers.py` → exit 0, `OK — 207 file(s) scanned, imports clean`.
## Scope inspected
- Delivered diff: `app/agents/recurrent_healer.py` (new), `app/agents/runner_healer.py:27-32,513-620`, `app/repository/repository.py:19,55-70,141-183,517-710,930-1004`, `tests/test/test_f119_recurrent_failure_healing.py`; no `migrations.py` change; F-119 paths clean vs HEAD.
- All authorization, persistence-write, dedupe and masking hunks read in full; oracle harness `:1-260` sampled via greps and QA run; parallel F-118 video hunks in `runner_healer.py` are out of scope.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| suggestion | low × possible | services/agent-orchestrator/app/agents/runner_healer.py:543-575 | a re-record inside the same campaign keeps the row's original `execution_runs.id` (repository.py:970-983) while the new attempt's evidence lands under the new run_id, so Analyzer reads the earlier attempt's bundle (or fails closed as insufficient_evidence) | repository.py:970-995; analyzer.py:48-54; pre-existing F-052 one-row-per-(campaign,case) upsert | analyse via the row's `evidence_dir`/latest request run_id; needs a design note | solution-designer |
| suggestion | low × possible | services/agent-orchestrator/app/agents/recurrent_healer.py:101-115 | a short `test_data` value (e.g. `"1"`) matches `text in reason` as a substring and biases classification toward `data`; impact bounded because `build_repeat_patch` rejects a shape-mismatched diff (returns None) | recurrent_healer.py:107,188-234 | optionally require exact token / minimum length; rule matches design-plan contract | business-analyst |
## Verdict
Pass — AC-61..AC-67 match the design plan (streak N=3, FAIL-only hook, locator delegation, masked logic/data `repeat:v1:` PENDING_APPROVAL row, 0-DDL legacy decode, in-tx dedupe, validation/ownership guards, parameterised SQL, mask before persist); 0 blockers, 2 non-blocking suggestions.
## Untested edges
- No oracle drives the same-campaign re-record upsert as the 3rd streak run.
- Oracle harness lines 1-260 not read in full (QA wave-2 run executed all 19).
- No rendered-UI surface in scope.
