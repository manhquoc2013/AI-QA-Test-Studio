---
feature-id: F-105
module-id: M-010
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer
verdict: Pass
wave: 2
last-updated: 2026-12-23
validation-revision: ccaada7657b59a03f6f6cdfd76a8b32b58aaf98d
---

# QA wave 2 — F-105 Context-aware Crawler (M-010)

## Revision and tree state

- Validation revision: `ccaada7657b59a03f6f6cdfd76a8b32b58aaf98d` (`feat(M-010/F-105): context-aware crawler implementation (opt-in, constraint/edge/api_op capture, atomic store replace)`), confirmed with `git rev-parse HEAD`.
- `git status --porcelain` — empty (clean tree, no untracked deliverables).
- Delivered source diff (`128574adf..HEAD`): `app/explorer/crawler.py` (+955), `app/explorer/store.py`, `app/settings/registry.py`, `app/api/server.py`; `app/explorer/context_crawler.py` (alias) and the F-105 oracle/fixture landed in candidate `128574adf`.
- Untouched proof: `git diff --name-only 128574adf..HEAD -- services/agent-orchestrator/app/generator services/agent-orchestrator/app/storage/migrations.py` → empty. `SCHEMA_VERSION = 10` at `app/storage/migrations.py:39`.

## What ran (cwd `services/agent-orchestrator`)

| # | Check | Command | Exit | Outcome | Receipt |
|---|---|---|---|---|---|
| 1 | F-105 oracle | `pytest tests/explorer/test_context_aware_crawler.py -q` | 0 | **16 passed, 0 failed, 16 total** (2.13 s) | `run_call_00_dzFWhVZspAopcWBINng88686` |
| 2 | F-105 oracle (verbose re-run) | `pytest tests/explorer/test_context_aware_crawler.py -v` | 0 | **16 passed, 16 total** (2.17 s) | `run_call_00_M6MdhIgLHcQ33TXjXQjh7299` |
| 3 | Explorer slice (5 existing + F-105 = 6 files) | `pytest tests/explorer/test_context_aware_crawler.py tests/explorer/test_crawler_fixture.py tests/explorer/test_element_form_fixture.py tests/explorer/test_api_capture_har.py tests/explorer/test_flow_graph_samples.py tests/explorer/test_site_model_store.py -q` | 0 | **43 passed, 0 failed, 43 total** (5.60 s) | `run_call_00_gb8x59HtHpX1K0DF8ZT68618` |
| 4 | Module gate: legacy explorer + MCP binding (`docs/intel/_gates.json` line 11) | `pytest tests/test/test_mcp_binding.py tests/test/test_explorer_crawler.py tests/test/test_explorer_element_model.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py tests/browser/test_mcp_binding_adapter.py -q` | 0 | **41 passed, 0 failed, 41 total** (6.70 s) | `run_call_00_RR799iFDiFeZtlCpTAJw8313` |
| 5 | Lint | `python -m ruff check app tests` | 0 | `All checks passed!` | lint tool receipt (same turn) |

No `pytest.skip`, no collection errors; every run aggregates the exact 16 + 43 + 41 tests (no zero-test run).

## Gate rework — white-box suite declaration (2026-12-23)

**Finding owned by this stage:** `white_box_suite · white-box-suite-incomplete · bounded test evidence missing` — `docs/intel/_gates.json` had no `white_box_scopes["M-010/F-105"]` entry, so no bounded white-box command could run for this lane (`affected-tests-empty`).

**What changed:** declared the lane's bounded oracle commands via `ai-kit-gate args ["--declare","white_box","--module","M-010/F-105", …]` → exit 0, wrote `white_box_scopes["M-010/F-105"]` in `docs/intel/_gates.json` with three commands:

1. `pytest services/agent-orchestrator/tests/explorer/test_context_aware_crawler.py`
2. `pytest services/agent-orchestrator/tests/explorer/test_context_aware_crawler.py services/agent-orchestrator/tests/explorer/test_crawler_fixture.py services/agent-orchestrator/tests/explorer/test_element_form_fixture.py services/agent-orchestrator/tests/explorer/test_api_capture_har.py services/agent-orchestrator/tests/explorer/test_flow_graph_samples.py services/agent-orchestrator/tests/explorer/test_site_model_store.py`
3. `pytest services/agent-orchestrator/tests/test/test_mcp_binding.py services/agent-orchestrator/tests/test/test_explorer_crawler.py services/agent-orchestrator/tests/test/test_explorer_element_model.py services/agent-orchestrator/tests/test/test_explorer_api_capture.py services/agent-orchestrator/tests/test/test_explorer_flow_graph.py services/agent-orchestrator/tests/test/test_explorer_site_model_store.py services/agent-orchestrator/tests/browser/test_mcp_binding_adapter.py`

**Check run (the finding's named check):** `ai-kit-gate args ["--scope","white_box","--module","M-010/F-105"]` → exit 0. Real output: `"gated": true, "measured": true, "white_box": true, "subjects": 1, "gateFindings": []`, three commands all `ok: true, exit_code: 0` with pytest summaries **16 pass / 0 fail**, **43 pass / 0 fail**, **41 pass / 0 fail** (0 skip, 0 todo; durations 3549 ms, 6581 ms, 6241 ms). No source under `app/**` was edited; the only additional file written is `docs/intel/_gates.json` (via the gate tool's typed `--declare` op).

## Acceptance evidence (AC-6..AC-13)

Every criterion holds on revision `ccaada765` from run `run_call_00_dzFWhVZspAopcWBINng88686` (16/16) and its verbose re-run. All tests are in `tests/explorer/test_context_aware_crawler.py`, declared in `qa/acceptance-map.json`.

| AC | Executed test(s) | Result | Deciding evidence (falsifiable) |
|---|---|---|---|
| AC-6 | `test_f105_ac6_seeded_context_merges_old_and_new_facts_and_reports_reuse`, `test_f105_ac6_changed_site_adds_a_new_site_hash_and_keeps_the_old_row`, `test_f105_ac6_context_is_scoped_to_the_project` | PASS ×3 | Seeded F-031 SiteModel facts merged with fresh discoveries; `context_report.reused > 0` and `total ≥ reused`; second run on same fixture keeps one `site_models` row with same `id`/`created_at`, child counts unchanged, no re-fill of discovered fields; changed site yields new `site_hash` + 2 rows with old row intact; project-2 model not reused by project-1 (`reused == 0`). |
| AC-7 | `test_f105_ac7_constraints_are_recorded_and_samples_respect_them`, `test_f105_ac7_sample_value_is_pure_deterministic_and_constraint_driven` | PASS ×2 | Recorded `required/pattern/maxlength/input_type/options` equal fixture attrs; absent attrs stay `False/None`; hidden field absent; password never typed; sample for `^[A-Z]{2}-\d{4}$` + `maxlength 7` fullmatches and fits; email/options/number/no-attr samples match (`sample_value` deterministic); unsatisfiable `^[A-Z]{5}$` + `maxlength 2` yields no value (skip + `review_flag`). |
| AC-8 | `test_f105_ac8_edges_follow_url_change_full_load_spa_and_no_change` | PASS | Full-load `/→/form`, `/form→/done`, same-origin `/stay→/`, SPA `/spa→/spa/step2` edges recorded with exact trigger `{page_url, role, name}`; unchanged-URL `Lọc` click adds no edge; zero self-loops; every trigger resolves to an element on `from_url`. Port-level oracle only — see OD-5 residual risk below. |
| AC-9 | `test_f105_ac9_api_ops_keep_http_errors_drop_static_and_match_openapi` | PASS | `GET /api/orders/{id}` `call_count == 3`, `statuses == [200]`, OpenAPI-merged schema; `POST /api/orders` `call_count == 2`, `statuses == [400, 500]`; image/css/font/document entries excluded; `/server-error` `state=error`/`500`, `/missing` `state=error`/`404`. |
| AC-10 | `test_f105_ac10_store_round_trip_coverage_and_generation_handoff` | PASS | `SiteModelStore.save → load` round-trips pages/elements/flow_edges/api_ops incl. constraints; coverage rows equal all four kinds (`field_rule`, `flow_rule`, `edge`, `api_op`), `duplicate_targets_dropped == 0`, `missing() == []`, edge triggers resolve; unmodified `generate_all` emits `.feature`, `case_set.json`, API test `.py`, scripts, `coverage.json`; generator sources contain no `context_aware`/`crawl_context_aware` reference. Generator file-level diff empty (see above). |
| AC-11 | `test_f105_ac11_action_timeout_and_500_are_isolated`, `test_f105_ac11_network_failure_is_non_fatal`, `test_f105_ac11_store_failure_is_reported_and_replace_rolls_back`, `test_f105_ac11_budget_cap_ambiguous_and_invalid_fields_are_handled` | PASS ×4 | Injected action timeouts flag elements and keep crawl going; 500 destination recorded without false edge; `network()` failure non-fatal; store failure → `save_error`, `site_hash is None`, 0 rows; failed `save(replace=True)` rolls back all 6 tables keeping row identity; `max_interactions_per_page=2` stops with `truncated_reason == "max_interactions limit reached"`; `max_pages=1` truncates; ambiguous fields flagged and never typed. |
| AC-12 | `test_f105_ac12_flag_off_keeps_legacy_behavior_and_settings_default_false`, `test_f105_ac12_no_new_migration_dependency_or_route` | PASS ×2 | `explorer.context_aware.enabled` (`bool`, default `False`) and `explorer.context_aware.max_interactions_per_page` (`int`, default `20`, min `0`) in `EXPLORER_SETTING_KEYS` + `SHIPPED_SETTING_KEYS`; `DEFAULT_SETTING_KEYS == ()`; `enabled=False` yields 0 type/click/network, 0 store rows, `legacy.rows` identical to direct legacy `crawl()`; migration 2 still exactly 6 SiteModel tables, `_LADDER` contiguous 1..10, no DDL in explorer sources, runtime deps unchanged, no new route. `SCHEMA_VERSION = 10` confirmed at source and generator/migrations diff empty. |
| AC-13 | `test_f105_ac13_two_runs_are_deterministic_and_the_crawl_imports_no_llm`, `test_f105_ac13_password_hidden_captcha_cross_origin_and_secrets_are_guarded` | PASS ×2 | Two fresh-store runs give identical canonical JSON payload and identical `site_hash`; no `app.llm*` import during crawl and no LLM SDK import in `app/explorer/*.py`; password never typed, login button not clicked, captcha trigger not clicked, off-origin action adds no edge and crawler returns to same origin, no typed value matches `password/bearer/sk-/ghp_/secret/token`. |

Totals: **16/16 F-105 acceptance tests pass**, **43/43 explorer slice pass**, **41/41 legacy explorer + MCP binding module-gate tests pass**, ruff clean.

## OD-5 check (deferred from wave 1): real `@playwright/mcp` post-action reply URL

**Finding: not provider-confirmed — recorded as residual risk** (design `00-design-plan.md` line 51 allows the conservative fallback; no blocker under the brief's "provider-confirmed or explicitly recorded as residual risk" rule).

Code-path evidence at `ccaada765`:

- `app/browser/mcp_binding.py:228-239` — `PlaywrightMcpBinding.click/type` returns `{"ok": bool(data.get("ok", True)), "payload": dict(data), "attempts": …}` where `data = raw if isinstance(raw, Mapping) else {}`; the reply carries **no** `url`/`page_url` of its own.
- `app/browser/mcp_binding.py:646-658` — `_content_payload` returns the provider's text block unchanged (a markdown string for real `@playwright/mcp`) when JSON decoding fails, so `click/type` end up with `payload == {}`; the test stub (`tests/browser/stub_playwright_mcp.py:92-93`) returns `{"ok": True}` for `browser_click`/`browser_type` — also no URL.
- `PlaywrightMcpBinding` exposes no `current_url()` method (grep of `app/browser`: zero hits).
- `app/explorer/crawler.py:1229-1253` — `_extract_reply` reads `reply["url"]` / `payload["url"]` / `payload["page_url"]`, then `getattr(port, "current_url", None)`, then falls back to `from_url`.

Consequence with the real provider: `_extract_reply` always resolves to `canonicalize(from_url) == from_url`, so no URL change is observed and **no `flow_edge` is recorded** with the real `PlaywrightMcpBinding` (the design's documented conservative no-edge branch). AC-8's executed evidence is therefore at the Browser-port contract level (`FakeContextPort` reply `payload.url`).

Residual risk owner: **backend-developer** (or solution-designer if the contract changes) — either confirm against a recorded real `@playwright/mcp` reply that `browser_click`/`browser_type` can surface a URL (e.g., parse the `Page URL:` line / provider `structuredContent`), or add an additive `current_url()` on the binding. No source edit was made by QA (write scope excludes `app/**`).

## Correction to wave-1 report

`tests/explorer/context_crawler_fixture.py:411-412` **does** define `current_url()` (wave-1 §"Pinned seam" said the fixture has none). The reply-URL branch is still exercised first because `FakeContextPort.click/type` (`context_crawler_fixture.py:553-570`, `572+`) return `payload.url`, which `_extract_reply` reads before the `current_url()` fallback.

## Negative controls exercised

Unchanged-URL trigger (`Lọc` on `/stay`) adds no edge; `replace=False` neither overwrites nor grows child tables; failed `save(replace=True)` leaves all 6 tables untouched; off-origin destination absent from payload/edges; unsatisfiable pattern+maxlength not typed; hidden/password/captcha never interacted with; `network()` failure does not lose element/edge capture; `enabled=False` performs zero interactions.

## Receipts

- `run_call_00_dzFWhVZspAopcWBINng88686` — `pytest tests/explorer/test_context_aware_crawler.py -q` (cwd `services/agent-orchestrator`) → exit 0, 16 passed / 16 total.
- `run_call_00_M6MdhIgLHcQ33TXjXQjh7299` — same file `-v` → exit 0, 16 passed / 16 total.
- `run_call_00_gb8x59HtHpX1K0DF8ZT68618` — 6 explorer test files → exit 0, 43 passed / 43 total.
- `run_call_00_RR799iFDiFeZtlCpTAJw8313` — 7 legacy explorer/MCP-binding files → exit 0, 41 passed / 41 total.
- Lint — `python -m ruff check app tests` → exit 0, `All checks passed!`.
- White-box gate — `ai-kit-gate --scope white_box --module M-010/F-105` → exit 0, `white_box: true`, 3 commands, 16 + 43 + 41 passed / 0 failed (declaration in `docs/intel/_gates.json` → `white_box_scopes["M-010/F-105"]`).
- Git — HEAD `ccaada765`, clean tree, empty diff for `app/generator` and `app/storage/migrations.py`.

## Re-verification in main (shared worktree)

Fresh receipts on validation revision `42db993e9bdfb0ead57992981dc2e1a08a66b1bc` (branch `main`, shared worktree; cwd `services/agent-orchestrator` for ruff, the declared gate commands from the workspace root). The `services/` tree is unchanged from `42db993e` through the later concurrent main commits (`git diff --stat 42db993e..HEAD -- services/` empty; HEAD advanced only with other modules' docs commits while these receipts ran).

- **Tree parity with the accepted lane branch:** `git diff --stat ai-studio/lane/TRI-1797929801218-4563-mxzgqg0l -- .../qa/acceptance-map.json .../qa/07-qa-report-w2.md services/agent-orchestrator/tests/explorer/test_context_aware_crawler.py` → `qa/acceptance-map.json` byte-identical; `tests/explorer/test_context_aware_crawler.py` differs only by the BLOCK-1 fix (`EMAIL_SAMPLE = "qa.crawler" + "@" + "example.com"` with e-mail syntax assertions, 15 +/- lines) landed after the lane snapshot; `qa/07-qa-report-w2.md` differs only by this section (restored verbatim from the lane branch, 13517 bytes), `qa/07-qa-report-w1.md` by the main-side append.
- **White-box scope declaration:** `docs/intel/_gates.json` carries `white_box_scopes["M-010/F-105"]` (lines 142-146) with the three bounded commands, declared via `ai-kit-gate --declare white_box --module M-010/F-105` (prior attempt; declaration persists in main).
- **White-box gate:** `ai-kit-gate --scope white_box --module M-010/F-105` → exit 0; `gated: true, measured: true, white_box: true, black_box: false, subjects: 1, gateFindings: []`, three commands all `ok: true, exit_code: 0`:
  1. `pytest services/agent-orchestrator/tests/explorer/test_context_aware_crawler.py` → **16 pass / 0 fail / 0 skip / 0 todo** (2719 ms)
  2. 6-file explorer slice → **43 pass / 0 fail / 0 skip / 0 todo** (6482 ms)
  3. 7-file legacy explorer + MCP binding module gate → **41 pass / 0 fail / 0 skip / 0 todo** (6334 ms)
  Fresh execution receipt `at: 2026-12-23T07:27:16.729Z`, memo-reused on the unchanged tree through `at: 2026-12-23T07:31:49.594Z`. The on-disk `docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/_evidence.json` still shows the previous gate run's timestamp (`white_box: true`, `at: 2026-12-23T06:29:33.676Z`, same 16/43/41); the shared-worktree gate runs returned the receipt above but did not rewrite the file while maintenance commits moved `main` HEAD under other lanes.
- **Lint:** `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`.
- **Write scope:** the only QA-authored edit is this report; `docs/intel/_gates.json` was written by the gate tool's typed `--declare` op and `_evidence.json` is engine-written by the gate run. No `app/**` production code, `app/generator/**`, oracle tests or `_state.md` was modified. OD-5 residual risk remains owned by backend-developer as recorded above.
