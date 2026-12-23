---
feature-id: F-123
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Changes-requested
last-updated: 2026-12-23T03:45:00Z
---
## Gates cited
- Reviewer fresh on `2af5907b0` (HEAD): `cd services/agent-orchestrator && python -m ruff check app tests` → exit 0, `All checks passed!`.
- Oracle pytest: no `test_runner` grant and this seat's shell denies `*pytest*`; cited receipt is QA wave-1 `run_call_00_pA5PjuBtQchHCwZLIxTh4299` (`pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` (cwd `services/agent-orchestrator`) → exit 0, 25 passed) over byte-identical code: `git diff 51c09df91 2af5907b0 -- app/targets/desktop.py` empty (only oracle `:753` changed in `2a980d74e`). QA wave-2 receipt is **due at release**.
- Write boundary: `51c09df91` product write = `app/targets/desktop.py` only (+ oracle, docs); `2a980d74e` = oracle + docs only; AC-19 frozen paths untouched by both.
## Scope inspected
- `app/targets/desktop.py:628-1279` (full scan block, inline read), seams `app/targets/core.py` (`snapshot`/`act` signatures, `is_targets_enabled`), `app/targets/errors.py`, `app/explorer/element_model.py`, `app/explorer/flow_graph.py`, `app/explorer/store.py` (`save`), `app/repository/repository.py` suite methods; `tests/test/test_target_desktop_scan.py` (all 758 lines); feature brief AC-13..AC-19, design S1-S4d, QA wave-1 report, acceptance map. No sampling.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| blocker | high × possible | services/agent-orchestrator/app/targets/desktop.py:917,925,951-969 | app/window dies during `_relocate` (relaunch snapshot `:917` or hop-replay snapshot `:925`, e.g. BASE_SCREENS after tapping `About`, before `Back`): the `except TargetError` at `:954` treats the snapshot failure as a budgeted act error (`error_count += 1`, `stop_reason="navigation_error"`, `fatal_code` stays `None`), so `:1176` does not return early and the scan saves a partial SiteModel and upserts `desktop-scan:<profile>` membership (removing cases of the prior complete suite) instead of partial-unsaved | `_snapshot()` at `:917/:925` shares the single catch `:954-969` whose only escalations are TARGET_DISABLED/TOOL_UNAVAILABLE; early-return guard `:1176` keys on `fatal_code`; violates AC-16 ("snapshot/`TOOL_UNAVAILABLE` giữa chừng ⇒ … KHÔNG ghi DB") and AC-18(b) | classify every `TargetCore.snapshot` failure inside `_relocate` like `:1014-1022` (re-raise TARGET_DISABLED, else fatal → stop, partial unsaved); keep act errors budgeted; add the relocation regression oracle | backend-developer |
| blocker | medium × likely | services/agent-orchestrator/tests/test/test_target_desktop_scan.py:54-63,528-588,648-665 | the oracle cannot fail on the defect above or on two frozen result fields: `RESULT_FIELDS` checks 8/10 AC-19 fields (missing `error_count`, `error_code`); `test_ac16` has no mid-scan snapshot/`TOOL_UNAVAILABLE` partial assertion although `qa/07-qa-report-w1.md:35` claims it; `test_ac18` only drives main-loop `fail_snapshot_at=2` and accepts any `TargetError` | `:54-63`; `TOOL_UNAVAILABLE` occurs only at `:424/:428`, `:701/:709`; `:648-665` | add `error_count`/`error_code` to `RESULT_FIELDS`; add mid-scan snapshot + TOOL_UNAVAILABLE partial oracles (incl. relocation `fail_snapshot_at=4`) asserting `case_count=0`, `suite_id is None`, typed `error_code`, no new rows, prior suite intact; fix the QA report AC-16 row | qa-engineer |
| suggestion | low × possible | services/agent-orchestrator/app/targets/desktop.py:641-650,1146-1147 | `_TRUNCATION` is never used and `truncated_reason = fatal_code` yields codes (`TARGET_ERROR`, `TOOL_UNAVAILABLE`) outside the closed enum listed in AC-16 (`feature-brief.md:35`), while design S3c says `truncated_reason=code` | design S3c line 28 vs AC-16 enum; `_TRUNCATION` unreferenced | reconcile AC-16 wording with design S3c (or map fatal to an enum member) and drop/use `_TRUNCATION` | solution-designer / business-analyst |
## Verdict
Changes-requested — AC-13..AC-19 otherwise conform on `2af5907b0` (opt-in gate, profile/args/tool errors, content-hash BFS + role filter, budgets, v10 suite upsert/membership, rescan idempotence, masking/offline); blocker 1 is a product defect against AC-16/AC-18(b), blocker 2 is the oracle gap that let it pass green; 1 standing suggestion.
## Untested edges
- Reviewer executed no pytest and no behavioral repro (`python -m pytest` denied by seat shell; no `test_runner`); the relocation trace is static from the reviewed bytes; QA wave-2 receipt is due at release.
- Not re-run: `python scripts/check_layers.py` (dev receipt: 207 files OK on `51c09df91`).
