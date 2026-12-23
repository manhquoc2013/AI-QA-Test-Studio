---
feature: F-124-vision-assisted-scan
module: M-025-vision-fallback
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
inputs: [TRI-1797929801218-4563.json, feature-brief.md, ba/00-lean-spec.md, design/00-design-plan.md, dev/05-dev-w1-F-124-vision-assisted-scan.md, qa/07-qa-report-w2.md, qa/acceptance-map.json, ADR-003, ADR-006, ADR-019, ADR-020]
validation-revision: c2c83df75b50be1abfad7d90b64e2900a4477c67
---
## Gates cited
- QA w2 (`qa/07-qa-report-w2.md`, executed at HEAD `bb3e110e` / revision `9ddc950a6`): `pytest tests/test/test_vision_scan_assist.py -q` → 8 passed (receipt `run_call_00_kryzKFCB7GUXhlCRhuTX1112`); reused suites 21 passed; `test_target_desktop_scan.py` 7 passed; ruff clean; check_layers OK (235 files). `git diff 9ddc950a6 c2c83df75 -- services/agent-orchestrator/app services/agent-orchestrator/tests services/agent-orchestrator/pyproject.toml scripts/check_layers.py` is empty, so those receipts hold byte-identically for the handed-over revision.
- This seat at `c2c83df75`: `python -m ruff check app tests` (`services/agent-orchestrator`) → All checks passed (exit 0); `python scripts/check_layers.py` → `check_layers: OK — 235 file(s) scanned` (exit 0). `python -m pytest` is refused by this seat's bash grant and no `test_runner` tool is exposed, so QA w2 remains the test receipt.
## Scope inspected
`app/vision/scan_assist.py` (full), `app/vision/__init__.py`, `app/vision/capture.py`, `app/vision/redact.py`, `app/vision/grounding.py`, `app/vision/policy.py`, `app/targets/desktop.py:630-1404`, `app/targets/envelope.py`, `app/llm/adapter.py:495-543`, `app/explorer/element_model.py:175-250`, `app/browser/pom_codegen.py:110-150`, `tests/test/test_vision_scan_assist.py` (full); fix diff `c15e19705..c2c83df75` limited to F-124 paths; no sampling (small diff).
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| S1 | medium × possible | `services/agent-orchestrator/app/vision/scan_assist.py:367-377` | Two accepted assisted elements share role+name: both get `unique=true` role locator although the page now has two matches, so the generated POM/suite locator is ambiguous. | `_locators` counts `same_role_name` against `a11y_elements` only, not against accepted assisted elements. | Count a11y + accepted assisted elements when computing role uniqueness (suggestion). | backend-developer |
| S2 | medium × rare | `services/agent-orchestrator/app/vision/scan_assist.py:632-802` | A `vision_traces` insert failure on refusal/capture/adapter-failure branches returns the typed outcome with `trace_id=None` and no row, unlike parsed branches (`:817-827`, `:919-931`) which return `GUARD_ERROR trace_insert_failed`. | `_insert` returns `None` on exception (`:523-524`); its return is unchecked on those branches. | Check `trace_id` on every branch for one-row parity, or accept and document (suggestion). | backend-developer |
| note | — | `services/agent-orchestrator/app/vision/scan_assist.py:411-461,674-682` | Prior BLOCKER (envelope redaction dropped for RawCapture seams) is resolved: `_EnvelopeRedactionSeam` unions envelope elements into `RawCapture.meta` (viewport, elements, sensitive_regions preserved; `meta=None` still fails closed); regression oracle `tests/test/test_vision_scan_assist.py:1245-1411` green in QA w2. | Fix diff `c15e19705..HEAD` + QA w2 R1. | none. | — |
| note | — | `services/agent-orchestrator/app/vision/scan_assist.py:850-857` | Extra keys in a region (`selector`, `code`) are ignored rather than rejected; AC-25 permits ignore/reject and the dev report documents it. | AC-25 text; dev report. | none. | — |
| note | — | `services/agent-orchestrator/app/targets/desktop.py:746-771` | `_scan_mask_env` applies `mask_vision_text` (secrets + PII) to snapshot nodes on the default path too; real adapter envelopes were already secret-masked (`app/targets/envelope.py:45-51`), so the delta over F-123 is PII-class text only, required by AC-27 for persisted SiteModel/suite. | `_scan_mask_env` + `envelope.clean_scalar`. | none. | — |
**Verdict: Pass** — AC-21..AC-27 / D1..D6 conform by inspection (fail-closed default, trigger predicate, one call per triggered state, row identity `scan:<profile>:<12hex>` / page url / step 1, policy refusals via F-086, strict-JSON reply as data, grounding single-node hit-test, one-row failure outcomes without raising, masked label rendered only via `string_literal`); prior blocker verified fixed; only S1/S2 suggestions remain.
## Untested edges
- pytest was not run by this seat (grant denied, no `test_runner`); test proof is QA w2 on sources byte-identical to `c2c83df75`.
- S1 (same role+name across assisted elements) and S2 (`trace_insert_failed` on failure branches) are not covered by the oracle.
- A seam that is both callable and exposes `.capture` is routed to `.capture(viewport)` by `_EnvelopeRedactionSeam.capture:443-446` whereas `VisionCapturePipeline` prefers `seam()`; no such seam exists in the tree.
