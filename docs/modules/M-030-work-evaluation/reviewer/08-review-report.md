---
module: M-030
feature-id: M-030
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-21
---

## Gates cited
- Validation revision `9bb0d36df`: app source byte-identical to `dde0be967` (`git diff dde0be967..9bb0d36df -- services/agent-orchestrator/app` empty); delta is the QA wave-2 oracle rework only (`test_eval_harness.py`, `test_reasoning_policy_v2.py`). QA receipts in `qa/acceptance-map.json` on this tree: `run_call_00_bWsChoD1WHxyCBvD9A5w5327` (6/6), `run_call_00_ET_v4QkkoaG49pQ9Dbm3vwd1121` (6/6), `run_call_01_HCIpaegvKL2niEQB5Q0h3386` (security slice 6/6), 10-file slice `run_call_02_WBnOZjOAJDQJwLsgqDTY9432` (102/102). Reviewer scoped check: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0. QA/release acceptance receipt on the exact `9bb0d36df` commit is due at the release gate.

## Scope inspected
`git show --stat 9bb0d36df` and `git diff dde0be967..9bb0d36df` (tests + docs), plus the delivered app diff `git diff ec6de17a7..dde0be967` re-confirmed unchanged: `complexity.py`, `runtime.py`, `reasoning_router.py`, `scorecard.py`, `fixtures.py`, `test_reasoning_policy_v2.py`, `test_eval_harness.py`. No DDL/dependency change, 0 LLM/network in eval/scorecard/calibration, SEC-M030-01..05 / -C1 unchanged.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 closed — `prompt_chars` restored | — | `runtime.py:1068`; `:982` | Previously counted the caller `system` discarded by role prompt resolution and made AC-11 false-green. | `prompt_chars = len(masked_system) + len(prompt_user)`; `caller_masked_system` removed; AC-11 sends the 12000-char text in `user` (`test_reasoning_policy_v2.py:206-221`) plus kill-switch precedence (`:244-263`). | None — verified closed. | backend-developer / qa-engineer |
| B2 closed — ambiguity markers match OD-4 | — | `complexity.py:67-75` | Tuple previously differed from design OD-4. | `AMBIGUITY_MARKERS = ("???", "TODO", "TBD", "ambiguous", "unclear")`, counted case-insensitively and non-overlapping. | None — verified closed. | backend-developer |
| B3 closed — complexity seams + `calibration_for` | — | `complexity.py:73,87,361-362`; `runtime.py:1050-1055,1069,1118`; `reasoning_router.py:164-167,182` | Helpers were missing and clamp/calibration logic duplicated or unused. | Pure `count_ambiguity_markers` / `clamp_level` added and exported; runtime and router call them; both calibration reads use `calibration_for`. | None — verified closed. | backend-developer |
| R1 closed — AC-13 calibrated branch now exercised | — | `test_reasoning_policy_v2.py:318-365` | Previously seeded suite `agent-baseline` while `CALIBRATION_SUITE="reasoning_policy"`, so calibrated thresholds were never asserted. | Oracle now seeds `CALIBRATION_SUITE` score 0.8, derives `thresholds_for_score(0.8) == (20,46,78)` (hand-check: f=130 → 20/46/78), scores the step 17 (default `low` vs calibrated `minimal`), asserts `first.level == calibrated` and `!= fallback.level` — non-tautological, imports production modules. | None — verified closed. | qa-engineer |
| R6 AC-2 oracle strengthened | — | `test_eval_harness.py:186-211` | Stored-row metadata was previously unasserted. | Asserts `prompt_version`/`model_key` equal the fixture header (`agent-baseline.json:4-5`) and `policy_version == "m017.2"` on both replay rows, comparing against disk fixture data and production DB rows. | None — aligned with AC-2 and design OD-2. | qa-engineer |
| R4/R5 residual nits | low × rare — nit/suggestion | `app/api/reasoning_router.py:130-135`; `app/evaluation/fixtures.py:159-165` | `_pick`'s `default` arg is never read (harmless today: flat fields default `0`/`""`); an authored suite with `"version": null` now returns 422 instead of defaulting to 1. | code read; diff lines 159-165 | Drop or use `default` in `_pick`; note "omit version or use a positive integer" in fixture authoring docs. | backend-developer |

## Verdict
Pass — all three blockers (B1, B2, B3) remain closed, the strengthened AC-2 and AC-13 oracles are non-tautological and aligned with the contract, and no new blocker appears on `9bb0d36df`. Remaining items R4/R5 are non-blocking nits/suggestions.

## Untested edges
No pytest execution by this seat (no `test_runner` grant); QA receipts cited above. Not exercised by oracles: concurrent scorecard upserts, >999-run campaigns (subquery fix not fixture-driven), malformed calibration scores (NaN/-1/2.0/TEXT/missing table) beyond source inspection, runtime workspace-scoped `reasoning.calibrated`.
