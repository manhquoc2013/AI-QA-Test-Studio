---
feature-id: M-010
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-09
---

## Gates cited
| Gate | Command | Receipt | Outcome |
| Declared seven-file gate | `_gates.json:11` command incl. `tests/browser/test_mcp_binding_adapter.py` | `docs/modules/M-010-page-analysis/_evidence.json:124-137` | 41 pass / 0 fail / 0 skip, exit 0, at 2026-12-09T03:58:23Z |
| QA six-file oracle | six exact files under `tests/test/` | run_call_00_agkav3qD53sHxGm2rSkv6815 | 33 passed / 33, 0 skipped |
| QA ladder | `tests/acceptance/test_f027_project_lifecycle.py` | run_call_02_eK9IZAVJXeb1arBUmTYq1216 | 5/5 |
| Reviewer scoped check | `python repro_m010.py` (session scratch), re-run at 3e1b47044 | this session | v2 DDL failure → `user_version` stays 1, no half-created table, retry → 2; attr-rung `stable` mis-keying reproduced (B1 false-negative, B2 false-positive) |
| Workspace verifier | `python scripts/check_layers.py` | this session | exit 0 — 46 files, imports clean |

## Scope inspected
`git diff --stat 67aec2cd 3e1b47044 -- services/agent-orchestrator/app` is **empty** (run this session), so the production code I read in full at 1a02fd60 (`mcp_binding.py`, `explorer/{crawler,element_model,api_capture,flow_graph,store}.py`, `storage/migrations.py`) is still the reviewed bytes. The delta is `tests/browser/test_mcp_binding_adapter.py` (AC-3 `calls == 3` → `calls <= 3`), an AC-4 negative control in `test_explorer_element_model.py`, plus docs/evidence. `ruff` not installed (style ungated); pytest is outside this seat's grants (no `test_runner`, `*pytest*` denied), so the receipts above are the test evidence.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | correction | owner |
| R-1 bug | medium × possible | element_model.py:226, :251 | `resolves()` keys the label/testid/id rung by the accessible `name`, not the locator value: a value absent from the reload page is written `stable=true` (repro B2, `label=old-label`), a unique re-resolving one `stable=false` (B1). The new AC-4 negative control discriminates only the role rung; QA w1 §8 records this as a backend fix not applied | repro output, re-run at this revision | pass `locator["value"]` into `resolves`; add a fixture where label ≠ accessible name | backend-developer |
| R-2 AP-CODE-SWALLOW | medium × possible | crawler.py:245-248 | `port.links()` exception becomes `links=[]`; the page is saved as a leaf with no `truncated_reason`, so the inventory is silently incomplete | source; the navigate path :216-220 does record an error row | record `truncated_reason`/error row here as :218 does | backend-developer |
| R-3 nit | low × rare | tests/browser/test_mcp_binding_adapter.py:113 | `calls <= 3` keeps only an upper bound, so the node stays green if the retry loop stops reaching the provider; `attempts == 3` is the adapter's self-report and the stub's comment records `spawns == 3` observed but unasserted | source diff at this revision | assert `1 <= runner.calls <= 3` to keep an independent witness | qa-engineer |
Concur with `security/06-security-review.md`: T2 (HAR bodies unmasked), T7 (duplicate save leaves an open write transaction) and T9 (project-unscoped `load`) are owned and rated there — not re-derived or re-rated here.

## Verdict
Pass — no blocker. `app/**` is unchanged since the code I reviewed; migration-2 recovery reproduced (atomic, retryable); tests import and call the production modules; no new user-facing surface; the AC-3 relaxation still fails on `attempts != 3` or `elapsed >= 5`, and the AC-4 negative control is discriminating. R-1/R-2 stay open with owner backend-developer, R-3 with qa-engineer.
## Untested edges
Live `@playwright/mcp`/Chromium never exercised (stub provider + fixture server); NFR-1 (20 pages ≤ 120 s) unmeasured; Mediums T1 (SSRF), T5 (deadline lock), T6 (volume DoS) open under security review; the M-010 `_evidence.json` entries carry `white_box: false` (auditor's filtered-merge disclosure), so the release gate decides whether an unfiltered run is required; no production caller composes crawl→model→capture→graph→store yet — M-011 owns that seam.
