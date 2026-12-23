---
feature-id: F-105
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Changes-requested
last-updated: 2026-12-23
---

## Gates cited
- Reviewer lint at validation revision `ccc0f449a` (HEAD `756f21947` touches no F-105 file): `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`.
- Fresh author receipt on rework `53100138c` (in `ccc0f449a`): `pytest tests/explorer/test_context_aware_crawler.py -q` → `run_call_00_MPlpOzZgCDGO9ZzjgO6G7626`, **13 passed / 3 failed** (all on `:40,485,527,543,1071` old email constant); 6-file explorer slice 40 passed / 3 failed; legacy explorer+MCP 41 passed.
- QA wave-2 re-verification in main (`qa/07-qa-report-w2.md:95-107`: 16/16, 43/43, 41/41) is pinned to `dd628afed`, **before** the rework; lane receipt `ccaada765` also predates it — both stale for `ccc0f449a`.
- Parity: `git diff 01be02506..ccc0f449a` F-105 = `crawler.py` +7/−2 only (email sample); `context_crawler.py`/`store.py`/`registry.py`/`server.py`/both tests unchanged since last review and byte-equal to lane blobs. Tests not re-run by this seat: bash grant refuses python (policyBlocked); red receipt above is the author's.

## Scope inspected
Full read, no sampling: rework diff `01be02506..ccc0f449a`; `crawler.py:374-440,787-808,1113-1145,1229-1253`; `test_context_aware_crawler.py:39-41,451-545,1038-1075`; rework note `dev/05-dev-w1...md:4,7,10-12,24`; QA w2 `:95-107`.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| BLOCK-1 stale QA oracle (red suite) | high × certain | `tests/explorer/test_context_aware_crawler.py:40,485,527,543,1071` | Rework fixed production to return `_email_sample()` = `qa.crawler`+`@`+`example.com` (`crawler.py:380-382,435`), but the QA-owned test constant still holds the old invalid `[REDACTED_` + `EMAIL]`; the exact-file suite is 13/16 with 3 failures on AC-7/AC-13, so the delivered candidate has no passing F-105 acceptance evidence. | Author receipt `run_call_00_MPlpOzZgCDGO9ZzjgO6G7626` (13 passed / 3 failed); `git diff 01be02506..ccc0f449a` shows only `crawler.py` changed, tests untouched; `qa/07-qa-report-w2.md:97` pins pre-rework `dd628afed`. | QA updates `EMAIL_SAMPLE` to the same valid value as `_email_sample()` (spelled from parts) and asserts email syntax/`@` in the AC-7 test; re-run exact-file test + white-box gate and re-record wave-2 evidence on this revision. | qa-engineer |
| R-9 dead email constant | low × certain | `app/explorer/crawler.py:377` | `_EMAIL_SAMPLE` is now unused (only `_email_sample()` is called) and still holds the old invalid bracketed placeholder; it can be re-wired by mistake. | grep `_EMAIL_SAMPLE` → definition only; `sample_value` line 435 uses `_email_sample()`. | Delete `_EMAIL_SAMPLE`. | backend-developer |
| R-1 OD-5 real provider | high × likely (risk) | `app/browser/mcp_binding.py:228-239`; `crawler.py:1229-1253` | Real `click/type` return `payload={}` and the binding has no `current_url()`; `_extract_reply` falls back to `from_url` → zero `flow_edge` in production (AC-8 effective only with a URL-bearing port). | Design `:51` records the conservative fallback and owner; fixture supplies `payload.url` only. | Follow-up WO: additive `current_url()` or parse provider reply URL; confirm on a recorded `@playwright/mcp` transcript. | backend-developer / solution-designer |
| R-2 server.py outside WO list | medium × rare | `app/api/server.py:92,167-168` | 3-line `EXPLORER_SETTING_KEYS` wiring is outside the WO Files list (`design:36`) though needed to ship the opt-in keys (AC-12, `test:921`). | Additive import/tuple entry only, no route/DDL; design `:8` forbids only generator/`mcp_binding.py` edits. | Amend design WO Files to include `server.py`. | solution-designer |
| R-3 `_crawl_coverage` | medium × possible | `crawler.py:1113-1145` | Synthetic `trace:` scenarios make every coverage row PARTIAL; design `:25` names bare `build_coverage_matrix(loaded)`. | Uses `coverage.py`'s documented trace tag; AC-10 kinds complete, edge triggers resolved (`test:715`). | Record wrapper + PARTIAL semantics in design, or accept. | solution-designer |
| R-4 cross-origin click | medium × likely | `crawler.py:798-808` | Phase-2 click on an off-origin link still requests that URL in a real browser before restore; AC-13 "không điều hướng sang origin khác" is enforced only on crawler `navigate()`. | `test:1051-1067` asserts navigations stay on origin; link target not pre-checked. | Skip off-origin links when `href` is observable, or record accepted risk. | backend-developer / solution-designer |
| R-5 options+maxlength | low × possible | `crawler.py:422-466` | Non-empty `options` with `maxlength < len(options[0])` and no pattern yields `options[0][:maxlength]`, not in `options`; should skip + `review_flag`. | No test covers the conflict. | Pick a fitting option else return `None`. | backend-developer |
| R-6 changed-site reuse | medium × possible | `crawler.py:787-796` | `is_explored` is True for all elements on a page with any context edge, even after `site_hash` changes; new fields there are never filled on re-crawl. | Matches design `:26`; `test:399` covers only new-row creation. | Scope page-level skip to same `site_hash` or element-level context. | backend-developer |
| R-7 network dedupe key | medium × possible | `crawler.py:1295-1301`; `mcp_binding.py:630` | If provider omits `startedDateTime`, repeated identical requests collapse to one `call_count` row. | Design `:15,51` records risk; fixture supplies distinct `started_at`. | Confirm on real transcript; fall back to request index. | backend-developer |
| R-8 no caller wiring | medium × likely (deferred) | `app/api/server.py:168`; `crawler.py:622` | Nothing in `app/` reads `explorer.context_aware.*` or calls `crawl_context_aware`; reachable only by direct Python caller. | grep `app/`: definitions + settings tuple only; AC-12 forbids a new route/UI. | Wire consumer caller when a route/entry owns it. | solution-designer / PM |

**Verdict:** Changes-requested — 1 blocking defect (BLOCK-1: stale QA oracle, red exact-file suite; earlier production email-sample blocker is fixed); R-1..R-9 are recommendations/risks under this verdict.

## Untested edges
- Reviewer could not execute pytest (python refused by seat grant); red suite evidenced by author receipt `run_call_00_MPlpOzZgCDGO9ZzjgO6G7626` plus static line match (`:40` vs `crawler.py:380-382`).
- Real `@playwright/mcp` transcript still unexercised; browser-native email validation is not modelled by the fake port.
