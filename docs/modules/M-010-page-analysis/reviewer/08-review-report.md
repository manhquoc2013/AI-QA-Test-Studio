---
feature-id: M-010
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-09
---

## Gates cited
| Gate | Command | Receipt | Outcome |
| QA oracle, rev 67aec2cd | six-file exact-file command (`tests/test/test_{mcp_binding,explorer_*}*.py`) | run_call_00_agkav3qD53sHxGm2rSkv6815, post-rework | 33 passed / 33, 0 skipped |
| QA dev suites + ladder | `pytest tests/browser/... tests/explorer/...` ; `tests/acceptance/test_f027_project_lifecycle.py` | run_call_01_2iphy65IVRRsOAunYXQb1644 ; run_call_02_eK9IZAVJXeb1arBUmTYq1216 | 35/35 ; 5/5 — both paths unchanged since |
| QA negative controls | six-file run `-k "error or har or cycle or upsert or foreign"` | run_call_00_LbYR5ISCPAzlJthqNPMm8311 | 5 passed, 16 deselected |
| Reviewer scoped check | `python repro_m010.py` (session scratch), re-run at 67aec2cd | this session | v2 DDL failure → `user_version` stays 1, no half-created table, retry → 2; attr-rung `stable` mis-keying reproduced (B1 false-negative, B2 false-positive) |
| Workspace verifier | `python scripts/check_layers.py` | this session | exit 0 — 46 files, imports clean |

## Scope inspected
Delta 1a02fd60→67aec2cd: `git diff --stat -- services/agent-orchestrator/app` is empty, so the code I read in full (`mcp_binding.py`, `explorer/{crawler,element_model,api_capture,flow_graph,store}.py`, `storage/migrations.py`) is still the reviewed bytes; the commit adds `security/06-security-review.md`, two oracle edits and docs. `ruff` not installed (style ungated); this seat cannot execute pytest (no `test_runner`, `*pytest*` denied), so the QA receipts are the test evidence for this revision.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | correction | owner |
| R-1 bug | medium × possible | element_model.py:226, :251 | `resolves()` keys the label/testid/id rung by the accessible `name`, not the locator value: a value absent from the reload page is written `stable=true` (repro B2, `label=old-label`), a unique re-resolving one `stable=false` (B1). QA strengthened AC-4 to build with a reload, but it still takes only the role rung, and QA w1 §8 records this as a backend-owned fix not applied | repro output, re-run at this revision | pass `locator["value"]` into `resolves`; add a fixture where label ≠ accessible name | backend-developer |
| R-2 AP-CODE-SWALLOW | medium × possible | crawler.py:245-248 | `port.links()` exception becomes `links=[]`; the page is saved as a leaf with no `truncated_reason`, so the inventory is silently incomplete | source; the navigate path :216-220 does record an error row | record `truncated_reason`/error row here as :218 does | backend-developer |
Concur with `security/06-security-review.md`: T2 (HAR bodies unmasked, `mask_value` unused), T7 (duplicate save leaves an open write transaction) and T9 (project-unscoped `load`) match what I traced — owned and rated there, not re-rated here.

## Verdict
Pass — no blocker. `app/**` is unchanged since the code I reviewed; migration-2 recovery reproduced (atomic, retryable); tests import and call the production modules; no new user-facing surface; the two oracle reworks remove the AC-2 timing flake and earn AC-4 stability by re-resolution. R-1 and R-2 stay open with owner backend-developer.

## Untested edges
Live `@playwright/mcp`/Chromium never exercised (stub provider + fixture server); NFR-1 (20 pages ≤ 120 s) unmeasured; Mediums T1 (SSRF), T5 (deadline lock), T6 (volume DoS) open under security review; no production caller composes crawl→model→capture→graph→store yet — M-011 owns that seam.
