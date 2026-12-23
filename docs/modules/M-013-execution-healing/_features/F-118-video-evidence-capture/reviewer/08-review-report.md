---
feature-id: F-118
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-22
---
# Gates cited
- `python -m ruff check app/evidence/video.py app/api/server.py app/campaigns/service.py app/agents/runner_healer.py app/cli/campaign_run.py tests/test/test_f118_video_evidence.py` (cwd `services/agent-orchestrator`, @ `d68d261e9`) → exit 0, "All checks passed!" — run by this seat.
- `pytest tests/test/test_f118_video_evidence.py -q`: dev receipt `run_call_01_MhqLY79NY3f8epimcrkT3030` (19 passed) predates `fe12e9198` (server.py +3, service.py F-118 hunks) → stale for `d68d261e9`; QA wave-2 receipt is parallel, due at release.
- `git status --porcelain` clean on the six paths; `git diff fe12e9198 HEAD -- <six paths>` empty → handoff == validation revision.
# Scope inspected
`app/evidence/video.py`, `app/api/server.py:67,152-157`, `app/campaigns/service.py:50-60,368-427,532-588`, `app/agents/runner_healer.py:136-165,300-375,688-760`, `app/cli/campaign_run.py:215-275`, `tests/test/test_f118_video_evidence.py` (all 16 mapped test functions, 19 collected) sampled by hunk; QA map recount = 16 entries, names match file exactly; consumers of `VIDEO_KIND` and settings catalog verified in `service.py`, `runner_healer.py`, `store.py`, `resolve.py`, `security_scan/settings.py`, `ConfigurationCenter.tsx`.
# Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| S1-link-follow-temp-dir | suggestion, low × possible | `app/agents/runner_healer.py:707` | A `*.webm` symlink/reparse point inside the Playwright temp output dir is followed by `read_bytes()` and lands in the bundle (NFR-4 names "symlink in temp dir"); bounded because the generated script already runs arbitrary code and could write bytes itself | `p.is_file()` follows links; destination leaf is fixed `video.webm` and `EvidenceStore.record` rejects link leaves | reject link-like entries in `output_dir` (reuse store's `_is_link_like`) before reading | backend-developer |
| S2-cosmetic reason | nit, low × rare | `app/campaigns/service.py:415` | Zero-byte `.webm` PASS demotion reports `missing ['video']` though the file exists empty | gate appends `VIDEO_KIND` to `bundle["missing"]` | separate "empty video" reason string (optional) | backend-developer |
# Verdict
Pass — AC-55 (bool/default False/non-secret, project-writable, fail-closed read, scheme ladder via `resolve`), AC-56 (flag off: short-circuit before `_target_kind`, legacy `command` → PROCESS profile, args/log/payload/verdict unchanged), AC-57 (ON-only browser branch, idempotent `video_args`, fixed leaf, FAIL runs too), AC-58 (`V2_KINDS + ("video",)`; gate-only zero-byte reject; tamper → UNKNOWN), AC-59 (desktop/mobile early return precedes flag), AC-60 (`_record_video` never raises, `finally` rmtree) all satisfied; no caller value reaches SQL unescaped (parametrized `?`), video bytes never reach LLM, CLI's evidence-only catalog keeps the scan gate inert (`_resolve` → not registered → off), new key reachable through schema-driven `/settings/schema` UI. Note: turning the flag ON upgrades a `command`-bearing browser case from PROCESS to V2+video per frozen BA ruling — expected, not a defect.
# Untested edges
No pytest executed on `d68d261e9` by this seat (no test runner grant; QA wave-2 owns it, due at release); capture verified via probe subprocess, not a live Playwright run; F-119 slice coexisting in `runner_healer.py` is out of scope.
