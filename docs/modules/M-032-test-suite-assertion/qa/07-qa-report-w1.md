---
module-id: M-032
stage: engineering-qa-engineer-wave-1
agent: engineering-qa-engineer
verdict: Pass
wave: 1
last-updated: 2026-12-23
---
## Summary

Wave-1 acceptance oracles are authored and mapped for **F-108 (AC-1..AC-6)** and **F-109 (AC-7..AC-12)**. Both features are pre-implementation, so 11 of 12 acceptance tests are **expected-red** on the current revision; the 12th (`AC-12`, static purity invariant of `app/generator`) is already green. No test is broken or non-executable.

- Acceptance map: `docs/modules/M-032-test-suite-assertion/qa/acceptance-map.json`
- F-108 oracle file: `services/agent-orchestrator/tests/test/test_m032_suite_entity_api.py`
- F-109 oracle file: `services/agent-orchestrator/tests/test/test_m032_assertion_library.py`

## What ran (cwd `services/agent-orchestrator`)

| Command | Exit | Result |
|---|---|---|
| `python -m ruff check app tests` | 0 | `All checks passed!` |
| `test_runner: pytest tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py` | 1 | `1 passed, 11 failed, 12 total` (receipt `run_call_00_3uTZGAdCw0JjA1Yu2Ydo7372`) |

Failure classification (all pre-implementation, not test defects):
- F-108 API tests hit `404 {"detail":"Not Found"}` — no `app/suites` router is mounted yet.
- AC-7: `AssertionKind` still has the 5 legacy literals; the 6 new kinds are absent.
- AC-8: no shared module under `app/generator` is imported by both `app.browser.pom_codegen` and `app.generator.api_test`.
- AC-9/AC-10: the new kinds are rejected by the current 5-value `AssertionKind` before codegen.
- AC-11: a `Then` step hint (`equals:Welcome`) is still classified as legacy `url`; no new-kind branch exists.
- AC-12 (passed): `app/generator/**` imports no forbidden network/DB module today.

## Acceptance map (AC → oracle → state)

| AC | Test | State |
|---|---|---|
| AC-1 | `test_ac1_create_list_get_round_trip_and_404_isolation` | expected-red (no route) |
| AC-2 | `test_ac2_patch_delete_guards_cascade_and_validation` | expected-red (no route) |
| AC-3 | `test_ac3_membership_add_remove_reorder` | expected-red (no route) |
| AC-4 | `test_ac4_run_designs_campaign_in_suite_order` | expected-red (no route) |
| AC-5 | `test_ac5_token_gate_and_payload_bounds` | expected-red (no route) |
| AC-6 | `test_ac6_no_new_schema_and_repository_only_writes` | expected-red (no route) |
| AC-7 | `test_ac7_assertion_kind_has_eleven_values_and_legacy_payload_round_trips` | expected-red |
| AC-8 | `test_ac8_shared_library_is_single_seam_and_validates_expected` | expected-red |
| AC-9 | `test_ac9_browser_codegen_kind_matrix_and_bounds` | expected-red |
| AC-10 | `test_ac10_api_codegen_kind_matrix_and_rejections` | expected-red |
| AC-11 | `test_ac11_case_classifier_keeps_url_legacy_and_emits_new_kinds` | expected-red |
| AC-12 | `test_ac12_generator_package_stays_deterministic_no_network_or_db` | green |

## Oracles and independent persisted-state checks

- **F-108**: every HTTP assertion runs through the real `app.api.server.create_app` with an auth'd `TestClient` over a temp SQLite workspace migrated to v10. Each criterion also reads persisted rows directly (`test_suites`, `suite_cases`, `test_cases`) on the same DB, so a response-only fake cannot satisfy the oracle. AC-1 checks the list ordering key and empty-suite shape; AC-2 checks `updated_at` bump, 0-row on rejection, UNIQUE conflict, cross-project name coexistence, cascade delete; AC-3 checks membership order (`order_no`) and all-or-nothing reorder; AC-4 spies `CampaignService.design` and verifies `designed` status + ordered case ids + distinct campaigns on repeat + 0 campaign on `empty_suite`/404; AC-5 checks 401 + `WWW-Authenticate: Bearer` on all 5 routes before SQL, exact caps (`name` 200/201, `description` 2000/2001, `criteria_json` 16 KiB serialized boundary), typed `{code}` error detail; AC-6 checks `SCHEMA_VERSION == 10`, table set unchanged, and statically scans `app/suites/**` for raw SQL (`sqlite3`, `.execute`).
- **F-109**: AC-7 checks the 11-kind set, field set unchanged (`kind/target/expected`), typed rejection of bad kind/blank target/blank expected, and legacy payload round trip with preserved `case_key`. AC-8 discovers a shared `app.generator.*` module imported by both codegens (AST) and drives invalid expected shapes + wrong-target kinds through both codegens expecting `ValueError`. AC-9 verifies browser emitted assert semantics per kind, `bound_visible` unchanged, hostile text escaping, `script.py` BOUND (0 skip) + byte-identical regeneration. AC-10 verifies API emitted assert semantics per kind, `QA_API_BASE_URL` env usage, identical bytes on repeat and via `generate_api_tests`. AC-11 verifies legacy flow URLs stay `url`, 7 new kinds emit from explicit hints, deterministic payloads, and `no_assertion` rejection unchanged. AC-12 statically guards purity of `app/generator`.

## Assumptions (designer-owned items defaulted; overturnable by engineering-solution-designer)

- `assumption:` OD-4 module name is not fixed by a design plan yet (`docs/modules/M-032-test-suite-assertion/design/` is empty). AC-8 therefore discovers the shared library structurally as any `app.generator.*` module imported by both `app.browser.pom_codegen` and `app.generator.api_test`, rather than pinning a filename.
- `assumption:` API assertions ride on the `api_op` mapping under key `assertions` (list of `{kind, target, expected}`), keeping `render_api_test_file(op)` signature stable.
- `assumption:` AC-11 explicit hint format is `<kind>:<value>` in the `Then` step `expected` field (`equals:Welcome`, `contains:hello`, `visible:shown`, `regex:^ok$`, `count:3`, `status_code:200`, `json_path:data.id=42`). If the designer picks a different deterministic format, only `_single_then_doc` inputs in AC-11 need updating.
- `assumption:` membership add/delete/reorder accept `200/201` and `200/201/204` respectively where the frozen brief says only "trả suite/cases cập nhật".
- `assumption:` error detail is a dict carrying a non-empty string `code` for all tested business/validation refusals, per AC-5.
- `assumption:` `GET /suites/{id}` accepts optional `project_id` query for the cross-project 404 guard (AC-1/AC-2 wording "suite id không tồn tại hoặc thuộc project khác ⇒ 404").

## Risks / findings for the next owners

- `risk:` **Status conflict on empty-suite run.** F-108 AC-4 says empty suite ⇒ `422 typed empty_suite, 0 campaign`, while M-020/F-121 design OD-2 (earlier consumer contract) says `409 {code:"empty_suite"}`. The oracle pins **422** per the frozen F-108 criterion. The solution designer / business-analyst should reconcile the F-121 contract (or confirm F-121 UI accepts both) before implementation so the UI and API tell one story.
- `note:` AC-4's "case không còn thuộc project ⇒ 404/422" sub-case is not constructed in wave 1 because `suite_cases.case_id` references `test_cases(id)` globally and deleting a case cascades membership removal; there is no reachable state where a membership row points at a cross-project case without bypassing FK. Flagged as uncovered sub-case for the designer to specify an input path if one exists.
- `note:` Route seam for `POST /suites/{id}/run` optional body: tested both with `{project_id}` and without a body (project derived from the suite row).
- `note:` The developer wave (outside this QA seat's write scope) needs new files `app/suites/**`, plus edits in `app/api/server.py`, `app/browser/pom_codegen.py`, `app/generator/case.py`, `app/generator/api_test.py`, `app/schemas/test_artifact.py`, and the new shared assertion module. Ticket write scope of this stage names only `test_architect.py`, `generator/api_test.py`, `schemas/test_artifact.py` — the missing target paths belong to the developer task definition, not QA.
- `deferred:` Running existing M-011/M-002 pin suites (AC-12 regression) and the full project gate belongs to the wave-2 test seat; wave-1 QA executed only its own acceptance files plus `ruff check app tests`.

## Evidence artifacts

- `docs/modules/M-032-test-suite-assertion/qa/acceptance-map.json`
- `services/agent-orchestrator/tests/test/test_m032_suite_entity_api.py`
- `services/agent-orchestrator/tests/test/test_m032_assertion_library.py`
- Run receipt: `run_call_00_3uTZGAdCw0JjA1Yu2Ydo7372` (1 passed, 11 failed, 12 total)
- Lint receipt: `python -m ruff check app tests` → exit 0, `All checks passed!`
