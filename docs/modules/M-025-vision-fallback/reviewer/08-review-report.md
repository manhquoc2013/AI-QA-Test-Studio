---
feature-id: M-025
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Changes-requested
last-updated: 2026-12-21T13:10:00Z
revision: 717ac38d70e76a29093a913480b51e64c33c1fb6
---
# 08 — Code review: Vision Locator Fallback (M-025)
## Gates cited
- QA wave-1 receipt `run_call_01_SobJ1BRupq0CyCG4BnZa8093` (cwd `services/agent-orchestrator`, 4 oracle files, 21 passed, exit 0) — QA-owned, accepted as cited; this seat holds no test-runner grant (`bash` pytest denied), not re-run.
- Reviewer scoped check at 717ac38d7: `python -m ruff check app/vision app/llm/adapter.py app/settings/registry.py app/api/server.py app/agents/runner_healer.py tests/test/test_vision_{policy_budget,redacted_capture,zero_leak,grounding_guard}.py tests/test/vision_oracle_support.py` → All checks passed (exit 0).
- Static derivation (not executed): `tests/test/test_context_compression.py:976` is red on this revision (`SHIPPED_SETTING_KEYS` now carries `VISION_SETTING_KEYS`).
## Scope inspected
`0b6e57f6a..717ac38d7`: `app/vision/*.py` (9 files), `app/llm/adapter.py`, `app/settings/registry.py`, `app/api/server.py`, `app/agents/runner_healer.py`, 4 oracle files + `vision_oracle_support.py`; `implementations.yaml`, lean spec, design D1–D6, F-086/087/088 briefs, ADR-019/020, QA/dev reports, seams `self_healing.selector_matches`, `app/settings/registry.py`, `app/api/server.py:133`, `test_context_compression.py:954-982`.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B-1 | medium × likely (blocking) | `app/agents/runner_healer.py:346-348` | A producer following design D2 emits `vision_context={"step_no","a11y_text","viewport":{"width":w,"height":h},...}`: hook reads `text` (empty → a11y text never reaches model) and `tuple(viewport)` → `("width","height")` → `int("width")` ValueError at `app/vision/capture.py:91` → caught at `app/vision/fallback.py:476` → GUARD_ERROR row `unexpected_error`; fallback silently dead, one attempt charged to circuit. No test passes `vision_locator`/`vision_context`. | D2 (`design/00-design-plan.md:19`) pins `a11y_text` + viewport mapping; impl reads `text`/`system`/2-tuple; grep over `tests/test/` shows hook unexercised. | Read `a11y_text` (accept `text` fallback), viewport mapping or 2-sequence; add RunnerHealer dispatch test (D2 payload, RESOLVED→HEALED, refusal→heal loop). | backend-developer |
| B-2 | medium × certain (blocking) | `tests/test/test_context_compression.py:976` | Adding `VISION_SETTING_KEYS` to `SHIPPED_SETTING_KEYS` (`app/api/server.py:133`) falsifies M-023's exact-set assertion `set(keys)==existing∪{MODE_KEY}` by 6 keys; suite gate `scripts/test-all.ps1` is red on the delivered revision. QA noted it (`qa/07-qa-report-w1.md:160-163`); dev report records no fix or run. | `git diff 0b6e57f6a..HEAD -- app/api/server.py`; `test_context_compression.py:973-976` unchanged; AC-1 requires the merge. | Relax line 976 to superset check (or add `VISION_SETTING_KEYS` to expected union) and record the M-023 run; outside M-025 write boundary → route one-line change. | qa-engineer (via orchestrator) |
| S-1 | low × possible (suggestion) | `app/vision/capture.py:131` | `verify_redaction` runs before the bytes-cap downscale; final bytes never re-verified and plan not rescaled. Nearest-neighbour samples only source pixels so redacted regions stay black (no leak), but D3 says "final PNG". | `capture.py:123-141`: redact → verify → downscale loop. | Re-verify (or rescaled check) on final bytes after downscale. | backend-developer |
| S-2 | low × possible (suggestion) | `app/vision/grounding.py` `parse_bbox_norm` | `json.loads` accepts `NaN`; it passes range comparisons then `int(round(nan))` raises → outcome `GUARD_ERROR`, not `REJECTED` (fail-closed, wrong bucket). | NaN comparisons all false. | Reject non-finite floats as `REJECTED("bad_bbox")`. | backend-developer |
| S-3 | low × possible (suggestion) | `app/vision/redact.py:193` | `out.replace(";\n","; ")` rewrites pre-existing `;`+newline in screen text (cosmetic alteration before model). | Line 193 after `mask`. | Restore only normalized separators. | backend-developer |
| S-4 | low × possible (suggestion) | `app/agents/runner_healer.py:357` | `except Exception: vision_resolved = False` swallows every hook failure silently (fail-closed via heal loop). | `AP-CODE-SWALLOW`; no trace/log. | Record failure reason on the case report. | backend-developer |
## Verdict
**Changes-requested** — B-1 (hook contract diverges from D2, integration untested) and B-2 (M-023 oracle red). Security core holds: default-off kill switch, fail-closed redaction before adapter, SecretMasker+PII mask before compressor/budget/adapter, `mask_messages` keeps data URI and text-only payloads intact, no `build_patch`/`healing_patches`/diff in `app/vision/`, no image/DOM persistence (hash only), frozen `SCHEMA_VERSION`/IPC/`V2_KINDS`, ruff clean. Risk: bytes/callable capture seam synthesises `ScreenMeta` from caller `elements` (`capture.py:117`) so empty elements pass with 0 regions — real Playwright producer must pass sensitive regions; end-to-end `vision_locator` wiring remains open per D2 optional seam.
## Untested edges
- RunnerHealer `vision_locator` hook: no test covers the locator-failure branch, `vision_context` parsing, or `status="HEALED"` (B-1).
- `test_context_compression.py` not executed on this revision (no test-runner grant; B-2 derived statically); `test_f045_runner_healer.py` env failures (stale sidecar, per dev report) not re-verified.
- Non-PNG input and real Playwright `CaptureSeam` metadata uncovered by wave-1 oracles (declared OD-3 deferral).
