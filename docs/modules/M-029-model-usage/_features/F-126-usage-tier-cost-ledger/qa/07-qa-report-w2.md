---
module: M-029
feature: F-126
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
candidate-revision: 1913314b8f1645d017e54250d9ccdb3089f1b833
source: ba/00-lean-spec.md; feature-brief.md; design/00-design-plan.md; qa/acceptance-map.json; dev/05-dev-w1-f-126-usage-tier-cost-ledger.md; qa/07-qa-report-w1.md
---

# QA Wave-2 Report — F-126 Usage & Cost Ledger by Routing Tier

## Summary
- **Verdict: Pass** (re-verified fresh on re-dispatch attempt 8; prior attempts' Pass envelopes were refused by a seat-mutation shadow charge on the shared tree — `docs/intel/_run-claim.json` and other lanes' docs commits — not by any finding on F-126).
- Validation candidate `1913314b8f1645d017e54250d9ccdb3089f1b833` is an ancestor of current HEAD `541e2e939`; `git diff --stat 1913314b8 HEAD` is empty for `services/agent-orchestrator/app/llm/usage.py`, all F-126 mapped test files and `qa/acceptance-map.json`; `git diff --stat de724efc3 HEAD` is also empty for the same paths, and `git status --porcelain` targeted at them is clean.
- Exact-file suite (cwd `services/agent-orchestrator`): `pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → exit 0, **83 passed / 0 failed** (8.44s), fresh receipt `run_call_01_zc6EhRQBUkBOwxy6zjZx0173`.
- Pricing-catalog entry (AC-22): `pytest tests/test/test_pricing_catalog.py -q` → exit 0, **7 passed / 0 failed** (1.90s), fresh receipt `run_call_02_vRqEX6fPaRbC4N4d3z7n3145`.
- Lint: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`.
- Acceptance map `qa/acceptance-map.json`: **33/33 entries resolve** to real `def test_*` functions in their declared files — 21 in `test_usage_tier_ledger.py`, 7 in `test_usage_ledger.py`, 1 in `test_pricing_catalog.py`, 2 in `test_budget_guard.py`, 2 in `test_usage_migration_v8.py` (grep-verified, 2026-12-23).
- Oracle fix intact: `test_usage_tier_ledger.py:883-924` keys `entries` by `(role, model)` (line 887), asserts ascending `(role, model)` order (884-886), 8 distinct entries (888), and per-pair assertions for every scenario (mixed priced/unpriced, zero × 2 models, unpriced-zero, zero-priced, priced-plus-unpriced-zero priced/unpriced). All other tests and assertions unchanged.
- AC-24 holds: M-034 key renamed to `models.routing_bindings` (commit `109ee8511`), so no shipped key contains `tier`.
- No app source, test file, `qa/acceptance-map.json`, or `docs/intel/_run-claim.json` was modified by this stage.
- Shared-tree note: while this seat's checks ran, other lanes advanced HEAD (`1913314b8` → `5c6a54a3f` → `508ceec11` → `541e2e939`) with commits touching `docs/intel/_run-claim.json` and other modules' docs only; none touch F-126 files. Per dispatch instruction the verdict envelope carries the single infra blocker `SEAT_MUTATION_SHADOW`; the substantive QA verdict on F-126 is **Pass**.

## Executed checks (fresh receipts; cwd `services/agent-orchestrator`)
| Check | Command | Outcome | Receipt / evidence |
|---|---|---|---|
| F-126 oracle + M-029 suites | `pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` | exit 0: 83 passed, 0 failed (8.44s) | `run_call_01_zc6EhRQBUkBOwxy6zjZx0173` (wave-2, fresh) |
| Pricing catalog entry (AC-22) | `pytest tests/test/test_pricing_catalog.py -q` | exit 0: 7 passed, 0 failed (1.90s) | `run_call_02_vRqEX6fPaRbC4N4d3z7n3145` (wave-2, fresh) |
| Lint | `python -m ruff check app tests` | exit 0: `All checks passed!` | lint tool, wave-2, 2026-12-23 |
| Acceptance map resolution | grep `^def test_` across the 5 mapped files + 33 entries in `qa/acceptance-map.json` | 33/33 resolve (21 + 7 + 1 + 2 + 2) | grep, wave-2, 2026-12-23 |
| Revision / content integrity | `git rev-parse HEAD`; `git merge-base --is-ancestor 1913314b8 HEAD`; `git diff --stat 1913314b8 HEAD -- app/llm/usage.py tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py tests/test/test_pricing_catalog.py qa/acceptance-map.json`; `git diff --name-only`; `git status --porcelain -- <F-126 files>` | ancestor of HEAD `541e2e939`; diff empty; whole-tree content diff empty; targeted status empty | git, wave-2, 2026-12-23 |

## Acceptance map (33 entries)
| AC | Entries | Files |
|---|---|---|
| AC-19 | 7 (5 new + 2 reused) | `test_usage_tier_ledger.py`, `test_usage_ledger.py` |
| AC-20 | 4 (3 new + 1 reused) | `test_usage_tier_ledger.py`, `test_usage_migration_v8.py` |
| AC-21 | 5 (4 new + 1 reused) | `test_usage_tier_ledger.py`, `test_usage_ledger.py` |
| AC-22 | 5 (3 new + 2 reused) | `test_usage_tier_ledger.py`, `test_pricing_catalog.py`, `test_usage_ledger.py` |
| AC-23 | 4 (3 new + 1 reused) | `test_usage_tier_ledger.py`, `test_usage_ledger.py` |
| AC-24 | 8 (3 new + 5 reused) | `test_usage_tier_ledger.py`, `test_usage_ledger.py`, `test_budget_guard.py`, `test_usage_migration_v8.py` |

All 33 entries executed in the two green runs above.

## Recommendations (non-blocking)
- Other lanes churn the shared tree (`docs/intel/_run-claim.json`, `docs/JOURNAL.md`, other modules' state/docs) while wave-2 seats run; this attempt re-ran all three checks fresh and did not touch those files.
- `git status --porcelain` over the whole repo can show transient `M` entries from concurrent index/stat refresh; `git diff --name-only` is empty, so they are not content changes and do not affect this verdict.

## Journal line (for `docs/JOURNAL.md`, outside this seat's write scope)
"F-126 wave-2 QA verification (attempt 8) on validation candidate 1913314b8 (ancestor of HEAD 541e2e939; F-126 files identical, `git diff` empty): pytest test_usage_tier_ledger + test_usage_ledger + test_budget_guard + test_usage_migration_v8 → 83 passed (run_call_01_zc6EhRQBUkBOwxy6zjZx0173); test_pricing_catalog → 7 passed (run_call_02_vRqEX6fPaRbC4N4d3z7n3145); ruff check app tests exit 0; acceptance map 33/33 entries resolve; verdict Pass (envelope carries SEAT_MUTATION_SHADOW for other lanes' shared-docs commits during the run)."
