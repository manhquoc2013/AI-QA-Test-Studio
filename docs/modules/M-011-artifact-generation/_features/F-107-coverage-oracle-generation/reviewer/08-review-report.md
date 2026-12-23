---
feature-id: F-107
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23
---

## Gates cited
- ruff (`python -m ruff check app tests`, cwd `services/agent-orchestrator`, rev 672093c1d): pass — "All checks passed!".
- `python scripts/check_layers.py` (repo root, rev 672093c1d): pass — OK, 235 files scanned, imports clean.
- Oracle + regression suite: pytest is policy-denied for this seat; QA wave-2 receipt on `24452a304` (oracle `test_generator_oracle_quota.py` 7/7, regression 6 files 41/41) applies because `git diff --name-only 24452a304 HEAD -- app/generator tests/test/test_generator_oracle_quota.py` is empty (delivered bytes identical).
- Independent plain-Python repro on rev 672093c1d (cwd `services/agent-orchestrator`, exit 0): AC-7 Then==edges + `group:happy` (10 flows); AC-26 1 test/api_op (10/10); AC-31 140 entries == `target_ids` incl. 50 edges; AC-37 empty model 0 entries/0.0000; determinism (two constrained runs byte-equal, gaps sorted, timestamp-free); D6 required-rule expected non-empty, no bare `equals:`, 2 valid cases; AC-33 all 5 constraint kinds ≥2 cases across happy+negative/boundary; lint clean on 20 docs; `generate_all` writes `coverage_gaps.json` beside unchanged `coverage_matrix/1`; no raw email/secret in generated case fixtures; `generate_all` produces deterministic non-empty artifacts.

## Scope inspected
`app/generator/{coverage.py,oracle_gen.py,scenario.py,__init__.py}`, `tests/test/test_generator_oracle_quota.py`, design/00-design-plan.md, dev/05-dev-w1, qa/acceptance-map.json, qa/07-qa-report-w2.md; working tree clean for all delivered paths.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| S1 (code half resolved) | low × possible | `coverage.py:338-346` | Dead masked `"email"` key removed; concatenated sample at :346 matches existing `app/explorer/crawler.py:381-383` idiom to survive the outbound email masker; `input_type` provenance lacks a dedicated oracle node | current read; repro AC-33 input_type ok; suite green | Add `input_type` oracle node when QA owns the test file | qa-engineer |
| S2 | low × possible | `tests/test/test_generator_oracle_quota.py` | Orphan-edge flow (AC-37 `element_missing`) and gap-reason upgrade covered only by scratch repro, no oracle node | test file read | Add oracle node for orphan-edge flow and edge gap reason | qa-engineer |

## Verdict
Pass — no blocking findings on revision 672093c1d; delivered source is byte-identical to the previously Passed revision `24452a304` (empty diff on all F-107 paths, clean tree); B1–B3, D6 (`_then_expected`, `oracle_gen.py:108-115`) and S1 stay fixed; ruff + check_layers green and independent repro passes on current HEAD. S1/S2 remain non-blocking QA test-node recommendations.

## Untested edges
Full pytest suite not re-executed by this seat (policy-denied; QA w2 receipt on identical bytes cited); `generate_all` end-to-end with a `required` element on the full chain (unit + repro path only); `test_generator_module_gate.py` forbidden-token scan covered only by the validated suite run.
