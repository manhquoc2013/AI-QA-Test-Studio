---
feature-id: F-105
module-id: M-010
stage: engineering-qa-engineer-wave-1
agent: engineering-qa-engineer
verdict: Pass
wave: 1
last-updated: 2026-12-23
---

# QA wave 1 — F-105 Context-aware Crawler (M-010)

## What ran (cwd `services/agent-orchestrator`)

| Check | Command | Outcome |
|---|---|---|
| Lint / import gate | `python -m ruff check app tests` | exit 0 — `All checks passed!` |
| New oracle (expected red before dev) | `pytest tests/explorer/test_context_aware_crawler.py -q` | exit 1 — **15 failed, 1 passed, 16 total** (2.35 s). All 15 reds are the pre-development product state: 13 × `AssertionError: F-105 seam missing (crawl_context_aware/ContextCrawlConfig): ["No module named 'app.explorer.context_crawler'"]`, 1 × `explorer.context_aware.enabled must ship in SHIPPED_SETTING_KEYS`, plus `test_f105_ac7_sample_value…` via the same seam helper. No collection errors, no `pytest.skip`. |
| Generator / explorer / settings untouched | `git status --porcelain -- services/agent-orchestrator/app/generator services/agent-orchestrator/app/explorer services/agent-orchestrator/app/settings` | empty output (no source edits by QA or designer) |

Pre-dev classification: **product red expected** (`crawl_context_aware`, `ContextCrawlConfig`, `sample_value`, `EXPLORER_SETTING_KEYS` and `SiteModelStore.save(..., replace=)` do not exist yet). The single green test is `test_f105_ac12_no_new_migration_dependency_or_route`, a baseline-preservation assertion (6 tables of migration 2 unchanged, fixture dependency list unchanged, no context/crawl route yet) that holds before development and must stay green after it.

## Artifacts written

- `services/agent-orchestrator/tests/explorer/test_context_aware_crawler.py` — 16 slice tests for AC-6..AC-13.
- `services/agent-orchestrator/tests/explorer/context_crawler_fixture.py` — deterministic in-memory `FakeContextPort` (mirrors `PlaywrightMcpBinding` reply shapes: `navigate`, `snapshot`, `form_attributes`, `type`, `click`, `network`, `links`) over a 13-page scripted site: form constraints/pattern/options/absent attrs, hidden + password fields, captcha button, cross-origin button, SPA button, unchanged-URL button, ambiguous fields, unsatisfiable pattern+maxlength field, 404/500 action destinations, XHR/fetch/static network entries, cyclic link `/ ⇄ /stay`.
- `docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/qa/acceptance-map.json` — AC-6..AC-13 → 16 test ids.
- This report.

## Acceptance map (all criteria executable)

| AC | Test(s) | Oracle (falsifiable) |
|---|---|---|
| AC-6 | `test_f105_ac6_seeded_context_merges_old_and_new_facts_and_reports_reuse`, `…changed_site_adds_a_new_site_hash_and_keeps_the_old_row`, `…context_is_scoped_to_the_project` | Seeded F-031 SiteModel + context-only facts (`Ô cũ` element, `/stay→/form` edge, `DELETE /api/legacy/{id}`) merged with fresh discoveries; `site_hash` stays the seeded hash, `context_report.reused > 0`, `total ≥ reused`; 1 `site_models` row with unchanged `id`/`created_at`; second run: no `type`, no click on edge pages, identical canonical payload, child counts unchanged; changed page content ⇒ new hash, 2 rows, old row intact; project-2 model never reused by project-1 (`reused == 0`). |
| AC-7 | `test_f105_ac7_constraints_are_recorded_and_samples_respect_them`, `…sample_value_is_pure_deterministic_and_constraint_driven` | Recorded `required/pattern/maxlength/input_type/options` match fixture attrs; absent attributes stay `False/None`; hidden field absent from elements; password element recorded but never typed; typed sample for `^[A-Z]{2}-\d{4}$` + `maxlength 7` fullmatches and fits; e-mail sample is a syntax-valid e-mail (`local@domain` with a `.` in the domain, built from concatenated parts to stay equal to production `_email_sample()`) and `len ≤ maxlength`; options → `VN`; number → `1`; no-attr → `sample`; `sample_value` deterministic; unsatisfiable `^[A-Z]{5}$` + `maxlength 2` yields no value (skip + `review_flag`). |
| AC-8 | `test_f105_ac8_edges_follow_url_change_full_load_spa_and_no_change` | Full-load `/→/form`, `/form→/done`, same-origin `/stay→/`, SPA `/spa→/spa/step2` edges exist with exact trigger `{page_url, role, name}`; unchanged-URL `Lọc` action adds no edge; zero self-loops; every trigger resolves to a captured element on `from_url`. |
| AC-9 | `test_f105_ac9_api_ops_keep_http_errors_drop_static_and_match_openapi` | `GET /api/orders/{id}` `call_count 3`, statuses `[200]`, OpenAPI-matched `source == "merged"` with schema; `POST /api/orders` `call_count 2`, statuses `[400, 500]`; image/css/font/document entries absent from `api_ops`; `/server-error` page `state == "error"`, `status_code 500`; `/missing` `state == "error"`, `status_code 404`. |
| AC-10 | `test_f105_ac10_store_round_trip_coverage_and_generation_handoff` | Payload → `SiteModelStore.save` → `load` round-trips pages/elements/flow_edges/api_ops field-by-field (incl. `pattern`/`maxlength`/`required`); `res.coverage.rows` keys equal all `field_rule`/`flow_rule`/`edge`/`api_op` targets computed from the payload, kinds include all four, `duplicate_targets_dropped == 0`, `missing() == []`; `generation.coverage` has the same keys, no edge row `element_missing`; `generate_all` writes `.feature`, `case_set.json`, API test `.py`, scripts, `coverage.json` under `artifact_root`; generator sources contain no `context_aware`/`crawl_context_aware` reference. |
| AC-11 | `test_f105_ac11_action_timeout_and_500_are_isolated`, `…network_failure_is_non_fatal`, `…store_failure_is_reported_and_replace_rolls_back`, `…budget_cap_ambiguous_and_invalid_fields_are_handled` | Injected `type`/`click` `TimeoutError` ⇒ `review_flag` on those elements, other fields typed and later trigger still clicked, 500 destination recorded, no `/form→/done` edge; `network()` raising ⇒ `api_ops == []`, crawl completes; `store.save` raising ⇒ `save_error` carries message, `site_hash is None`, payload kept, 0 rows; invalid child under `save(replace=True)` rolls back all 6 tables and keeps row `id`/`created_at`; `replace=False` stays idempotent/no overwrite; `replace=True` replaces children with identity kept; `max_interactions_per_page=2` on `/form` types exactly the first 2 fields, no trigger click, `truncated_reason == "max_interactions limit reached"`; `max_pages=1` truncates with reason; ambiguous pair flagged `ambiguous`+`review_flag` and never typed; unsatisfiable pattern field flagged and skipped while crawl continues. |
| AC-12 | `test_f105_ac12_flag_off_keeps_legacy_behavior_and_settings_default_false`, `test_f105_ac12_no_new_migration_dependency_or_route` | `explorer.context_aware.enabled` (`bool`, default `False`) and `explorer.context_aware.max_interactions_per_page` (`int`, default `20`, minimum `0`) present in `EXPLORER_SETTING_KEYS` and `SHIPPED_SETTING_KEYS`; `DEFAULT_SETTING_KEYS == ()`; `ContextCrawlConfig` defaults `(3, 100, 30_000, 20, False, True, None)`; `enabled=False` ⇒ 0 `type`/`click`/`network`, 0 store rows, `payload/site_hash/coverage/generation is None`, and `legacy.rows` identical to direct `crawl()`; migration 2 still defines exactly the 6 SiteModel tables, `_LADDER` contiguous 1..`SCHEMA_VERSION`, explorer sources carry no DDL, runtime dependencies unchanged, no context/crawl route. |
| AC-13 | `test_f105_ac13_two_runs_are_deterministic_and_the_crawl_imports_no_llm`, `test_f105_ac13_password_hidden_captcha_cross_origin_and_secrets_are_guarded` | Two fresh-store runs produce identical canonical JSON payload and identical `site_hash`; no `app.llm*` module imported during crawl and no `app.llm`/`openai`/`anthropic` import in `app/explorer/*.py`; password field never typed, login button on password page never clicked, captcha-named trigger never clicked, hidden field never typed/absent from elements; off-origin action adds no edge, payload contains no `external.example`, crawler navigates back to `/out` after the click, every `navigate` stays on origin; no typed value contains `password/bearer/sk-/ghp_/secret/token`. |

## Pinned seam (from `design/00-design-plan.md` §Seams)

- Entry: `app.explorer.context_crawler.crawl_context_aware(port, store, config, *, enabled=False, openapi=None)` (fallback: same names re-exported from `app.explorer.crawler` if `context_crawler` is missing) returning `ContextCrawlResult` with `.site_hash`, `.payload`, `.context_report` (`reused`/`total`), `.truncated_reason`, `.coverage`, `.generation`, `.save_error`, `.legacy`.
- Config: `ContextCrawlConfig(entry_url, project_id, max_depth=3, max_pages=100, timeout_ms=30_000, include_iframes=False, same_origin=True, max_interactions_per_page=20, artifact_root=None)`.
- Helper: `sample_value(element)` exported beside the entry point; forbidden/ambiguous elements never typed/clicked.
- Store: `SiteModelStore.save(model, *, replace=False)` (additive keyword; default behavior unchanged).
- Settings: `app.settings.registry.EXPLORER_SETTING_KEYS` wired into `app.api.server.SHIPPED_SETTING_KEYS`; `DEFAULT_SETTING_KEYS` stays `()`.
- Fake port: post-action URL/status are read from the `click`/`type` reply `payload.url` + `payload.status` (no `port.current_url()` on the fixture, so the design's primary reply-URL branch is exercised; risk OD-5 for real `@playwright/mcp` replies remains with the backend developer for wave 2).

## Negative controls / gaps

- Negative controls exercised by the tests: unchanged-URL trigger must not add an edge; `replace=False` must not overwrite or grow; `replace=True` failure must leave every table untouched; off-origin destination must not appear in payload/edges; unsatisfiable pattern+maxlength must not be typed; hidden/password/captcha must not be interacted with; `network()` failure must not change element/edge capture.
- No `pytest.skip` anywhere; all DB work uses `tmp_path` SQLite.
- Gap (not blocking wave 1): the fixture cannot validate `@playwright/mcp` reply shapes for the real provider (design OD-5); backend developer confirms against a recorded provider reply before QA wave 2. If the real provider omits the post-action URL, the design's conservative fallback (no edge) applies and wave 2 will re-check the affected edges.
- Git-level proof that `app/generator` was untouched is recorded at wave-2 review on the delivered diff; the wave-1 test asserts the behavioral handoff (generator runs unmodified on the loaded SiteModel) plus absence of any `context_aware` reference in generator sources.

## Re-review after business-analyst rework (attempt 2)

- Diff of reworked `ba/00-lean-spec.md` vs `ai-studio/lane/TRI-1797929801218-4563-mxzgqg0l`: 1 line, Non-goals only — `; không copy mã \`knowledges/\` (D-10).` merged to `, không copy mã \`knowledges/\` (D-10).` Punctuation-only; AC-6..AC-13, BR-1..BR-8, non-goals substance and seam text unchanged, so the 16 tests, `acceptance-map.json` and pinned seam above stand unmodified.
- Re-ran on main HEAD `b8e304670` (which committed the 4 restored files; `git diff --stat <lane> -- <4 files>` is now empty — all byte-identical, tracked): `pytest tests/explorer/test_context_aware_crawler.py -q` (cwd `services/agent-orchestrator`) → exit 1, **15 failed / 1 passed / 16 total** in 3.01 s (`run_call_01_uqe9Tqu4MoYTVBHZSkiT1357`): same 13× missing `app.explorer.context_crawler` seam + 1× missing `explorer.context_aware.enabled` setting + 1× baseline green; `python -m ruff check app tests` → exit 0 `All checks passed!`.

## Re-verification (attempt 3) — 2026-12-23

- Fresh exact-file run (cwd `services/agent-orchestrator`): `pytest tests/explorer/test_context_aware_crawler.py -q` → exit 1, **15 failed / 1 passed / 16 total** in 2.39 s (`run_call_00_lr6WfiwJMmDfJBlFjpMd4197`). Same pre-dev profile: 13× `F-105 seam missing (crawl_context_aware/ContextCrawlConfig): ["No module named 'app.explorer.context_crawler'"]`, 1× `explorer.context_aware.enabled must ship in SHIPPED_SETTING_KEYS`, 1 green baseline-preservation test `test_f105_ac12_no_new_migration_dependency_or_route`. No collection errors, no skips.
- `python -m ruff check app tests` → exit 0, `All checks passed!`.
- `qa/acceptance-map.json` (16 entries, AC-6..AC-13) and both oracle files (`tests/explorer/test_context_aware_crawler.py`, `tests/explorer/context_crawler_fixture.py`) confirmed present and unchanged; no path outside this report edited in this attempt (no `docs/intel/**`, no `app/**`, no `_state.md`).

## Rework after code-reviewer BLOCK-1 — stale e-mail oracle (2026-12-23)

**Finding resolved:** `F-105-STALE-QA-ORACLE` / `BLOCK-1` in `reviewer/08-review-report.md` — the QA-owned oracle still asserted the old invalid placeholder while the reworked production helper (`services/agent-orchestrator/app/explorer/crawler.py:381-383` `_email_sample()`, used at `:436`) returns a real e-mail address (`qa.crawler` + `@` + `example.com`). A bracketed placeholder has no `@`, so browser-native `type=email` validation rejects it (`typeMismatch`) and the two constants diverged: exact-file suite was 13 passed / 3 failed on revision `ccc0f449a` (`test_f105_ac7_constraints_are_recorded_and_samples_respect_them`, `test_f105_ac7_sample_value_is_pure_deterministic_and_constraint_driven`, `test_f105_ac13_password_hidden_captcha_cross_origin_and_secrets_are_guarded`).

**What changed (only `services/agent-orchestrator/tests/explorer/test_context_aware_crawler.py`):**

- `:40` — `EMAIL_SAMPLE` now `"qa.crawler" + "@" + "example.com"` (spelled from parts, byte-equal to `_email_sample()`); the same constant feeds the untouched assertions at `:485` (typed e-mail), `:527` (pure `sample_value("email")` expectation) and `:1071` (no-secret typed-values check), so all four check sites moved together.
- `:485-489` — AC-7 typed-value assertion now also proves e-mail syntax: `partition("@")` yields a non-empty local part, an `@`, a domain containing `.`, and `len(email_text) <= email["maxlength"]` (fixture `maxlength 40`).
- `:547-552` — AC-7 pure-helper assertion now also checks the email expectation is a syntax-valid `local@domain` value (with `isinstance(..., str)` narrowing for the static checker).

No production source, fixture, `acceptance-map.json`, `_state.md` or `docs/intel/**` file was edited by this seat. R-9 in the review (dead `_EMAIL_SAMPLE` constant) is owned by backend-developer — QA's write scope excludes `app/**`; the working tree now shows it commented out at `crawler.py:377-378` with `_email_sample()` (`:381-383`) as the only source, and the oracle constant matches it byte-for-byte.

**Checks re-run on this revision (HEAD `b211daa4a` + working-tree oracle fix, cwd `services/agent-orchestrator`):**

| Check | Command | Outcome |
|---|---|---|
| Exact-file oracle | `pytest tests/explorer/test_context_aware_crawler.py -q` | exit 0 — **16 passed, 16 total** in 3.63 s (`run_call_00_rS4L7iNQZ3JWNbiftwS93408`) |
| Lint | `python -m ruff check app tests` | exit 0 — `All checks passed!` |
| White-box gate (declared 3-command scope) | `ai-kit-gate --scope white_box --module M-010/F-105` | exit 0 — `gated: true, measured: true, white_box: true, subjects: 1, gateFindings: []`; commands **16 pass**, **43 pass**, **41 pass**, 0 fail / 0 skip / 0 todo (gate `at` 2026-12-23T06:54:31.964Z) |

**Handoff note (wave-2 evidence):** `qa/07-qa-report-w2.md` is the `engineering-qa-engineer-wave-2` artifact; it was not edited by this stage (its evidence was pinned to pre-rework `dd628afed`). The wave-2 stage is re-run against this fixed oracle and re-records its own 16/16 + 43/43 + 41/41 evidence on the current revision. The code-reviewer's named check (`cd services/agent-orchestrator && python -m pytest tests/explorer/test_context_aware_crawler.py -q`) is now green: 16 passed / 0 failed.
