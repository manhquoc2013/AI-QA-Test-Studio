---
feature: F-124-vision-assisted-scan
module: M-025-vision-fallback
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
inputs: [TRI-1797929801218-4563.json, feature-brief.md, ba/00-lean-spec.md, design/00-design-plan.md, dev/05-dev-w1-F-124-vision-assisted-scan.md, qa/07-qa-report-w2.md, qa/acceptance-map.json, ADR-003, ADR-006, ADR-019, ADR-020]
validation-revision: 698dcc6e4b7bf7505e4d3dc051162d93acc606f0
---
## Gates cited
- QA w2 re-run at `698dcc6e4` (`qa/07-qa-report-w2.md:44-50`): R1 `pytest tests/test/test_vision_scan_assist.py -q` → 8 passed (`run_call_00_mnUYqVY1x90h9cBpAxgn6092`); R2 four F-086/F-087/F-088 vision suites → 21 passed (`run_call_01_n6dll2BwEGm1ehG5QDWB1725`); R3 `test_target_desktop_scan.py` → 7 passed (`run_call_02_czEEZp1T0VHlFCRw3feN7990`); R4 ruff clean; R5 check_layers OK (235 files).
- This seat re-ran at `698dcc6e4`: `python -m ruff check app tests` (`services/agent-orchestrator`) → All checks passed (exit 0); `python scripts/check_layers.py` → `check_layers: OK — 235 file(s) scanned` (exit 0). `python -m pytest` is refused by this seat's bash grant and no `test_runner` tool is exposed, so QA w2 R1–R3 are the test receipts on this exact revision.
## Scope inspected
`services/agent-orchestrator/app/vision/scan_assist.py` (full), `app/vision/__init__.py`, `app/vision/capture.py`, `app/vision/redact.py`, `app/vision/grounding.py`, `app/vision/policy.py`, `app/targets/desktop.py:630-1410`, `app/targets/envelope.py`, `app/llm/adapter.py:495-543`, `app/explorer/element_model.py:175-250`, `app/browser/pom_codegen.py:110-150`, `tests/test/test_vision_scan_assist.py` (full); delta `c2c83df75..698dcc6e4` = `desktop.py:1267-1280` truncated_reason enum mapping (F-123, unrelated to the F-124 hook) + `test_target_desktop_scan.py`; `scan_assist.py`, `__init__.py`, F-124 oracle unchanged; no sampling (small diff).
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| S1 | medium × possible | `services/agent-orchestrator/app/vision/scan_assist.py:367-377` | Two accepted assisted elements share role+name: both get `unique=true` role locator although the page now has two matches, so the generated POM/suite locator is ambiguous. | `_locators` counts `same_role_name` against `a11y_elements` only, not against accepted assisted elements. | Count a11y + accepted assisted elements when computing role uniqueness (suggestion). | backend-developer |
| S2 | medium × rare | `services/agent-orchestrator/app/vision/scan_assist.py:632-802` | A `vision_traces` insert failure on refusal/capture/adapter-failure branches returns the typed outcome with `trace_id=None` and no row, unlike parsed branches (`:817-827`, `:919-931`) which return `GUARD_ERROR trace_insert_failed`. | `_insert` returns `None` on exception (`:523-524`); its return is unchecked on those branches. | Check `trace_id` on every branch for one-row parity, or accept and document (suggestion). | backend-developer |
| note | — | `services/agent-orchestrator/app/vision/scan_assist.py:411-461,674-682` | Prior BLOCKER `VISION_ENVELOPE_REDACTION_DROPPED` stays fixed: `_EnvelopeRedactionSeam` unions envelope elements into `RawCapture.meta` (viewport, elements, sensitive_regions preserved; `meta=None` still fails closed); regression oracle `tests/test/test_vision_scan_assist.py:1245-1411` green in QA R1; file bytes unchanged since round 2. | `git diff c2c83df75 698dcc6e4 -- app/vision/scan_assist.py` empty; QA R1. | none. | — |
| note | — | `services/agent-orchestrator/app/targets/desktop.py:1126-1186,746-771` | F-124 hook intact after F-123's edit: `vision_assist` kw-only default `None`, fail-closed `VisionScanAssist`, one assist call per triggered state, `_scan_mask_env` masking; F-123 delta at `:1267-1280` touches only `truncated_reason` enum mapping. | Delta `c2c83df75..698dcc6e4`; R3 7 passed. | none. | — |
| note | — | `services/agent-orchestrator/app/vision/scan_assist.py:850-857` | Extra keys in a region (`selector`, `code`) are ignored rather than rejected; AC-25 permits ignore/reject and the dev report documents it. | AC-25 text; dev report. | none. | — |
**Verdict: Pass** — AC-21..AC-27 / D1..D6 conform (fail-closed default, trigger predicate, one call per triggered state, row identity `scan:<profile>:<12hex>` / page url / step 1, F-086 policy refusals, strict-JSON reply as data, single-node hit-test without mutating rejected targets, one-row failure outcomes without raising, masked label rendered only via `string_literal`); prior blocker confirmed fixed on unchanged bytes; only S1/S2 suggestions remain.
## Untested edges
- pytest was not run by this seat (grant denied, no `test_runner`); test proof is QA w2 R1–R3 ran at this exact revision `698dcc6e4`.
- S1 (same role+name across assisted elements) and S2 (`trace_insert_failed` on failure branches) are not covered by the oracle.
- A seam that is both callable and exposes `.capture` is routed to `.capture(viewport)` by `_EnvelopeRedactionSeam.capture:443-446` whereas `VisionCapturePipeline` prefers `seam()`; no such seam exists in the tree.
