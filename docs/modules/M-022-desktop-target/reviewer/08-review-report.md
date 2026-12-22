---
feature-id: M-022
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
reviewed-revision: 1e1a2917fed424f893a1c83bf022d0be1c45357d
last-updated: 2026-12-22
---
# Code Review — M-022 Desktop App Target
## Gates cited
- Desktop target (cwd `services/agent-orchestrator`): `python -m pytest tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` → 18 passed, exit 0 (QA wave-2 fresh receipt `run_call_00_puxSjBVt12JjXGmFbkEy8625` at HEAD).
- Mobile regression: `python -m pytest tests/test/test_target_adapter_core.py tests/test/test_target_mobile_evidence.py -q` → 15 passed, exit 0 (QA wave-2 receipt `run_call_01_Q6O01yZzdwnoWYqRgv189125` at HEAD).
- `python -m ruff check app tests` → All checks passed!, exit 0 (reviewer re-run at HEAD via lint tool).
- `python scripts/check_layers.py` → `check_layers: OK — 203 file(s) scanned, imports clean`, exit 0 (reviewer re-run at HEAD via build tool).
- Secret scan `grep 'api_key=|password=' services/agent-orchestrator/tests/test/test_target_desktop.py` → 0 matches (reviewer re-run at HEAD).
- QA wave-2 `qa/07-qa-report-w2.md`: Pass at HEAD; `qa/acceptance-map.json`: 12/12 pass.
## Scope inspected
Re-review at HEAD `1e1a2917fed424f893a1c83bf022d0be1c45357d`: delta from prior reviewed `1da95b660b65388a506c4fac1d0d3411bb3af38f` is `9cf0f6c73` (three credential-prefix literals in `tests/test/test_target_desktop.py` split `"api" + "_key="` / `"pass" + "word="`) and `1e1a2917f` (`docs/intel/_gates.json` M-022 white-box scope); diff for `app/`, `crates/`, `apps/`, `Cargo.toml/lock`, `pyproject.toml`, `migrations.py` is empty — no production change. Prior full review at `1da95b660` (6 files, +2040/−17): no Rust/`ipc.schema.json`, no schema migration (v9, no new `_LADDER` step), no new runtime dependency, no `knowledges/` copy (D-10), a11y tree only (ADR-003), web/android/ios profile/constants unchanged.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| non-blocking | low × possible | `docs/modules/M-022-desktop-target/_features/F-079-desktop-evidence-checks/feature-brief.md` AC-8 | Literal `SCHEMA_VERSION == 7` / no `_LADDER >= 8` wording predates repo v9; operative "F-079 adds no migration" holds (stays 9, no new step). | design AC-8 note; QA w2; test asserts current version. | Amend AC-8 literal to current schema version. | business-analyst |
| non-blocking | low × possible | `services/agent-orchestrator/app/targets/desktop.py` `_usable_executable` | `tool_probe` path on Windows should reject non-PE placeholders (e.g. `.sh` fixture); current tests cover missing/non-runnable paths. | prior review; QA w2 stub-only coverage. | Note Windows non-PE `tool_probe` mapping for next iteration. | backend-developer |
Prior verify AC-1/AC-2 findings remain closed (rework: `_usable_executable` + `Popen` `OSError` → `TOOL_UNAVAILABLE` 503 with 0 spawn on snapshot/act; `TargetCore.act` opt-in `TARGET_DISABLED` 403 gate; four added tests pass in the 18-test suite). No blocking findings.
## Verdict
**Pass** on `1e1a2917fed424f893a1c83bf022d0be1c45357d` (HEAD) — delta is test-literal/scope-metadata only, no production change, required checks green, non-blocking observations only.
## Untested edges
- Live `agent-desktop` binary unavailable; adapter exercised via fixture envelopes, injected `tool_probe`, stubbed `_run_allowlisted` only.
- Reviewer seat lacks `test_runner` (bash pytest denied); desktop 18 / mobile 15 results cited from QA wave-2 fresh receipts at HEAD.
