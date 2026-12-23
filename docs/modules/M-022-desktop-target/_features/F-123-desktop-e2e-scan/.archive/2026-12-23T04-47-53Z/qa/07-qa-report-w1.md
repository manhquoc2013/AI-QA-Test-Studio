---
feature: F-123-desktop-e2e-scan
module: M-022-desktop-target
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
generated-at: 2026-12-23T04:25:00Z
rework: 4
inputs: [feature-brief.md, ba/00-lean-spec.md, design/00-design-plan.md, TRI-1797929801218-4563.json, reviewer/08-review-report.md]
---

# QA Wave 1 Report — F-123 Desktop Accessibility Scan & Suite

## Scope and write boundary
- Owned: `tests/test/test_target_desktop_scan.py` (7 oracles, AC-13..AC-19), `qa/acceptance-map.json` (10 entries: 7 new + 3 reused F-078), this report. Product sources untouched (BR-7; `app/targets/desktop.py` is dev-owned; `test_architect.py`, `api_test.py`, `test_artifact.py`, `migrations.py`, `core.py`, adapters, `apps/**`, `crates/**` unchanged; no new dependency).
- `feature-brief.md` `## Testing Strategy` not edited (seat grant excludes it); strategy lives here and in `acceptance-map.json`.

## Pinned acceptance seam
`app.targets.desktop.scan_desktop_app(conn, project_id=..., profile_id=..., settings=..., max_states=15, max_depth=2, max_errors=3)` → `DesktopScanResult` (10 fields: `site_hash, page_count, element_count, flow_count, edge_count, case_count, suite_id, truncated_reason, error_count, error_code`).
Fixture replaces only the `agent-desktop` boundary (`desktop._run_allowlisted` + `shutil.which`); real `DesktopTargetAdapter`, `TargetCore` opt-in gate, `SiteModelStore`, `generate_all`/`persist_case_set`, v10 `test_suites`/`suite_cases` repository and `SettingsStore`/`TARGET_SETTING_KEYS` run. Artifact root via `canonical.artifact_root`; suite name `desktop-scan:<profile_id>`; `settings=None` ⇒ disabled.

## Rework fixes
- Attempt 2 (oracle): `test_target_desktop_scan.py:753` serialized `_NamedRow` rows → `TypeError`; fixed via `[list(row) for row in _suites(conn)]` (leak oracle unchanged).
- Attempt 4 (reviewer `ORACLE_GAPS_AC16_AC19`, resolved):
  - `RESULT_FIELDS` now lists all 10 AC-19 fields incl. `error_count`/`error_code`; AC-19 also asserts clean-scan `error_count == 0`, `error_code is None`.
  - `test_ac16` gained mid-scan snapshot `TARGET_ERROR` partial, mid-scan `TOOL_UNAVAILABLE` partial, and relocation snapshot (`fail_snapshot_at=4`) partial — each asserts `case_count == 0`, `suite_id is None`, typed `error_code` ∈ `ERROR_CODES`, zero `site_models`/`test_suites`/cases rows.
  - `test_ac18` replaced the `try/except any TargetError` block with a deterministic loop over `fail_snapshot_at=2` (main loop), `4` (relocation, `TARGET_ERROR`) and `4` (`TOOL_UNAVAILABLE`); each asserts the typed partial (`case_count=0`, `suite_id=None`, exact `error_code`) AND prior `site_hash`, 3 pages, 1 SiteModel, 1 suite, suite membership and case ids intact.
- Attempt 5: re-ran on HEAD `cc4bb2e4b`; `ORACLE_GAPS_AC16_AC19` stays resolved (this attempt writes the report artifact; oracle edits already on disk). The reviewer's `08-review-report.md` still lists `ORACLE_GAPS_AC16_AC19` unchanged — stale against the updated oracle.

## BA rework review
- `feature-brief.md` + `ba/00-lean-spec.md` (docs-only) align AC-13..AC-19 with design S1-S4d + oracle: 10-field result, closed `truncated_reason` enum, `TAP_ROLES`/role aliases, `criteria_json`, mid-scan partial-no-DB, OD-1..OD-5 settled, `SCHEMA_VERSION=10`. Earlier QA assumptions resolved.

## AC → oracle map
| AC | Oracle | Technique |
|---|---|---|
| AC-13 | `test_ac13_*` | absent/false settings, unknown profile 404, android 422, missing tool 503; zero spawn/rows/artifacts; `TARGET_SETTING_KEYS` default false |
| AC-14 | `test_ac14_*` | 3-screen fixture: counts, SiteModel hash, suite name + ordered membership, `cases/case_set.json` second oracle |
| AC-15 | `test_ac15_*` | BFS depths, disabled/non-interactive excluded, textbox/combobox never tapped, edge trigger, revisit no dup page |
| AC-16 | `test_ac16_*` | `max_states` 15/16, `max_depth` 2 + override, `max_errors` (`truncated_reason == "max_errors"`) vs under-limit; mid-scan snapshot/`TOOL_UNAVAILABLE`/relocation partial ⇒ no DB write |
| AC-17 | `test_ac17_*` | 0 flow: no suite, `case_count=0`, `suite_id=None`, SiteModel saved |
| AC-18 | `test_ac18_*` | rescan stable hash, 1 SiteModel/suite, same ordered cases; failed rescan (main-loop + relocation + relocation tool loss) returns typed partial and keeps prior model/suite |
| AC-19 | `test_ac19_*` + 3 reused F-078 tests | 10 result fields, envelope keys, closed error/status table, deps, no vision/LLM, socket blocked, `PASSWORD` placeholder, zero raw secret in model/suite rows/artifacts |

Reused unchanged in `qa/acceptance-map.json`: `test_target_desktop.py::test_ac3_fixture_envelope_snapshot_id_flags_refs_and_150_cap`, `::test_ac1_opt_in_default_false_target_disabled_403_zero_spawn`, `::test_ac7_adapter_for_desktop_persistence_and_safe_logging`.

## Executed evidence (current HEAD cc4bb2e4b, rework 5)
1. `pytest tests/test/test_target_desktop_scan.py tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` (cwd services/agent-orchestrator, receipt `run_call_01_rwDS3H17P1ViwqOt7Qqk9974`) → exit 1, **23 passed, 2 failed**:
   - `test_ac16` (relocation block) and `test_ac18` (`relocation` iteration) fail with `case_count == 2` instead of 0 — they expose the product defect `SCAN_RELOCATE_SNAPSHOT_NOT_FATAL` (`app/targets/desktop.py:917,925,951-969,1176`, owner backend-developer): a `TARGET_ERROR` snapshot inside `_relocate` is treated as a budgeted act error, so the scan saves a partial SiteModel and upserts suite membership instead of returning partial-unsaved. This is an expected-red implementation result, not an oracle failure; mid-scan main-loop snapshot, mid-scan `TOOL_UNAVAILABLE` and relocation `TOOL_UNAVAILABLE` partial oracles pass.
2. `cd services/agent-orchestrator && python -m ruff check app tests` (lint tool) → exit 0, `All checks passed!`.

## Assumptions and notes
- `assumption`: `element_count` counts enabled interactive elements across discovered pages; edges asserted as distinct `(from_url, to_url, trigger.name)` triples.
- `note`: reviewer suggestion `_TRUNCATION`/fatal `truncated_reason` enum mismatch is owned by solution-designer/business-analyst, not this stage; oracle asserts `error_code` rather than pinning `truncated_reason` for fatal partials.
- `note`: module-level `docs/modules/M-022-desktop-target/ba/00-lean-spec.md` still mentions v7 schema — outside this feature dispatch (owner business-analyst).
