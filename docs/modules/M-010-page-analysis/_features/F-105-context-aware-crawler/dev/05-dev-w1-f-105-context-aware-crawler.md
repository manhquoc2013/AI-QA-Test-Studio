# F-105 dev report — wave 1 (WO-context-aware-crawler)

## Work orders delivered
- WO-context-aware-crawler → `implemented` (AC-6..AC-13); explorer slice green after QA oracle fix.

## Files changed
- `app/explorer/crawler.py`: appended `ContextCrawlConfig`, `ContextCrawlResult`, `crawl_context_aware`, `sample_value`, merge/site-identity/network/guard helpers, `_copy_context_element`, `_crawl_coverage`.
- `app/explorer/context_crawler.py`: NEW alias re-exporting the four entry points.
- `app/explorer/store.py`: `save(model, *, replace=False)`; `replace=True` deletes+reinserts children in FK order in one transaction, keeps `id`/`created_at`, rollback on child error; default preserves F-035; `SITE_MODEL_SCHEMA_VERSION=2`.
- `app/settings/registry.py`: appended `EXPLORER_SETTING_KEYS` (`explorer.context_aware.enabled`=false, `explorer.context_aware.max_interactions_per_page`=20 min 0); `DEFAULT_SETTING_KEYS==()`.
- `app/api/server.py`: assumption — merged `EXPLORER_SETTING_KEYS` into `SHIPPED_SETTING_KEYS` (F-118/F-127 pattern); AC-12 oracle asserts it there, design listed only registry.py.

## Tests owed
- `pytest tests/explorer/test_context_aware_crawler.py -q` (cwd `services/agent-orchestrator`) → `run_call_00_twO8eBc5uQm1pJnS596b7028`: 16 passed, 16 total, exit 0.
- Full slice `pytest tests/explorer/test_context_aware_crawler.py tests/explorer/test_crawler_fixture.py tests/explorer/test_element_form_fixture.py tests/explorer/test_api_capture_har.py tests/explorer/test_flow_graph_samples.py tests/explorer/test_site_model_store.py -q` → `run_call_01_nECT2qinMU4zlcqqLnTq5074`: 43 passed, 43 total, exit 0 (all 34 pre-existing explorer tests pass).
- QA wave-1 oracle fixes verified green: full-URL `FakeContextPort._event`, seeded "Lọc" element on /stay; crawler keeps full-URL `page_url`/trigger contracts. Earlier ordinal collision fixed via `_copy_context_element` (explored rows keep observed ordinal/ref).

## Build, lint and typecheck you ran
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, All checks passed. No separate typecheck script in this service.
- `app/storage/migrations.py` `SCHEMA_VERSION = 10` unchanged; `git status --porcelain -- app/generator` empty (no generator file changed).

## Data and contract changes
- No DDL/migration. Additive only: `save(..., replace=False)` keyword-only default, new setting tuple, new entry modules. Rollback: delete `context_crawler.py`, drop appended crawler section, revert `replace` branch and keys merge.

## Method
- Design plan §Seams (decided): legacy `crawl()` inventory → per ok page observe/fill/click → re-read `form_attributes` → merge with context (page-tuple site signature, keyed union, `replace=True`) → `_crawl_coverage` traced matrix + `generate_all` when `artifact_root`. Thresholds: depth 3, pages 100, timeout 30000, budget 20.

## Open risks
- `_crawl_coverage` marks captured targets PARTIAL by trace (crawl records facts, not cases); `generate_all` coverage holds real case linkage — owner solution-designer if COVERED required from crawl.
- `server.py` merge outside WO file list — owner solution-designer.

Re-landed in main verbatim from lane branch `ai-studio/lane/TRI-1797929801218-4563-mxzgqg0l` (commit `705598a29`), 2026-12-23; same-file gate re-run in main: `pytest tests/explorer/test_context_aware_crawler.py -q` 16 passed (`run_call_00_dgG1yXwJEwipyPdEJmZa4677`), `python -m ruff check app tests` exit 0.
F-080 pin update (M-034 QA wave-2 finding): `tests/test/test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression` now includes `EXPLORER_SETTING_KEYS`; `pytest tests/test/test_context_compression.py -q` 28 passed (`run_call_00_SyrD9CDjT4IaMJJGQWYm7078`), `pytest tests/explorer/test_context_aware_crawler.py -q` 16 passed (`run_call_01_Lk7Te0oN3TNCusjHEnMY0271`), ruff exit 0.
