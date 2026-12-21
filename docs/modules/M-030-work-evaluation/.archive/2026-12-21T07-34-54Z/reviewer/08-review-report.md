---
module: M-030
feature-id: M-030
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-21
---

## Gates cited
- HEAD `dde0be967` (blocker rework on top of `ec6de17a7`): dev 10-file slice `run_call_03_pcDwEyvpBZFKuuCTGu6c0339` 102/102 passed (25.81 s); QA AC-11 oracle 17/17 `run_call_01_A4M5UtM8iGaSWHIGJHW89103`. QA wave-2 acceptance 13/13 and `security/06-security-review.md` Pass were recorded on parent `ec6de17a7`; QA/release acceptance receipt on `dde0be967` is due at the release gate. Reviewer scoped check: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0; no `test_runner` grant in this seat, so the suite was not re-executed.

## Scope inspected
`git show --stat dde0be967` and full `git diff ec6de17a7..dde0be967` (6 files): `app/agents/complexity.py`, `app/agents/runtime.py`, `app/api/reasoning_router.py`, `app/campaigns/scorecard.py`, `app/evaluation/fixtures.py`, `tests/test/test_reasoning_policy_v2.py`, plus the unchanged `ec6de17a7` candidate surfaces previously verified. No new DDL/dependency; 0 LLM/network in eval/scorecard/calibration; SEC-M030-01..05 / -C1 untouched and aligned.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 closed — `prompt_chars` restored | — | `runtime.py:1068`; `:982` | Previously scored the caller `system` discarded by role prompt resolution; AC-11 was false-green. | `prompt_chars = len(masked_system) + len(prompt_user)` and `caller_masked_system` deleted; oracle now sends `user="x"*12000` (`test_reasoning_policy_v2.py:206-221`) and adds kill-switch precedence (`:244-263`). | None — verified closed. | backend-developer / qa-engineer |
| B2 closed — ambiguity markers match OD-4 | — | `complexity.py:67-75` | Tuple previously differed from the reconciled contract. | `AMBIGUITY_MARKERS = ("???", "TODO", "TBD", "ambiguous", "unclear")`, case-insensitive non-overlapping count. | None — verified closed. | backend-developer |
| B3 closed — complexity seams + `calibration_for` | — | `complexity.py:73,87,361-362`; `runtime.py:1050-1055,1069,1118`; `reasoning_router.py:164-167,182` | Declared helpers were missing and clamp/calibration logic was duplicated or unused. | Pure `count_ambiguity_markers` and `clamp_level` added and exported; runtime and router call them; `_profile_effort_bounds`/`_profile_bounds` removed; both calibration reads use `calibration_for`. | None — verified closed. | backend-developer |
| R1 AC-13 calibrated branch not oracle-exercised | low × possible — suggestion | `tests/test/test_reasoning_policy_v2.py:290-294` | Seeded row still uses suite `agent-baseline` while `CALIBRATION_SUITE="reasoning_policy"` (`reasoning_calibration.py:19`), so calibrated thresholds are never asserted. | test lines + `reasoning_calibration.py:19` | Accepted for release note; add a `reasoning_policy` seed with moved thresholds and malformed-score cases (SEC-M030-04) when QA next touches this suite. | qa-engineer |
| R4 `_pick` unused `default` parameter | low × rare — nit | `app/api/reasoning_router.py:130-135` | `default` is never read; harmless today because every flat field defaults to `0`/`""` and the `getattr(body, name)` branch returns it, but a future `None` default would break `int(...)`. | code read | Drop the parameter or return `default` when the flat field is unset. | backend-developer |
| R5 explicit `"version": null` now invalid | low × possible — suggestion | `app/evaluation/fixtures.py:159-165` | An authored fixture with `"version": null` now returns 422 `fixture_invalid` (previously defaulted to 1); spec says version defaults to 1, so strictness is fine. | diff lines 159-165 | Note "omit version or use a positive integer" in the fixture authoring doc; no code change required. | backend-developer |

## Verdict
Pass — all three blockers (B1, B2, B3) are closed on `dde0be967`; the optional R2 subquery fix (`scorecard.py:118-130`), R3 edges (preview `model_fields_set` precedence, fixture `version` validation, calibration scope ids) are present and correct. Remaining items R1/R4/R5 are non-blocking.

## Untested edges
No pytest execution by this seat (no `test_runner` grant); dev/QA receipts cited above and QA acceptance on `dde0be967` is due at release. Still uncovered by oracles: `calibrated=true` with a matching `reasoning_policy` row (R1), concurrent scorecard upserts, >999-run campaigns (subquery fix not exercised by a fixture), runtime workspace-scoped `reasoning.calibrated`.
