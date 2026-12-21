---
feature-id: M-025
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-21T14:20:00Z
revision: 09ba795411f6176d3e96e450abd5589e99fc598c
---
# 08 — Code review: Vision Locator Fallback (M-025)
## Gates cited
- QA wave-2 receipts on 09ba79541 (cwd `services/agent-orchestrator`, cited, not re-run — this seat holds no test-runner grant, `bash` pytest refused): 4 vision oracles `run_call_00_KABYCojAkGVIOLchICl15795` 21/21; context-compression+settings `run_call_00_cMhzzaTYWuxG2cvGPQpJ1025` 68/68; healing/llm/runner neighbours `run_call_00_WaJmeNM6hmwqELOxsQdM1075` 75/75; hook+f045 `run_call_00_ET_xSFdMipMsdtKjwPUjgVx3082` 15/15; `ruff check app tests` and `check_layers.py` exit 0.
- Reviewer scoped check at 09ba79541: `python -m ruff check app/agents/runner_healer.py tests/test/test_runner_healer_vision_hook.py tests/test/test_context_compression.py tests/test/test_f045_runner_healer.py` → All checks passed, exit 0.
- Reviewer diff inspection `717ac38d7..09ba79541` (B-1/B-2/white-box fix); full `0b6e57f6a..717ac38d7` review carried from attempt 1.
## Scope inspected
Delta `717ac38d7..09ba79541`: `app/agents/runner_healer.py:337-382` (D2 hook parsing), NEW `tests/test/test_runner_healer_vision_hook.py` (206 lines), `test_context_compression.py:959-976` (`VISION_SETTING_KEYS` appended to expected union), `test_f045_runner_healer.py:31,381-384` (unique `RUN-CANARY-<hex>` run_id), `dev/05-dev-w1-vision-fallback.md`, `qa/07-qa-report-w2.md`; everything in attempt-1 scope (`app/vision/*.py`, adapter/settings/server diffs, 4 oracles + support) re-confirmed unchanged by the delta stat.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B-1 resolved | — | `app/agents/runner_healer.py:340-376` | Prior: D2 payload `a11y_text` + viewport mapping broke. Now reads `a11y_text` with `text` fallback, accepts mapping or 2-sequence, normalises to `(w,h)`, rejects bool/non-positive → default; new test exercises production `RunnerHealer._run_case`: RESOLVED→HEALED with no `heal_provider` call and no diff, REJECTED→existing heal loop, `a11y_matches==1` skips hook, legacy shape parses. | `test_runner_healer_vision_hook.py:91-206`; QA 15/15 receipt. | none (closed). | backend-developer |
| B-2 resolved | — | `tests/test/test_context_compression.py:959-976` | Prior: exact-set assertion broke on `VISION_SETTING_KEYS`. Now appends `*VISION_SETTING_KEYS` to the expected union, equality assertion intact; QA context-compression battery 68/68. | Diff `717ac38d7..09ba79541`; QA battery 2 receipt. | none (closed). | qa-engineer |
| S-5 | low × possible (suggestion) | `app/agents/runner_healer.py:352-371` | Malformed `viewport` (bad type, bool, non-positive) silently defaults to `(300, 200)` and still calls the locator; grounding then runs against a viewport that may not match the screenshot. Fail-soft (hit-test + `selector_matches` still gate any action, no write), but skipping the hook (`NOT_APPLICABLE`) would be cleaner. | Code path lines 352-371; no test asserts malformed viewport outcome. | Treat malformed viewport as hook-not-applicable instead of defaulting. | backend-developer |
| S-1 | low × possible (suggestion) | `app/vision/capture.py:131` | `verify_redaction` runs before the bytes-cap downscale; final bytes never re-verified and plan not rescaled (nearest-neighbour preserves black, no leak; D3 says "final PNG"). | `capture.py:123-141`. | Re-verify final bytes after downscale. | backend-developer |
| S-2 | low × possible (suggestion) | `app/vision/grounding.py` `parse_bbox_norm` | `json.loads` accepts `NaN`; passes range checks then `int(round(nan))` raises → GUARD_ERROR not REJECTED (fail-closed). | NaN comparisons all false. | Reject non-finite floats as REJECTED. | backend-developer |
| S-3 | low × possible (suggestion) | `app/vision/redact.py:193` | `out.replace(";\n","; ")` rewrites pre-existing `;`+newline in screen text (cosmetic). | Line 193 after `mask`. | Restore only normalised separators. | backend-developer |
| S-4 | low × possible (suggestion) | `app/agents/runner_healer.py:377-379` | `except Exception: vision_resolved = False` swallows hook failures silently (fail-closed via heal loop). | `AP-CODE-SWALLOW`; no trace/log. | Record failure reason on the case report. | backend-developer |
## Verdict
**Pass** — both attempt-1 blockers closed at 09ba79541 (D2 hook contract + test; M-023 composition oracle reconciled, white-box canary idempotent, assertions unchanged). Security core re-confirmed on the delta: default-off kill switch, fail-closed redaction before adapter, SecretMasker+PII mask before compressor/budget/adapter, `mask_messages` preserves data URI and text-only payloads, no `build_patch`/`healing_patches`/diff in `app/vision/`, no image/DOM persistence (sha256 only), frozen `SCHEMA_VERSION`/IPC/`V2_KINDS`; ruff clean.
## Untested edges
- Acceptance execution is QA's (wave-2 receipts above); this seat could not run pytest (no grant) — B-1/B-2 closure verified by reading the exact rework diffs and the new hook test.
- Risk: bytes/callable capture seam synthesises `ScreenMeta` from caller `elements` (`capture.py:117`), so empty elements pass with 0 regions; a production caller passing `vision_locator` remains open per D2's optional seam.
- Non-PNG input and real Playwright `CaptureSeam` metadata uncovered by wave-1 oracles (declared OD-3 deferral); malformed-viewport path (S-5) has no test.
