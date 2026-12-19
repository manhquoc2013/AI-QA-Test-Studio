---
feature-id: M-021
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-19
---
## Gates cited
- QA wave 2 on `f9aa6aacb` (`qa/07-qa-report-w2.md`): four target test files 26 passed (`run_call_03_z1LPPq49h2CPu99d7jqw7448`); legacy v7-bumped files 27 passed (`run_call_04_bNjpSQACXOL0Fa4EDazh3656`); 25 per-AC nodes passed (`run_call_00_MW9sYwgP3MKCPU1e3a8i7622`); 22-file sweep 207 passed (`run_call_01_04krWc8OxhHrSa90SNZe9207`); ruff, check_layers, IPC schema byte-identity and white-box gate (26 pass) green. Pending: none.
- Checks this seat ran on `f9aa6aacb`: scoped lint `python -m ruff check` over the 7 changed app files + 4 target test files (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`; `repro_stream_hang.py` → `HUNG_CHILD: alive_after_18s=False, TargetError: adb command timed out, elapsed 15.0s`; `STDERR_FLOOD: alive_after_8s=False, elapsed 0.08s`; read of `git diff 2a1d43239 f9aa6aacb` (9 app/test files, +340/-62); test-runner unavailable to this seat, QA receipts reused.
## Scope inspected
Rework diff `2a1d43239..f9aa6aacb` in full (`targets_router.py`, `campaigns/service.py`, `targets/android.py`, `targets/ios.py`, `targets/core.py` and 3 modified test files) on top of the prior full-app review of `9db9adf34..2a1d43239`; no other production path changed; no unreviewed production path.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| BLOCK-1 closed | High × Possible (was) | `app/targets/android.py:192,224`; `app/targets/ios.py:165,197` | Previously a hung tool bypassed the 15 s deadline and a stderr flood deadlocked the request and event loop | Both pipes drained by daemon readers under one `time.monotonic()` deadline with kill on expiry; repro: typed TARGET_ERROR at 15.0 s and 300 KB stderr completed in 0.08 s; AC-12/AC-18 hung-child and flood oracles added | none | backend-developer |
| BLOCK-2 closed | High × Possible (was) | `app/campaigns/service.py:367-372` | Previously `_gate_pass` inferred `run_id` from `evidence_dir`, accepting PASS without a caller-supplied `run_id` | Inference removed; `elif not run_id` returns UNKNOWN; `test_target_mobile_evidence.py:_record` now passes explicit `run_id=RUN_ID`; `_evidence_profile` catch narrowed at :457-460 | none | backend-developer |
| BLOCK-3 closed | Medium × Likely (was) | `app/api/targets_router.py:31-42` | Previously `/targets/*` error body omitted `details` | `_error` now returns `{code, message, details}`; AC-7 oracle asserts all three keys on 422 and 409 bodies | none | backend-developer |
| S-1 closed | Medium × Possible (was) | `app/targets/android.py:129`; `app/targets/ios.py:108` | Previously `role_state state="enabled"` could never pass on adapter envelopes | Both parsers now emit `enabled` (`enabled="true"` / `raw.get("enabled") is not False`); no positive end-to-end oracle yet | Add a positive enabled-node oracle when convenient | qa-engineer |
| S-7 | Medium × Possible | `tests/test/test_target_mobile_evidence.py:208` | AC-21 tamper-to-record assertion now passes by run-id binding mismatch (`run_id=RUN_ID + "-tampered"`, rejected by `_evidence_dir_bound` at `service.py:387`) rather than the tampered bundle hash, so the hash-mismatch → record no-PASS path is no longer exercised | code read; bundle verify still asserted at :206-207 | Call `_record(conn, root, case_dir)` with default `run_id=RUN_ID` so tamper is the deciding rejection | qa-engineer |
| S-2 | Medium × Possible | `app/targets/android.py:149-170` | `check_touch_target_48dp` tests width only while `check_touch_target_44pt` uses min(width,height); a 200×20 px clickable node passes at 160 dpi | source read | Check both dimensions or document width-only in the design | backend-developer |
| S-4 | Low × Likely | `app/evidence/store.py:228-252,346-368` | `record_masked_text` rewrites `manifest.json` to `{"entries":[...]}` while `_append_manifest` writes an array; manifest shape depends on write order | code read | Keep one manifest shape | backend-developer / qa-engineer |
| S-5 | Low × Likely | `app/targets/android.py:240`; `app/targets/ios.py:213` | Non-streaming test-double fallback is unreachable in production and spawns twice; `except Exception: pass` remains | code read | Remove the branch and keep streaming fakes | backend-developer |
**Verdict:** Pass on `f9aa6aacba4e21fc29d84d0494828a3ab2988c99` — BLOCK-1, BLOCK-2 and BLOCK-3 verified closed in source and by repro; remaining items are non-blocking suggestions (S-7, S-2, S-4, S-5); QA wave-2 Pass holds on the same revision.
## Untested edges
Live adb/axe/simctl against a physical device or macOS simulator (not present here); cross-process CLI `act` after `snapshot` (in-memory registry, STALE_REF by design); positive `role_state enabled` end-to-end on an adapter envelope; browser a11y regression relies on the cited QA sweep, not re-run by this seat.
