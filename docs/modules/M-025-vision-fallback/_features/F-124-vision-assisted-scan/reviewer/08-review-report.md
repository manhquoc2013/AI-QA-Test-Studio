---
feature: F-124-vision-assisted-scan
module: M-025-vision-fallback
stage: engineering-code-reviewer
verdict: Changes-requested
inputs: [TRI-1797929801218-4563.json, feature-brief.md, ba/00-lean-spec.md, design/00-design-plan.md, dev/05-dev-w1-F-124-vision-assisted-scan.md, qa/07-qa-report-w1.md, qa/acceptance-map.json, ADR-003, ADR-006, ADR-019, ADR-020]
---
## Gates cited
- `python -m pytest tests/test/test_vision_scan_assist.py -q` (cwd services/agent-orchestrator): 7 passed — QA receipt `07-qa-report-w1.md` for these source bytes; reviewer re-run refused by seat test permission (reviewer).
- `python -m ruff check app tests` (cwd services/agent-orchestrator): All checks passed, exit 0 (reviewer, revision d2e854ed).
- `python scripts/check_layers.py`: OK — 225 file(s), exit 0 (reviewer, revision d2e854ed).
- Scratch repro `repro_redaction_elements.py`: RawCapture seam with empty `meta.elements` + constructor password element (10,10,60,20) -> pixel (20,15) stays `[255,255,255]`, `changed=False`; bytes seam -> `[0,0,0]`, `changed=True` (reviewer).

## Scope inspected
`services/agent-orchestrator/app/vision/scan_assist.py`, `app/vision/__init__.py`, `app/targets/desktop.py` (vision hook, `_scan_mask_env`, `DesktopScanResult.vision_assist`), `tests/test/test_vision_scan_assist.py`; contracts in `app/vision/{capture,redact,grounding,policy,fallback}.py`, `app/security/secret_masker.py`, `app/explorer/{element_model,store}.py`, `app/llm/adapter.py`, `app/generator/__init__.py`.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| BLOCKER-1 | high × likely | `app/vision/scan_assist.py:619` (`app/vision/capture.py:95-112`) | A sensitive node present only in the state envelope (password/PII) is not blacked out on the outbound image: `VisionCapturePipeline` ignores its constructor `elements` whenever the seam returns `RawCapture` (the documented `CaptureSeam` shape and the test `_Capture`), planning redaction from `raw.meta` only; an invalid/out-of-bounds envelope region also fails open instead of `REDACTION_FAILED`. Breaks AC-27/BR-124-8/D4 zero-leak outbound. | Repro: RawCapture seam + empty meta -> pixel under password rect stays `[255,255,255]`; bytes seam -> `[0,0,0]`. No oracle covers envelope-only redaction. | In `scan_assist.py`, wrap the capture seam so the `RawCapture.meta.elements` given to the pipeline is the union of seam meta elements and `_redaction_elements(envelope)` before `plan_redaction`; also classify password by role OR name (`scan_assist.py:236` checks role only, D4 says role/name); add an AC-27 oracle where the sensitive node exists only in the envelope. | backend-developer (F-124) |
| suggestion | medium × possible | `app/vision/scan_assist.py:361-371` | `_locators` counts `same_role_name` only in `a11y_elements`; two accepted regions producing the same role+name both get `unique=True` on the role rung. | code read | Count previously accepted assisted elements with the same role+name as well. | backend-developer |
| suggestion | low × rare | `app/vision/scan_assist.py:437` | On refusal/capture/adapter failure branches the `_insert` return value is not checked, so a failed trace insert returns the outcome with no row and no `GUARD_ERROR trace_insert_failed` (parsed branches do check it). | code read | Check `trace_id is None` early or document the fail-open-to-no-row exception. | backend-developer |
| note | — | `app/vision/scan_assist.py:338` | Design D2 says region items with extra keys are rejected; implementation ignores extra keys. AC-25 allows ignore-or-reject and the dev report records it. | feature-brief AC-25; dev report | Accepted; keep the deviation recorded. | n/a |

## Verdict
Changes-requested — BLOCKER-1 (envelope-derived redaction regions are dropped for `RawCapture` seams); AC-21..AC-26, D1–D3, D5, D6, trigger/row identity, strict-JSON-as-data, failure rows and additive hook otherwise conform.

## Untested edges
- Reviewer did not re-execute pytest (seat permission denies test commands); QA receipt is for the same source revision.
- No oracle exercises redaction regions sourced only from the envelope — the gap behind BLOCKER-1.
