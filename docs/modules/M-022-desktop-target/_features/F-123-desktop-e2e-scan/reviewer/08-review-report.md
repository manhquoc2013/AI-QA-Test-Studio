---
feature-id: F-123
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23T06:05:00Z
---
## Gates cited
- Reviewer lint on `71eff5b90` (HEAD, clean tree): `python -m ruff check app tests` (cwd `services/agent-orchestrator`, lint tool) → exit 0, `All checks passed!`.
- Oracle pytest: cited QA wave-1 rework-6 receipt `run_call_00_h1Rj0NH6FpcG20jOBV6X5287` (`pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`, cwd `services/agent-orchestrator` → 25 passed; reworked oracle bytes now clean on disk in `7d8c0aca1`). `desktop.py` unchanged since `d5a1c7406`: `git diff d5a1c7406 71eff5b90 -- app/targets/desktop.py` empty. Reviewer holds no pytest/`test_runner` grant; QA wave-2 receipt is **due at release**.
- Round-2 diff: `git diff 2af5907b0 71eff5b90` → `app/targets/desktop.py` +149, `tests/test/test_target_desktop_scan.py` +171, docs; `services/agent-orchestrator/pyproject.toml` unchanged.
## Scope inspected
- Full round-2 diff and current `app/targets/desktop.py:943-1404` (relocation, fatal guard, assist hook, persist), seams `app/vision/{scan_assist,redact,png_codec,policy}.py`, `app/explorer/store.py` save, `app/generator/__init__.py` model reads; `tests/test/test_target_desktop_scan.py` (reworked AC-16/18/19); feature-brief AC-16/18/19 settlement, design S1/S3c, F-124 D6, QA report, archived round-1 report. No sampling.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| resolved | — | services/agent-orchestrator/app/targets/desktop.py:959-983,1028-1032,1299-1315 | round-1 blocker SCAN_RELOCATE_SNAPSHOT_NOT_FATAL: relocation snapshot loss now re-raises TARGET_DISABLED, else sets `fatal_code`/`error_code`/`stop_expansion` and returns None; caller skips `navigation_error` when fatal; early return yields `case_count=0`, `suite_id=None`, typed `error_code` before any `SiteModelStore.save`/`generate_all` | code read at cited lines; AC-16, AC-18(b) | none | — |
| resolved | — | services/agent-orchestrator/tests/test/test_target_desktop_scan.py:56-66,603-635,700-716,740-741 | round-1 blocker ORACLE_GAPS_AC16_AC19: `RESULT_FIELDS` now 10 fields; `test_ac16` drives main-loop snapshot, mid-scan TOOL_UNAVAILABLE and relocation (`fail_snapshot_at=4`) partial oracles asserting `case_count=0`, `suite_id is None`, typed `error_code`; `test_ac18` loops three failure modes keeping prior SiteModel/suite/cases; `test_ac19` asserts `error_count==0`/`error_code is None` | code read at cited lines; QA report AC-16 row updated | none | — |
| note | — | services/agent-orchestrator/app/targets/desktop.py:1126-1186 | F-124 additive hook (`vision_assist=None` kw-only, `DesktopScanResult.vision_assist=None`) reviewed as new surface: per-page assist appended after a11y elements; `page["vision_assist"]` in-memory only (not in `site_hash` field list, store ignores extra page key, generator reads explicit fields); vision-off reaches `VisionPolicy` → `VISION_DISABLED`, 0 capture/trace/network; vision modules stdlib-only, no dep added | F-124 D6 read; oracle `:782-846`; pyproject diff empty | none | — |
| suggestion | low × possible | services/agent-orchestrator/app/targets/desktop.py:641-650,1270 | standing: `_TRUNCATION` unreferenced and `truncated_reason = fatal_code` can be an error code outside the closed enum listed in AC-16 (`feature-brief.md:35`) while design S3c says `truncated_reason=code` | unchanged from round 1 | reconcile brief wording with design S3c or map fatal to an enum member; drop/use `_TRUNCATION` | solution-designer / business-analyst |
## Verdict
Pass — both round-1 blockers verified closed on `71eff5b90`; new F-124 hook diff is additive/default-off and leaves F-123 behaviour, `site_hash`, suite and zero-leak contract unchanged; lint green; QA wave-2 receipt due at release; 1 standing suggestion.
## Untested edges
- Reviewer executed no pytest (seat shell denies `*pytest*`, no `test_runner`); oracle green is cited from QA wave-1 rework-6 receipt; QA wave-2 receipt is due at release.
- Vision-enabled path (`vision.enabled=true` with real capture/LLM) is F-124 acceptance scope, not re-executed here.
