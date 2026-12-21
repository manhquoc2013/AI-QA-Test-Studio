---
feature-id: M-030
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-21
---
# Evidence Audit — M-030 Work Evaluation & Reasoning Policy (re-audit)

Revision audited: `9bb0d36df3e526ba7c18c346066f09cce1a1a757` (HEAD); M-030 app source and the four oracle test files clean in `git status` (only `_state.md` modified; `reviewer/08-review-report.md` and `security/06-security-review.md` moved to `.archive/2026-12-21T07-34-54Z/`). Environment: Python 3.12.3, pytest 9.2.0, win32, offline; commands from `docs/intel/_gates.json` `white_box_scopes.M-030` (lines 117-122), cwd repo root. No AC deferred to this stage; no `acceptance-receipts.json` exists.

**Sampling rule:** all four declared M-030 white-box groups re-run on `9bb0d36df`; both reworked oracles and every deciding assertion read; no sampling.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "All 13 acceptance criteria ... are green" | `qa/07-qa-report-w2.md`, `qa/acceptance-map.json` | F-099 AC-1..4 | CLI exit 0/1, passed/total/score, 1 DB row; 401 + counts unchanged; 11/3 v8 columns | eval CLI/API scores, gates exit, writes row, offline | wrong score, no row, ungated route, schema/table change | reproduced |
| C2 | F-100 AC-5..AC-8 pass | same | F-100 AC-5..8 | counts 10/5/3/2, pass_rate 0.5, heal/retry/tokens/cost/p50/p95/evidence; 401, 404, one upserted row; summary adds scorecard only | deterministic scorecard, route, report block | any metric off, 2 rows, old summary field changed | reproduced |
| C3 | F-101 AC-9, AC-11 pass | same | F-101 AC-9, 11 | 7 factors sum 74, trace 7 signals; clamp up/down + reason `profile_clamp` + wire reasoning_effort; kill-switch last | runtime loads 7 signals, clamps effort to profile | factor drift, no clamp, wrong reason | reproduced |
| C4 | F-101 AC-10, AC-12, AC-13 settings pass | same | F-101 AC-10, 12, 13 | m017.1 goldens; status 7 signals + policy_version; preview 7 factors; PUT 422 0 rows vs 1 row + 1 audit; bare app boots | back-compat, v2 API, audited setting | golden drift, field dropped, no audit | reproduced |
| C5 | "`true` ⇒ calibration tất định từ dữ liệu eval (F-099)" | `services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py:273-366`, `services/agent-orchestrator/app/agents/reasoning_calibration.py:19,56-62` | F-101 AC-13 | seeds `suite=CALIBRATION_SUITE` (`reasoning_policy`) score 0.8; roleless step score 17; asserts `first.level == level_for_score(17, thresholds_for_score(0.8)=(20,46,78))` = "minimal" ≠ default "low", `first.level != fallback.level`, `first.effort != fallback.effort`, determinism, zero network | calibrated bands (20,46,78) carried into the runtime decision | calibration ignored, wrong suite, or bands not applied → first.level "low" ≠ expected "minimal" | reproduced |
| C6 | "SEC-M030-01..05, -C1 all Closed" | `.archive/2026-12-21T07-34-54Z/security/06-security-review.md`; source read | NFR-1/SEC | `services/agent-orchestrator/app/api/server.py:424,493-494` behind `Depends(_require_settings_token)`; `.../evaluation/fixtures.py:20,60,69`; `.../evaluation/harness.py:97,108`; `.../evidence/campaign_report.py:44,207`; calibration never raises | controls present in shipped code | route ungated, traversal allowed, secret persisted | corroborated |
| C7 | "row ghi đủ variant: prompt_version, model_key, policy_version" | `services/agent-orchestrator/tests/test/test_eval_harness.py:158-216` | F-099 AC-2 | both stored rows assert `prompt_version`/`model_key` == fixture `data` declarations (non-empty via `work_evaluation_oracle_support.py:442,451`), `policy_version == "m017.2"`, non-empty `created_at`, then byte-identical replay | stored row records the full variant | stored variant empty/NULL/wrong | reproduced |
| C8 | QA acceptance-map 13/13 (receipts name `dde0be967` + 2 oracle fixes) | `qa/acceptance-map.json`, `qa/07-qa-report-w2.md` | all | my gate runs on `9bb0d36df` (which contains those exact test fixes) are 110/110; acceptance-map notes the strengthened M1/M2 oracles | current revision green | any declared group red | reproduced |

## Re-runs
| Command | Revision | Time (UTC) | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_eval_harness.py` | 9bb0d36df (clean src/tests) | 2026-12-21T07:36:25Z | "6 passed in 1.11s", exit 0 (pass=6 fail=0 skip=0) | No | Yes |
| `pytest services/agent-orchestrator/tests/test/test_work_scorecard.py` | same | 2026-12-21T07:36:30Z | "5 passed in 1.17s", exit 0 (pass=5 fail=0 skip=0) | No | Yes |
| `pytest services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py services/agent-orchestrator/tests/test/test_reasoning_compat.py` | same | 2026-12-21T07:36:35Z | "6 passed in 1.30s", exit 0 (pass=6 fail=0 skip=0) | No | Yes |
| `pytest .../test_reasoning_runtime.py .../test_reasoning_policy.py .../test_reasoning_signals.py .../test_reasoning_complexity.py .../test_campaign_report.py .../test_settings_registry.py .../test_settings_api.py .../test_settings_resolve.py` (8 declared files) | same | 2026-12-21T07:36:43Z | "93 passed in 3.78s", exit 0 (pass=93 fail=0 skip=0) | No | Yes |

Combined 6+5+6+93 = 110 passed, 0 failed, 0 skipped on `9bb0d36df`; a prior gate run at 07:35 UTC gave the same 110/110 (6, 5, 6, 93).

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | None | Earlier findings closed on `9bb0d36df`: M1 (C5) AC-13 oracle seeds `suite='reasoning_policy'` score 0.8 and discriminates "minimal" from "low"; M2 (C7) AC-2 asserts stored `prompt_version`/`model_key`/`policy_version`; M3 receipts refreshed and my gate re-runs on `9bb0d36df` are 110/110 | — | — |
