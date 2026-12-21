---
feature-id: M-030
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-21
---
# Evidence Audit — M-030 Work Evaluation & Reasoning Policy

Revision audited: `dde0be967e4a01b35b2a011fcdc39385815a7a4a` (HEAD); M-030 app/tests clean in `git status` (only `_state.md` and `reviewer/08-review-report.md` uncommitted). Environment: Python 3.12.3, pytest 9.2.0, win32, offline; commands declared in `docs/intel/_gates.json` `white_box_scopes.M-030` (lines 117-122), cwd repo root. No AC deferred to this stage; no `acceptance-receipts.json` exists.

**Sampling rule:** all 13 AC oracles re-run on the current revision (4 declared group commands); every deciding assertion and all six security closures read; no sampling.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "All 13 acceptance criteria ... are green" | `qa/07-qa-report-w2.md`, `qa/acceptance-map.json` | F-099 AC-1..4 | CLI exit 0/1, passed/total/score, 1 DB row; 401 + counts unchanged; 11/3 v8 columns | eval CLI/API scores, gates exit, writes row, offline | wrong score, no row, ungated route, schema/table change | reproduced |
| C2 | F-100 AC-5..AC-8 pass | same | F-100 AC-5..8 | counts 10/5/3/2, pass_rate 0.5, heal/retry/tokens/cost/p50/p95/evidence; 401, 404, one upserted row; summary adds scorecard only | deterministic scorecard, route, report block | any metric off, 2 rows, old summary field changed | reproduced |
| C3 | F-101 AC-9, AC-11 pass | same | F-101 AC-9, 11 | 7 factors sum 74, trace 7 signals; clamp up/down + reason `profile_clamp` + wire reasoning_effort | runtime loads 7 signals, clamps effort to profile | factor drift, no clamp, wrong reason | reproduced |
| C4 | F-101 AC-10, AC-12, AC-13 settings pass | same | F-101 AC-10, 12, 13 | m017.1 goldens; status 7 signals + policy_version; preview 7 factors; PUT 422 0 rows vs 1 row + 1 audit; bare app boots | back-compat, v2 API, audited setting | golden drift, field dropped, no audit | reproduced |
| C5 | "`true` ⇒ calibration tất định từ dữ liệu eval (F-099)" | `services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py:311-325`, `services/agent-orchestrator/app/agents/reasoning_calibration.py:19,84` | F-101 AC-13 | test inserts `suite='agent-baseline'`; code filters `suite='reasoning_policy'` → `DEFAULT_CALIBRATION`; asserts only first==second | none — calibrated thresholds never derived or asserted | re-run still passes if calibration always returned defaults | unsupported |
| C6 | "SEC-M030-01..05, -C1 all Closed" | `security/06-security-review.md`; source read | NFR-1/SEC | `services/agent-orchestrator/app/api/server.py:424,493-494` mounts behind `Depends(_require_settings_token)`; `services/agent-orchestrator/app/evaluation/fixtures.py:20,60,69`; `services/agent-orchestrator/app/evaluation/harness.py:97,108`; `services/agent-orchestrator/app/evidence/campaign_report.py:44,207` (`_esc` = `html.escape`); calibration never raises | controls present in shipped code | route ungated, traversal allowed, secret persisted | corroborated |
| C7 | "row ghi đủ variant: prompt_version, model_key, policy_version" | `services/agent-orchestrator/tests/test/test_eval_harness.py`; F-099 AC-2 | F-099 AC-2 | `_stable_row` asserts replay equality + suite/variant; `EVAL_COLUMNS` pins names only, never the 3 variant values | row records variant labels | passes with NULL/empty prompt_version/model_key/policy_version | unsupported |

## Re-runs
| Command | Revision | Time (UTC) | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_eval_harness.py` | dde0be967 (clean src/tests) | 2026-12-21T07:27:36Z | "6 passed in 1.17s", exit 0 (pass=6 fail=0 skip=0) | No | Yes |
| `pytest services/agent-orchestrator/tests/test/test_work_scorecard.py` | same | 2026-12-21T07:27:42Z | "5 passed in 1.25s", exit 0 (pass=5 fail=0 skip=0) | No | Yes |
| `pytest services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py services/agent-orchestrator/tests/test/test_reasoning_compat.py` | same | 2026-12-21T07:27:48Z | "6 passed in 1.26s", exit 0 (pass=6 fail=0 skip=0) | No | Counts yes; AC-13 calibrated conjunct non-discriminating (C5) |
| `pytest services/agent-orchestrator/tests/test/test_reasoning_runtime.py ... test_settings_registry.py test_settings_api.py test_settings_resolve.py` (8 declared files) | same | 2026-12-21T07:27:56Z | "93 passed in 3.84s", exit 0 (pass=93 fail=0 skip=0) | No | Yes |

Combined 6+5+6+93 = 110 passed, 0 failed, 0 skipped on `dde0be967` (matches QA wave-2's 110/110, which was recorded on parent `ec6de17a7`).

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | F-101 AC-13 pass (calibrated from eval data) | Oracle seeds `suite='agent-baseline'`; `CALIBRATION_SUITE='reasoning_policy'` so `calibration_from_connection` ignores it and returns defaults; determinism passes trivially | qa-engineer | Seed a `suite='reasoning_policy'` scorecard (score 0.8) and assert calibrated thresholds/decision differ from defaults (`thresholds_for_score(0.8)` = (20,46,83) via `calibration_for`/step); re-run declared group 3 |
| M2 | F-099 AC-2 pass (full variant recorded) | Oracle asserts only suite/variant + replay equality; `prompt_version`, `model_key`, `policy_version` values never asserted | qa-engineer | Assert stored row `prompt_version`, `model_key`, `policy_version` (`m017.2`) values; re-run declared group 1 |
| M3 | QA wave-2 receipts treated as current | Receipts are on `ec6de17a7`; validation revision `dde0be967` changed 5 app files — my gate re-runs close behaviour (110/110), but the QA-owned receipt is on the parent | qa-engineer | Record QA acceptance receipt on `dde0be967` and refresh `acceptance-map.json` evidence strings before release; no code change |
