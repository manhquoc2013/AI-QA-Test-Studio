---
module: M-029
feature: F-126
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
candidate-revision: 074db5fe51ef0e8f24bb445dbffa35c0984ca558
source: ba/00-lean-spec.md; feature-brief.md; design/00-design-plan.md; qa/acceptance-map.json; dev/05-dev-w1-f-126-usage-tier-cost-ledger.md; qa/07-qa-report-w1.md
---

# QA Wave-2 Report — F-126 Usage & Cost Ledger by Routing Tier

## Summary
- **Verdict: Pass** (re-verified fresh on re-dispatch attempt 7; prior attempt's Pass was refused by a seat-mutation charge on the shared ledger `docs/intel/_run-claim.json`, not by any finding on F-126).
- Validation candidate `074db5fe51ef0e8f24bb445dbffa35c0984ca558` is an ancestor of HEAD `4c53c2a65`; `git diff --stat 074db5fe5 HEAD` is empty for `services/agent-orchestrator/app/llm/usage.py`, `services/agent-orchestrator/tests/test/test_usage_tier_ledger.py` and `qa/acceptance-map.json`, and `git status --porcelain` is clean for all F-126 mapped test files (`test_usage_tier_ledger.py`, `test_usage_ledger.py`, `test_budget_guard.py`, `test_usage_migration_v8.py`, `test_pricing_catalog.py`).
- Exact-file suite (cwd `services/agent-orchestrator`): `pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → exit 0, **83 passed / 0 failed** (10.22s), fresh receipt `run_call_00_VdBk2AiGcmF8HOsIEUeo0705`.
- Pricing-catalog entry (AC-22): `pytest tests/test/test_pricing_catalog.py -q` → exit 0, **7 passed / 0 failed** (1.85s), fresh receipt `run_call_01_CjUvNrOJzOTTZlpwPHD63084`.
- Lint: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`.
- Acceptance map `qa/acceptance-map.json`: **33/33 entries resolve** to real `def test_*` functions in their declared files — 21 in `test_usage_tier_ledger.py`, 7 in `test_usage_ledger.py`, 1 in `test_pricing_catalog.py`, 2 in `test_budget_guard.py`, 2 in `test_usage_migration_v8.py` (grep-verified, 2026-12-23).
- Oracle fix intact: `test_usage_tier_ledger.py:883-924` keys `entries` by `(role, model)` (line 887), asserts ascending `(role, model)` order (884-886), 8 distinct entries (888), and per-pair assertions for every scenario (mixed priced/unpriced, zero × 2 models, unpriced-zero, zero-priced, priced-plus-unpriced-zero priced/unpriced). All other tests and assertions unchanged.
- AC-24 holds: M-034 key renamed to `models.routing_bindings` (commit `109ee8511`), so no shipped key contains `tier`.
- No app source, test file, or `docs/intel/_run-claim.json` was modified by this stage.

## Executed checks (fresh receipts; cwd `services/agent-orchestrator`)
| Check | Command | Outcome | Receipt / evidence |
|---|---|---|---|
| F-126 oracle + M-029 suites | `pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` | exit 0: 83 passed, 0 failed (10.22s) | `run_call_00_VdBk2AiGcmF8HOsIEUeo0705` (wave-2, fresh) |
| Pricing catalog entry (AC-22) | `pytest tests/test/test_pricing_catalog.py -q` | exit 0: 7 passed, 0 failed (1.85s) | `run_call_01_CjUvNrOJzOTTZlpwPHD63084` (wave-2, fresh) |
| Lint | `python -m ruff check app tests` | exit 0: `All checks passed!` | lint tool, wave-2, 2026-12-23 |
| Acceptance map resolution | grep `^def test_` across the 5 mapped files + 33 entries in `qa/acceptance-map.json` | 33/33 resolve (21 + 7 + 1 + 2 + 2) | grep, wave-2, 2026-12-23 |
| Revision / content integrity | `git rev-parse 074db5fe5`; `git merge-base --is-ancestor 074db5fe5 HEAD`; `git diff --stat 074db5fe5 HEAD -- app/llm/usage.py tests/test/test_usage_tier_ledger.py qa/acceptance-map.json`; `git status --porcelain -- <mapped tests + F-126 files>` | ancestor of HEAD `4c53c2a65`; diff empty; targeted status empty | git, wave-2, 2026-12-23 |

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
- The prior attempt (6) was refused by a seat-mutation charge on the shared ledger `docs/intel/_run-claim.json`, which is churned by other lanes; this attempt re-ran all three checks fresh on the current tree and did not touch that ledger.
- `git status --porcelain` over the whole repo shows many `M` entries that are CRLF/eol stat noise (`git diff` is empty for F-126 files); none affect this verdict.

## Journal line (for `docs/JOURNAL.md`, outside this seat's write scope)
"F-126 wave-2 QA verification (attempt 7) on validation candidate 074db5fe5 (ancestor of HEAD 4c53c2a65; F-126 files identical): pytest test_usage_tier_ledger + test_usage_ledger + test_budget_guard + test_usage_migration_v8 → 83 passed (run_call_00_VdBk2AiGcmF8HOsIEUeo0705); test_pricing_catalog → 7 passed (run_call_01_CjUvNrOJzOTTZlpwPHD63084); ruff check app tests exit 0; acceptance map 33/33 entries resolve; verdict Pass."
