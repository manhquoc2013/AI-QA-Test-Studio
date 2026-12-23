---
module: M-029
feature: F-126
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
candidate-revision: a75cc66490e0fb6babca66b1a3eb3a8ef4b1f4c2
source: ba/00-lean-spec.md; feature-brief.md; design/00-design-plan.md; qa/acceptance-map.json; dev/05-dev-w1-f-126-usage-tier-cost-ledger.md; qa/07-qa-report-w1.md
---

# QA Wave-2 Report — F-126 Usage & Cost Ledger by Routing Tier

## Summary
- **Verdict: Pass.** All wave-2 checks are green on validation candidate `a75cc66490e0fb6babca66b1a3eb3a8ef4b1f4c2` (an ancestor of HEAD `f70dff7d3`; target files identical between candidate and HEAD, `git diff --stat a75cc6649 HEAD -- <F-126 files>` empty).
- Exact-file suite (cwd `services/agent-orchestrator`): `pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → exit 0, **83 passed / 0 failed** (20.02s), receipt `run_call_00_I03lqPY6JWbZZUCzI2yK5602`.
- Reused pricing-catalog entry (AC-22): `pytest tests/test/test_pricing_catalog.py -q` → exit 0, **7 passed / 0 failed** (4.70s), receipt `run_call_01_s9IBKausPAicHJRFuLG59914`.
- Lint: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`.
- Acceptance map `qa/acceptance-map.json`: **33/33 entries resolve** to real `def test_*` functions in their declared files — 21 in `test_usage_tier_ledger.py`, 7 in `test_usage_ledger.py`, 1 in `test_pricing_catalog.py`, 2 in `test_budget_guard.py`, 2 in `test_usage_migration_v8.py` (grep-verified, 2026-12-23).
- Content integrity: `services/agent-orchestrator/app/llm/usage.py` and `services/agent-orchestrator/tests/test/test_usage_tier_ledger.py` are unchanged from wave-1's tested content (`git diff --stat de724efc3 HEAD -- <files>` empty; working tree clean for them). No app source or test file was modified by this stage.
- AC-22 oracle line check: `test_usage_tier_ledger.py:883-924` keys `entries` by `(role, model)` (line 887), asserts ascending `(role, model)` order (884-886), 8 distinct entries (888), and per-pair assertions for all scenarios (mixed priced/unpriced, zero × 2 models, unpriced-zero, zero-priced, priced-plus-unpriced-zero priced/unpriced).
- AC-24 cross-module note: M-034 shipped key renamed to `models.routing_bindings` (commit `109ee8511`), so no shipped key contains `tier`; AC-24 holds. Code-reviewer recorded Pass on this candidate.

## Executed checks (receipts; cwd `services/agent-orchestrator`)
| Check | Command | Outcome | Receipt / evidence |
|---|---|---|---|
| F-126 oracle + M-029 suites | `pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` | exit 0: 83 passed, 0 failed (20.02s) | `run_call_00_I03lqPY6JWbZZUCzI2yK5602` (wave-2, fresh) |
| Reused pricing catalog entry (AC-22) | `pytest tests/test/test_pricing_catalog.py -q` | exit 0: 7 passed, 0 failed (4.70s) | `run_call_01_s9IBKausPAicHJRFuLG59914` (wave-2, fresh) |
| Lint | `python -m ruff check app tests` | exit 0: `All checks passed!` | lint tool, wave-2, 2026-12-23 |
| Acceptance map resolution | grep `^def test_` across the 5 mapped files + 33 entries in `qa/acceptance-map.json` | 33/33 resolve (21 + 7 + 1 + 2 + 2) | grep, wave-2, 2026-12-23 |
| Revision / content integrity | `git diff --stat a75cc6649 HEAD -- app/llm/usage.py tests/test/test_usage_tier_ledger.py <other mapped tests> qa/acceptance-map.json`; `git diff --stat de724efc3 HEAD -- <same>`; `git status --porcelain -- <same>` | empty (identical); candidate is ancestor of HEAD `f70dff7d3`; working tree clean for F-126 files | git, wave-2, 2026-12-23 |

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
- The dispatch note named lane candidate `6e805bfb916852c09ba6583c34e88827c68973fb`, which is not present in this repository (`git rev-parse --verify` fatal; lane worktree gone). Verification used the brief's validation revision `a75cc66490e0fb6babca66b1a3eb3a8ef4b1f4c2`, whose target files are byte-identical to HEAD `f70dff7d3` and to wave-1's tested `de724efc3`. No functional impact.
- Working tree currently carries unrelated changes (`docs/intel/_run-claim.json`, M-025/F-124 docs, `docs/intel/_intake/outcomes/*`); none touch M-029/F-126 files.

## Journal line (for `docs/JOURNAL.md`, outside this seat's write scope)
"F-126 wave-2 QA verification on validation candidate a75cc6649 (identical to HEAD f70dff7d3 for F-126 files): pytest test_usage_tier_ledger + test_usage_ledger + test_budget_guard + test_usage_migration_v8 → 83 passed (run_call_00_I03lqPY6JWbZZUCzI2yK5602); test_pricing_catalog → 7 passed (run_call_01_s9IBKausPAicHJRFuLG59914); ruff check app tests exit 0; acceptance map 33/33 entries resolve; verdict Pass."
