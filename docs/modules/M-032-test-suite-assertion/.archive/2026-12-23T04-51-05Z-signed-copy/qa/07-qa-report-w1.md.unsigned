---
module-id: M-032
stage: engineering-qa-engineer-wave-1
agent: engineering-qa-engineer
verdict: Pass
wave: 1
revision: 3
last-updated: 2026-12-23
---
## Summary

Wave-1 acceptance oracles are confirmed against the settled contract (BA lean-spec rev 3, F-108/F-109 briefs, design DR-1/DR-2, threat model) and are now **all green** against the wave-1 implementation committed at `adb550a4a`. Rework blocker `TEST_ORACLE_DEFECT` fixed: the AC-5 token-gate loop in `test_m032_suite_entity_api.py:581` sent a non-ASCII `Authorization` value (`"Bearer café"`, written as `caf\u00e9`); httpx raised `UnicodeEncodeError` while building the request, before the app ran. Replaced with the ASCII invalid token `"Bearer invalid-token"`; the 401-before-SQL, `WWW-Authenticate: Bearer` and zero-row assertions are unchanged.

- Acceptance map: `docs/modules/M-032-test-suite-assertion/qa/acceptance-map.json` (12 test ids, unchanged)
- F-108 oracles: `services/agent-orchestrator/tests/test/test_m032_suite_entity_api.py` (AC-1..AC-6)
- F-109 oracles: `services/agent-orchestrator/tests/test/test_m032_assertion_library.py` (AC-7..AC-12)
- Only oracle edit this attempt: `test_m032_suite_entity_api.py:581` (`Bearer café` → `Bearer invalid-token`). No app code, no other M-032 files and no other lanes' files touched.

## Contract confirmation (settled contract)

| Contract | Oracle pins | Result |
|---|---|---|
| Empty suite on run | `POST /suites/{id}/run` on empty suite → **409** `empty_suite`, detail `{code, message}`, 0 new campaign (`test_m032_suite_entity_api.py:535-543`) | pass |
| Run response 201 shape | `{campaign_id, project_id, status:"designed", case_count, case_ids (suite order), run_ids: []}`; `CampaignService.design` spied with ordered case ids (`:512-533`) | pass |
| DR-2 hint grammar | `equals:<text>`, `contains:<text>`, `regex:<pattern>`, `visible:<label>`, `count=<int>`, `status_code=<n>`, `status=<n>`, `json_path=<path> == <value>`; legacy flow stays `url`/`text`; malformed reserved hint keeps its kind (`test_m032_assertion_library.py:511-568`) | pass |
| Bounded body 256 KiB → 413 | declared oversized and chunked/streamed >256 KiB bodies → 413 `payload_too_large`, 0 rows (`test_m032_suite_entity_api.py:635-648`) | pass |
| Error envelope `{code, message}` | `_assert_typed_in`: 404/409/413 detail keys exactly `{code, message}`; 422 also allows `{code, message, field}`; no `Traceback`, no submitted value/foreign id echo (`:77-90`) | pass |
| Membership / delete / schema | all-or-nothing add with foreign `C5` last, reorder mismatch, `DELETE` → `{deleted: suite_id}`, schema stays v10, no raw SQL in `app/suites` (`:340-486`, `:672-712`) | pass |

## Rework delta (history)

| Item | Before | Now |
|---|---|---|
| AC-5 invalid token | `"Bearer café"` (non-ASCII, client-side `UnicodeEncodeError`) | `"Bearer invalid-token"` (ASCII, reaches auth gate) |
| Oracle execution state | Revision 2 recorded 1 passed / 11 pre-implementation reds (receipt `run_call_00_4lEVweN8dAHWkp6ItDkJ6018`) | Implementation `adb550a4a` landed; both oracle files pass 12/12 |

## What ran (cwd `services/agent-orchestrator`)

| Command | Exit | Result |
|---|---|---|
| `python -m ruff check app tests` | 0 | `All checks passed!` |
| `test_runner: pytest tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py` | 0 | `12 passed, 12 total` (receipt `run_call_01_olSiykQXeEkOAYwqJQEW7271`) |

No test failed and no implementation defect was found; there are no blockers.

## AC map state

| AC | Test | State |
|---|---|---|
| AC-1 | `test_ac1_create_list_get_round_trip_and_404_isolation` | pass |
| AC-2 | `test_ac2_patch_delete_guards_cascade_and_validation` | pass |
| AC-3 | `test_ac3_membership_add_remove_reorder` | pass |
| AC-4 | `test_ac4_run_designs_campaign_in_suite_order` | pass |
| AC-5 | `test_ac5_token_gate_and_payload_bounds` | pass |
| AC-6 | `test_ac6_no_new_schema_and_repository_only_writes` | pass |
| AC-7 | `test_ac7_assertion_kind_has_eleven_values_and_legacy_payload_round_trips` | pass |
| AC-8 | `test_ac8_shared_library_is_single_seam_and_validates_expected` | pass |
| AC-9 | `test_ac9_browser_codegen_kind_matrix_and_bounds` | pass |
| AC-10 | `test_ac10_api_codegen_kind_matrix_and_rejections` | pass |
| AC-11 | `test_ac11_case_classifier_keeps_url_legacy_and_emits_new_kinds` | pass |
| AC-12 | `test_ac12_generator_package_stays_deterministic_no_network_or_db` | pass |

## Assumptions and remaining notes

- `assumption:` API assertions ride on `api_op["assertions"]` as a list of `{kind, target, expected}` passed to `render_api_test_file(op)` (design DR-2; overturnable by solution-designer).
- `assumption:` 401 zero-SQL proof uses `set_trace_callback` when the connection wrapper exposes it; if the wrapper hides it, the row-count/receipt oracle still applies.
- `gap:` AC-4 "case deleted after being added to suite" remains unreachable via FK cascade (`suite_cases.case_id → test_cases.id` cascade removes the membership), so run proceeds with remaining cases; recorded for designer if a distinct input path is intended.
- `deferred:` Existing M-011/M-002 pin suites and the full project gate (including `tests/test/test_suites_api.py`, `tests/test/test_assertion_library.py`) belong to the wave-2 test seat.
- Evidence: lint exit 0 (`All checks passed!`); test receipt `run_call_01_olSiykQXeEkOAYwqJQEW7271` — 12 passed.
