---
feature-id: F-105
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---

## Gates cited
- Reviewer lint at validation revision `21306344e` (HEAD = revision): `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`.
- Candidate parity: `git diff a0e46b0d..21306344e` for all 7 F-105 source/test files is empty; `ccc0f449a..21306344e` F-105 = `crawler.py` +2/−1 (R-9 comment-out) and `test_context_aware_crawler.py` +12/−3 (oracle + syntax asserts); `context_crawler.py`/`store.py`/`registry.py`/`server.py`/fixture byte-equal to lane blobs.
- QA wave-1 rework section (`qa/07-qa-report-w1.md:69-90`): exact-file `pytest tests/explorer/test_context_aware_crawler.py -q` → `run_call_00_rS4L7iNQZ3JWNbiftwS93408`, 16 passed; `ai-kit-gate --scope white_box --module M-010/F-105` → 16/43/41 pass, 0 fail; ruff exit 0. Author receipts: exact-file 16 passed (`run_call_02_ObZpPtA0qo8qWJxXXeMO9093`), explorer 43, legacy+MCP 41. Tests not re-run by this seat: bash grant refuses python (policyBlocked); receipts above cover this content.
- QA wave-2 report (`qa/07-qa-report-w2.md`) was removed from main by the rollback and must be re-recorded by QA wave-2 on this revision; release joins the two verdicts on `21306344e`.
- Re-confirmed at HEAD `93f094ed4`: `git diff --stat 1f5cfa8ec..93f094ed4 -- services/ docs/intel/_gates.json` empty; verdict Pass; R-1..R-8 remain non-blocking recommendations/risks.
- Fresh reviewer lint at HEAD `93f094ed4`: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`; `crawler.py:381-383,436` and `test_context_aware_crawler.py:40` re-read and confirmed (valid `local@domain` sample, oracle byte-equal).

## Scope inspected
Full read, no sampling: `crawler.py:374-388,430-440`; `test_context_aware_crawler.py:36-44,451-495,540-566,1055-1084`; rework diffs `ccc0f449a..21306344e`; dev report and QA wave-1 rework section; archived round-2 report body.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| Resolved BLOCK-1 | — | `app/explorer/crawler.py:381-383,436`; `tests/explorer/test_context_aware_crawler.py:40,485-489,547-552` | Round-1 invalid e-mail sample (`typeMismatch` blocks submit) and stale oracle. | `_email_sample()` returns `qa.crawler`+`@`+`example.com`; oracle constant is byte-equal and both AC-7 tests assert `local@domain` syntax and `len <= maxlength`; exact-file 16/16 receipt. | None. | — |
| Resolved R-9 | — | `app/explorer/crawler.py:377-378` | Dead `_EMAIL_SAMPLE` binding removed. | grep: no `_EMAIL_SAMPLE` symbol; only a comment pointer remains. | None. | — |
| Nit R-9 remnant | low × certain | `app/explorer/crawler.py:377-378` | Commented-out old constant stays in source (AP-CODE-NARRATION); dev notes harness masks e-mail literals in edit anchors. | Lines 377-378 are comments. | Delete the two comment lines in a follow-up touch. | backend-developer |
| R-1 OD-5 real provider | high × likely (risk) | `app/browser/mcp_binding.py:228-239`; `crawler.py:1230-1254` | Real `click/type` return `payload={}` and binding has no `current_url()`; `_extract_reply` falls back to `from_url` → zero `flow_edge` in production (AC-8 effective only with URL-bearing port). | Design `:51` conservative fallback; fixture supplies `payload.url`. | Follow-up WO: additive `current_url()` or parse provider reply URL; real transcript. | backend-developer / solution-designer |
| R-2 server.py outside WO list | medium × rare | `app/api/server.py:92,167-168` | 3-line `EXPLORER_SETTING_KEYS` wiring outside WO Files list (`design:36`), required by AC-12. | Additive import/tuple entry only; no route/DDL. | Amend design WO Files to include `server.py`. | solution-designer |
| R-3 `_crawl_coverage` | medium × possible | `crawler.py:1113-1145` | Synthetic `trace:` scenarios make every coverage row PARTIAL; design `:25` names bare `build_coverage_matrix(loaded)`. | Documented coverage trace tag; AC-10 kinds complete, edges resolved. | Record wrapper + PARTIAL semantics in design, or accept. | solution-designer |
| R-4 cross-origin click | medium × likely | `crawler.py:798-808` | Off-origin link click still requests that URL in a real browser before restore; AC-13 enforced only on crawler `navigate()`. | Test `:1060-1076` asserts navigations stay on origin. | Skip off-origin links when `href` observable, or record risk. | backend-developer / solution-designer |
| R-5 options+maxlength | low × possible | `crawler.py:422-466` | `options[0]` truncated to smaller `maxlength` is not in `options`; should skip + `review_flag`. | No test covers conflict. | Pick fitting option else `None`. | backend-developer |
| R-6 changed-site reuse | medium × possible | `crawler.py:787-796` | `is_explored` True for all elements on any page with a context edge, even after `site_hash` changes; new fields never filled on re-crawl. | Matches design `:26`; `test:399` covers new-row only. | Scope skip to same `site_hash` or element-level context. | backend-developer |
| R-7 network dedupe key | medium × possible | `crawler.py:1295-1301`; `mcp_binding.py:630` | Provider omitting `startedDateTime` collapses repeated requests to one `call_count` row. | Design `:15,51` risk; fixture has distinct `started_at`. | Confirm on real transcript; fall back to index. | backend-developer |
| R-8 no caller wiring | medium × likely (deferred) | `app/api/server.py:168`; `crawler.py:622` | Nothing in `app/` reads `explorer.context_aware.*` or calls `crawl_context_aware`; direct Python caller only. | grep `app/`: definitions + settings tuple only; AC-12 forbids new route/UI. | Wire consumer caller when route/entry owns it. | solution-designer / PM |

**Verdict:** Pass — BLOCK-1 and R-9 resolved and unchanged on validation revision `21306344e`; no blocking defect remains; R-1..R-8 and the comment nit are non-blocking recommendations/risks.

## Untested edges
- Reviewer could not execute pytest (python refused by seat grant); suite evidence is QA wave-1/author receipts on this content plus reviewer ruff exit 0 at `21306344e`.
- Real `@playwright/mcp` transcript still unexercised; browser-native e-mail validation not modelled by the fake port (AC-7 syntax assertions guard the sample string); QA wave-2 report is due for re-recording on the release revision.
