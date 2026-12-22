---
verdict: Pass
stage: engineering-backend-developer-wave-1
module: M-022
wave: 1
---

# M-022 Desktop App Target — Developer Wave 1 Summary

## Delivered

Commit `1da95b660b65388a506c4fac1d0d3411bb3af38f` — 6 files changed
(+2040/−17) under `services/agent-orchestrator`:

- `app/targets/desktop.py` (**new**): `DesktopTargetAdapter` (`target_kind = "desktop"`),
  `parse_desktop_snapshot` → `target-snapshot/1` via `build_envelope`, 150-node cap with
  `truncated`/`complete`, refs `@<sid>:eN`, fixture `snapshot_id` preserved;
  `_usable_executable` tool resolution (`tool_probe` or `shutil.which("agent-desktop")`);
  single `_run_allowlisted` call per op; typed error pass-through
  (`STALE_REF`/`AMBIGUOUS_TARGET`), `details.candidates` for ambiguous windows.
- `app/targets/core.py`: `_adapter_for("desktop")` wiring; `snapshot` and `act` opt-in
  gate refusing `desktop` (and uniformly `android`/`ios`) with `TARGET_DISABLED` 403
  before spawn; boundary `STALE_REF`/`INVALID_ARGS` checks preserved ahead of the gate.
- `app/evidence/store.py`: adds `DESKTOP_TARGET_KINDS = ("screenshot", "log", "ui_tree")`
  beside unchanged `MOBILE_TARGET_KINDS` / `V2_KINDS` / `PROCESS_EVIDENCE_KINDS`.
- `app/campaigns/service.py`: `_evidence_profile` desktop branch reading
  `target_bindings.target_kind` (`OperationalError` → no row); desktop machine checks
  reuse `mobile_evidence.evaluate_machine_checks`, PASS→FAIL override and
  `check_results_json` persistence.
- Tests: `tests/test/test_target_desktop.py` (13 tests, AC-1..AC-7),
  `tests/test/test_target_desktop_evidence.py` (5 tests, AC-8..AC-12).

## Rework — verify defects closed (AC-1 / AC-2)

- `TOOL_UNAVAILABLE` 503 now returned for missing **and** non-runnable `agent-desktop`
  binary on both `snapshot` and `act`, and a `Popen`/`OSError` spawn failure maps to
  `TOOL_UNAVAILABLE`; zero spawn verified.
- `TargetCore.act` now enforces the `TARGET_DISABLED` opt-in gate before spawn (in
  addition to `snapshot`).
- +4 rework tests added:
  `test_ac2_probed_missing_or_non_executable_path_tool_unavailable_503`,
  `test_ac2_act_missing_binary_tool_unavailable_503_zero_spawn`,
  `test_ac2_spawn_oserror_maps_to_tool_unavailable_503`,
  `test_ac1_core_act_refuses_when_targets_enabled_revoked_zero_spawn`.

## Non-goals respected

No Rust/`ipc.schema.json`/UI Automation change; no schema migration (stays v9, no new
ladder step); no new runtime dependency; no vision/screenshot-as-decision; no
`knowledges/` copy (D-10); web/android/ios envelope, error codes and evidence constants
unchanged.

## Command results (cwd `services/agent-orchestrator` unless noted)

| Command | Result |
|---|---|
| `python -m pytest tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` | **18 passed** |
| `python -m pytest tests/test/test_target_adapter_core.py tests/test/test_target_mobile_evidence.py -q` | **15 passed** |
| `python -m ruff check app tests` | **All checks passed** |
| `python scripts/check_layers.py` (repo root) | **OK — 203 file(s) scanned, imports clean** |

Commit: `1da95b660b65388a506c4fac1d0d3411bb3af38f`.
