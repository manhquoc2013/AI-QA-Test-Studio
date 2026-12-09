---
feature-id: M-010
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-09
---

## Gates cited
| Gate | Command | Receipt | Outcome |
| QA w2 oracle, validation rev | `pytest tests/test/test_{mcp_binding,explorer_crawler,explorer_element_model,explorer_api_capture,explorer_flow_graph,explorer_site_model_store}.py -q` | run_call_00_VUxd5fe5tvcyBmSFMhaJ6401 | 33 passed / 33, 0 skipped |
| QA dev suites + ladder | `pytest tests/browser/... tests/explorer/...` ; `pytest tests/acceptance/test_f027_project_lifecycle.py` | run_call_01_2iphy65IVRRsOAunYXQb1644 ; run_call_02_eK9IZAVJXeb1arBUmTYq1216 | 35/35 ; 5/5 |
| QA negative controls | six-file run `-k "error or har or cycle or upsert or foreign"` | run_call_00_LbYR5ISCPAzlJthqNPMm8311 | 5 passed, 16 deselected |
| Reviewer scoped check | `python repro_m010.py` (session scratch) | this session | v2 DDL failure on stmt 4 → `user_version` stays 1, no half-created table, retry → 2; locator-stability mismatch reproduced |
| Workspace verifier | `python scripts/check_layers.py` | this session | exit 0 — 46 files, imports clean |

## Scope inspected
Full: `app/browser/mcp_binding.py`, `app/explorer/{crawler,element_model,api_capture,flow_graph,store}.py`, `app/storage/migrations.py`. Sampled: `tests/test/test_explorer_{element_model,site_model_store}.py`, `tests/explorer/fixture_site.py`. QA w2's header names 7824aa1c5, but `git diff --stat 7824aa1c5 1a02fd60` is docs + 2 test files only, so app/** is the reviewed bytes. `ruff` not installed (style ungated); this seat cannot execute pytest (no `test_runner`, `*pytest*` denied), so the QA w2 receipts above are the test evidence for this revision.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | correction | owner |
| bug | medium × possible | element_model.py:226, :251 | `resolves()` keys the label/testid/id rung by the accessible `name` instead of the locator value: a value absent from the reload page is written `stable=true` (repro B2, `label=old-label`), a unique re-resolving one `stable=false` (B1). AC-4's only test takes the role rung (:231) | reviewer repro output | pass `locator["value"]` into `resolves`; add a fixture where label ≠ accessible name | backend-developer |
| AP-CODE-SWALLOW | medium × possible | crawler.py:245-248 | `port.links()` exception becomes `links=[]`; the page is saved as a leaf with no `truncated_reason`, so the inventory is silently incomplete | source; the navigate path :216-220 does record an error row | record `truncated_reason`/error row here as :218 does | backend-developer |
| contract | medium × possible | store.py:60, :66; migrations.py `UNIQUE(project_id, site_hash)` | a caller-supplied `site_hash` is honoured, but `load(site_hash)` filters no project — with the same hash in two projects it returns the other project's newest model | source read | add `project_id` to `load`, or refuse supplied hashes | solution-designer, backend-developer |
| narration | low | mcp_binding.py:390 | docstring says "capped and masked"; nothing masks `value` (harmless today: element_model drops node values) | source read | drop "masked" or mask `value` | backend-developer |
## Verdict
Pass — no blocker. Migration-2 recovery reproduced (atomic, retryable); tests import and call the production modules; no new user-facing surface; both oracle repairs are genuine (F-027 pins `SCHEMA_VERSION`, element-model AC-1 now hand-derives the visible names).

## Untested edges
Live `@playwright/mcp`/Chromium never exercised (stub provider + fixture server); NFR-1 (20 pages ≤ 120 s) unmeasured; SSRF T1 (`mcp_binding.py:308-318`, post-redirect :214-232) open, owned by security-auditor-review; F-030 AC-2 test is timing-marginal (QA w2 §4: red once in the six-file run, green isolated); crawl→store has no production caller yet — M-011 owns composition.
