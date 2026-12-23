---
feature-id: F-107
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23
---

## Gates cited
- ruff (`python -m ruff check app tests`, cwd `services/agent-orchestrator`, rev aa5e4cd81): exit 0 — "All checks passed!".
- `python scripts/check_layers.py` (repo root, rev aa5e4cd81): exit 0 — OK, 235 files scanned, imports clean.
- Independent plain-Python repro (this seat, rev aa5e4cd81, cwd `services/agent-orchestrator`): exit 0 — AC-7 Then==edges + single `group:happy` on 10 flows (lint clean); AC-26 1 test/api_op (10/10); AC-31 140 entries == `target_ids` incl. 50 `edge`; AC-33 ≥2 labelled cases for required/pattern/maxlength/options/input_type; AC-37 empty model 0 entries/0.0000 and flow `SHORTFALL/no_boundary_evidence`; D6 no bare `equals:` + non-empty text assertion; S1 keys/samples; two constrained runs byte-equal, gaps JSON sorted/timestamp-free; `generate_all` writes `coverage_gaps.json` beside unchanged `coverage_matrix/1`, 0-byte regen; no `app.agents`/`AgentRuntime`/`eval(`/`subprocess` in `app/generator`.
- White-box gate for F-107 now declared (`docs/intel/_gates.json:161-164`: oracle + 6-suite commands); exact-file pytest is policy-blocked for this seat → QA wave-2 receipt requeued by 0eccaf48c, due at release. Prior QA receipts on byte-identical delivered code (archived rev 2d70e98f5): oracle 7/7, 6-suite regression 41/41.

## Scope inspected
Full read: `app/generator/coverage.py` (976 L), `oracle_gen.py` (506 L), `scenario.py` (369 L), `__init__.py` (226 L), `tests/test/test_generator_oracle_quota.py` (1040 L; `qa/acceptance-map.json` 23 rows covering AC-31..AC-37). `git diff --name-only 24452a304 HEAD -- services/agent-orchestrator/app/generator services/agent-orchestrator/tests/test/test_generator_oracle_quota.py` is empty (delivered bytes identical to previously Passed 24452a304); `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui` clean at aa5e4cd81 (validation revision).

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| S1-fixed | — | `app/generator/coverage.py:338-346` | none | dead `"email"` literal key absent; concatenated sample kept, lookup `.get(kind)` only, output unchanged | none (verified held) | — |
| D6-verified | — | `app/generator/oracle_gen.py:108-115` | none | required rule emits non-empty expected text and text assertion, no bare `equals:` | none (verified held) | — |
| S2-recommendation (non-blocking) | low × possible | `tests/test/test_generator_oracle_quota.py` | orphan-edge flow `element_missing`, gap-reason upgrade and `input_type` sample provenance have no oracle node | dev handoff "Tests owed"; oracle covers AC-31..AC-37 only | add oracle nodes | qa-engineer |

Verdict — **Pass**: B1–B3, D6 and S1 verified fixed on current bytes; delivered code/tests are byte-identical to Passed 24452a304; deterministic, LLM-free, masked-placeholder-only samples, write paths confined to artifact root, and AC-7 Then==edges / AC-26 1 test/api_op / `coverage_matrix/1` contract compatibility reproduced.

## Untested edges
- Exact-file pytest and 6-suite regression not executable by this seat (policy-blocked); QA wave-2 requeued receipt due at release on aa5e4cd81.
- Rendered UI not applicable (no UI path touched); orphan-edge/gap-upgrade/input_type-provenance oracle nodes deferred to qa-engineer (non-blocking).
