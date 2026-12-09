---
feature-id: M-010
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-09
---

# M-010 Page Analysis & SiteModel — Evidence Audit (validation revision 67aec2cde)

Audited revision `67aec2cde68e0737c59d4a6f0eda1f679d74726f` (HEAD); `git status --porcelain` over `services/agent-orchestrator/app` and `tests` is empty, so the committed bytes are the delivered bytes. Red light: `docs/intel/_gates.json` declares no M-010 command and no `_evidence.json` exists for M-010, so no M-010 suite result can be re-run or recorded through `ai-kit-gate`.

**Sampling rule** — all four QA gate claims plus both reworked oracles audited (every AC Pass is material); reviewer/security findings on changed paths sampled and read (R-1, T1), the rest taken from their reports.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "**33 passed / 33**" (`run_call_00_QvIgGLq3RTOGIDpgBcpv2137`) | qa/07-qa-report-w2.md:9 | F-030..F-035 AC-1..5 | per-node `assert`; e.g. AC-2 `calls==3`, `attempts==3`, `restarts==0` (test_mcp_binding.py:256-278) | 33 green nodes | missing seam raises at `_module()` — QA w1 records the same 33/33 red pre-dev (w1:12) | corroborated |
| C2 | "**35 passed / 35**" (`run_call_01_1HIhfMeUBPJmr9L6cUuI8659`) | qa/07-qa-report-w2.md:10 | F-031/F-032 fixture level | file node counts 8 (adapter) + 27 (5 suites) | fixtures green | a suite drops out — count would not be 35 | corroborated |
| C3 | "**5 passed / 5**" (`run_call_02_40Sr0Day3zaXo94rL4AR0814`) | qa/07-qa-report-w2.md:11 | F-027 ladder (M-009) | 5 test functions in test_f027_project_lifecycle.py | green | file absent → 0 collected | corroborated |
| C4 | "**5 passed, 16 deselected**" (`run_call_03_kfPHuh26GvIpQgJ3yz3W8445`) | qa/07-qa-report-w2.md:12 | F-031/33/34/35 controls | exactly 5 of 21 node names match `-k "error or har or cycle or upsert or foreign"` (crawler ac5, api ac1 ×2, flow ac2, store ac5) | 5+16=21 collected | a 6th name matched → different split | corroborated |
| C5 | "`0 pytest.skip`: no summary carries `skipped`" | qa/07-qa-report-w2.md:14 | all | no `pytest.skip`/`mark.skip`/`xfail` in the six files (only a docstring stating there is none) | n/a | a skip marker exists | corroborated |
| C6 | "the stub raises `TimeoutError` deterministically … asserts 3 attempts, `McpCallTimeout.attempts==3` and no respawn" | qa/07-qa-report-w1.md:211 | F-030-AC-2 | stub raises per call; `_invoke` retries `(TimeoutError, _AttemptTimeout)` (mcp_binding.py:187) | 3 attempts, 0 restarts | retry loop removed → `calls==1` | corroborated |
| C7 | "`stable` is earned by re-resolution, not granted when no reload snapshot is supplied" | qa/07-qa-report-w1.md:207 | F-032-AC-4 | test:228-253 builds `build_element_model(url, LOGIN, None, rerendered)`, asserts same role locator stable+unique | survives re-render | reload lookup fails → `next()`/`assert` fails | corroborated (partial) |
| C8 | "30/30 Must criteria … each mapped node executes green in receipt #1 (33 nodes = 30 mapped + 3 siblings)" | qa/07-qa-report-w2.md:25 | all 30 | acceptance-map.json: 33 entries, 30 distinct `ac_id`; all 33 names resolve in their files | map integrity | a renamed node → grep miss | corroborated |
| C9 | "`git diff --stat 1a02fd60 67aec2cd -- services/agent-orchestrator/app` is empty" | reviewer/08-review-report.md | all | my run: only the two oracle test files changed | app bytes identical | any app edit in the delta | corroborated |
| C10 | "attr-rung `stable` keyed on the accessible name (`element_model.py:226,:251`)" | reviewer/08-review-report.md; qa w1:207 | F-032 | `_by_attr.get((attr_key, name))` at element_model.py:251 | false-positive stable on label/testid/id rungs | lookup keyed on locator value | corroborated |
| C11 | "accepts any http(s) host and `:214-232` never re-validates the post-redirect URL" (T1 SSRF) | security/06-security-review.md | F-031 | mcp_binding.py:312-318 checks scheme+netloc only; `navigate` returns `data['url']` unvalidated | SSRF reachable | host allowlist + post-redirect check | corroborated |
| C12 | "no production caller composes crawl→model→capture→graph→store yet" | reviewer/08-review-report.md | — | `build_element_model` has no caller under `app/` | seam unexercised | a caller appears | corroborated |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --command "pytest services/agent-orchestrator/tests/test/test_mcp_binding.py … test_explorer_site_model_store.py -q"` | 67aec2cde | after 03:42Z (refusal carries no timestamp) | `Error: MCP_E_INVALID_INPUT: --command "…" is not a resolved white_box command; nothing was executed or written.` (exit 1) | no | no — command undeclared |
| Static cross-checks only (grep/diff, no execution: this seat's shell grant is read-only git) | 67aec2cde | same | 33 = 7+26 nodes; 35 = 8+27; 21−16 = 5 with exactly 5 matching names; `app` diff empty | n/a | yes |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | C1–C5 executed test results at 67aec2cde | No M-010 command is declared in `docs/intel/_gates.json`; `ai-kit-gate` refuses to run or record it, so the suite run is unrecorded evidence and the white-box half can never go green for M-010 | qa-engineer (test seat) | `ai-kit-gate --declare white_box "pytest services/agent-orchestrator/tests/test/test_mcp_binding.py services/agent-orchestrator/tests/test/test_explorer_crawler.py services/agent-orchestrator/tests/test/test_explorer_element_model.py services/agent-orchestrator/tests/test/test_explorer_api_capture.py services/agent-orchestrator/tests/test/test_explorer_flow_graph.py services/agent-orchestrator/tests/test/test_explorer_site_model_store.py -q"` plus the adapter+fixtures, F-027 and control commands; then re-run `--scope white_box` |

Recommendation (not blocking): C7 is one-sided — an implementation that ignores `reload_nodes` still sets `stable` from uniqueness (element_model.py:223-224) and the node stays green; a temporary negative case (locator absent from the reload → not stable) would make the re-resolution claim discriminating. C8 wording: the 3 extra entries are duplicate AC ids (F-030-AC-4, F-030-AC-5, F-033-AC-1), not unmapped siblings.
