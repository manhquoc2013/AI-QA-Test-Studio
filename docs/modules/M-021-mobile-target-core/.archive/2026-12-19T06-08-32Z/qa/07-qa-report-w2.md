---
stage: engineering-qa-engineer-wave-2
status: complete
verdict: Pass
confidence: high
module: M-021
module-name: Mobile & Target Core
features: [F-074, F-075, F-076, F-077]
revision: f9aa6aacba4e21fc29d84d0494828a3ab2988c99
report-version: 3
generated: 2026-12-19
triage: docs/intel/_intake/TRI-1797653693480-59ae.json
inputs: [docs/intel/_intake/TRI-1797653693480-59ae.json]
---

# M-021 Mobile & Target Core — QA wave 2 report (validation, wave P7.2)

- **Stage:** `engineering-qa-engineer-wave-2`
- **Verdict:** **Pass** — all 25 M-021 acceptance oracles (AC-1..AC-25), the four target test files (26 passed), the two v7-bumped legacy files (27 passed), the 22-file regression sweep (207 passed), ruff, check_layers, `ipc.schema.json` byte-identity and the M-021 white-box gate are **green** on `f9aa6aacba4e21fc29d84d0494828a3ab2988c99`.
- **Triage record (cited verbatim):** `docs/intel/_intake/TRI-1797653693480-59ae.json` — `change_type: implementation`, `target_module: M-021`, `change_class: C3`, `full_pipeline`.
- **Validation revision:** `f9aa6aacba4e21fc29d84d0494828a3ab2988c99` ("chore(candidate): M-021 validation candidate", HEAD at dispatch).
- **Re-validation history:**
  - pass 1 on `ca1f6998a` → `Changes-requested` (`LEGACY_TEST_V7_REGRESSION`, `test_settings_registry.py:465-468` v6 pin); fixed test-only in `39d56e8ab`.
  - pass 2 on `2a1d43239` → `Pass` (v6 pin pinned `previous = 5`; 207 passed).
  - pass 3 (this report) on `f9aa6aacb` after the code-reviewer `Changes-requested` rework closing **BLOCK-1** `STREAMING_TIMEOUT_DEADLOCK`, **BLOCK-2** `PASS_GATE_RUN_ID_INFERENCE`, **BLOCK-3** `ERROR_BODY_MISSING_DETAILS`. The whole battery was re-run fresh on `f9aa6aacb`; closure notes in §5.
- **Clean-tree check:** `git status --porcelain -- services/agent-orchestrator` → **empty** (exit 0) at dispatch and after all reads/runs on `f9aa6aacb`. `git status --porcelain -- docs/modules/M-021-mobile-target-core/qa/` → **empty** before this report and `acceptance-map.json` were written.
- **Production source modified by this seat:** **none**. Files written by this seat: `docs/modules/M-021-mobile-target-core/qa/07-qa-report-w2.md`, `docs/modules/M-021-mobile-target-core/qa/acceptance-map.json`. No test file and no `app/**` file was edited. `white_box_scopes.M-021` is committed in `docs/intel/_gates.json:90-92`.
- **Project shape:** Python slice at `services/agent-orchestrator`; all commands below ran with cwd `services/agent-orchestrator` unless noted. `typecheck: NONE` for this slice.

## 1. Fresh command receipts on `f9aa6aacba4e21fc29d84d0494828a3ab2988c99`

### 1.1 Four target test files (26 passed) — receipt `run_call_03_z1LPPq49h2CPu99d7jqw7448`

`cwd services/agent-orchestrator`:

```
pytest tests/test/test_target_adapter_core.py tests/test/test_target_android.py tests/test/test_target_ios.py tests/test/test_target_mobile_evidence.py -q
```

```
..........................                                               [100%]
26 passed in 3.45s
```

`Results: 26 passed, 26 total — Test suite passed (exit code 0).` (`test_runner` receipt **`run_call_03_z1LPPq49h2CPu99d7jqw7448`**). Per-file counts: `test_target_adapter_core.py` 9, `test_target_android.py` 6, `test_target_ios.py` 5, `test_target_mobile_evidence.py` 6.

### 1.2 Legacy v7-bumped files (27 passed) — receipt `run_call_04_bNjpSQACXOL0Fa4EDazh3656`

`cwd services/agent-orchestrator`:

```
pytest tests/test/test_migration_ladder_projects.py tests/test/test_mcp_policy.py -q
```

```
...........................                                              [100%]
27 passed in 20.90s
```

`Results: 27 passed, 27 total — Test suite passed (exit code 0).` (`test_runner` receipt **`run_call_04_bNjpSQACXOL0Fa4EDazh3656`**).

### 1.3 Per-AC oracle node run (25 ACs, 25 passed) — receipt `run_call_00_MW9sYwgP3MKCPU1e3a8i7622`

All 25 node ids from `qa/acceptance-map.json` in one invocation, `cwd services/agent-orchestrator` (each `file::test_name`):

```
pytest \
  tests/test/test_target_adapter_core.py::test_ac1_snapshot_envelope_same_shape_for_web_android_ios \
  tests/test/test_target_adapter_core.py::test_ac2_typed_errors_invalid_args_stale_ref_ambiguous_target \
  tests/test/test_target_adapter_core.py::test_ac3_snapshot_text_never_contains_raw_xml_html \
  tests/test/test_target_adapter_core.py::test_ac4_v6_to_v7_single_step_creates_all_eight_tables \
  tests/test/test_target_adapter_core.py::test_ac5_web_adapter_wraps_a11y_snapshot_cap_150_no_opt_in \
  tests/test/test_target_adapter_core.py::test_ac6_missing_opt_in_or_tool_is_typed_error_zero_external_calls \
  tests/test/test_target_adapter_core.py::test_ac7_api_router_and_cli_share_semantics_behind_token \
  tests/test/test_target_adapter_core.py::test_ac8_secrets_are_masked_with_placeholders_everywhere \
  tests/test/test_target_android.py::test_ac9_uiautomator_fixture_snapshot_under_5s_capped_at_150_with_refs \
  tests/test/test_target_android.py::test_ac10_strip_diacritics_and_lossy_flag_on_type_action \
  tests/test/test_target_android.py::test_ac11_touch_target_48dp_and_missing_name_checks_are_pure_python \
  tests/test/test_target_android.py::test_ac12_android_act_ref_validation_and_allowlist_argv \
  tests/test/test_target_android.py::test_ac13_missing_opt_in_or_adb_is_typed_error_zero_spawn \
  tests/test/test_target_android.py::test_ac14_android_secrets_are_masked_before_return \
  tests/test/test_target_ios.py::test_ac15_parse_axe_json_pure_python_snapshot_under_cap \
  tests/test/test_target_ios.py::test_ac16_udid_platform_opt_in_and_tool_prechecks_zero_spawn \
  tests/test/test_target_ios.py::test_ac17_touch_target_44pt_check_is_pure_python \
  tests/test/test_target_ios.py::test_ac18_ios_allowlist_argv_and_opt_in_tool_zero_spawn \
  tests/test/test_target_ios.py::test_ac19_ios_secrets_are_masked_with_placeholders \
  tests/test/test_target_mobile_evidence.py::test_ac20_mobile_target_kinds_constant_and_legacy_profiles_unchanged \
  tests/test/test_target_mobile_evidence.py::test_ac21_bundle_verify_sha256_mobile_kinds_and_incomplete_no_pass \
  tests/test/test_target_mobile_evidence.py::test_ac22_ui_contains_missing_verdict_fail_with_exit_zero \
  tests/test/test_target_mobile_evidence.py::test_ac23_secrets_in_log_masked_before_write \
  tests/test/test_target_mobile_evidence.py::test_ac24_role_state_and_app_running_checks \
  tests/test/test_target_mobile_evidence.py::test_ac25_evidence_profile_mobile_vs_web_vs_process_and_non_goals -q
```

```
.........................                                                [100%]
25 passed in 3.67s
```

`Results: 25 passed, 25 total — Test suite passed (exit code 0).` (`test_runner` receipt **`run_call_00_MW9sYwgP3MKCPU1e3a8i7622`**). No `s`/`x`/`f`/`X` markers, zero skipped, zero xfail, zero collection errors.

### 1.4 Broader regression sweep (207 passed, 0 failed) — receipt `run_call_01_04krWc8OxhHrSa90SNZe9207`

Exact-file invocation over every existing test file that exercises a production file touched by the candidate (22 files, 207 tests), `cwd services/agent-orchestrator`:

```
pytest tests/test/test_target_adapter_core.py tests/test/test_target_android.py tests/test/test_target_ios.py tests/test/test_target_mobile_evidence.py tests/test/test_migration_ladder_projects.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py tests/test/test_gap_api_contract_edges.py tests/test/test_f052_campaign_lifecycle.py tests/test/test_f053_verdict_rules.py tests/test/test_f053_frozen_oracle.py tests/test/test_campaign_report.py tests/test/test_campaign_evidence_root_binding.py tests/test_evidence_store.py tests/test/test_storage.py tests/test/test_ext_migration_v4.py tests/test/acceptance/test_f006_sqlite_schema.py tests/test/acceptance/test_f027_migration_rollback.py tests/test/acceptance/test_f027_project_lifecycle.py -q
```

```
........................................................................ [ 34%]
........................................................................ [ 69%]
...............................................................          [100%]
207 passed in 135.26s (0:02:15)
```

`Results: 207 passed, 207 total — Test suite passed (exit code 0).` (`test_runner` receipt **`run_call_01_04krWc8OxhHrSa90SNZe9207`**). Includes all 26 target tests, 27 legacy tests and the 11 `test_settings_registry.py` tests (the previously red v6 pin node is green).

### 1.5 Ruff — exit 0

`cwd services/agent-orchestrator`:

```
python -m ruff check app tests
All checks passed!
```

`Command exited with code 0.`

### 1.6 Layer invariants — exit 0

`cwd` repo root:

```
python scripts/check_layers.py
check_layers: OK — 153 file(s) scanned, imports clean
```

`Command exited with code 0.` (Windows console rendered the em dash as `?`; same text).

### 1.7 IPC schema byte-identical — exit 0

`cwd` repo root on `f9aa6aacb`:

```
git diff --exit-code -- crates/qa-core-py/contracts/ipc.schema.json && echo IPC_SCHEMA_IDENTICAL
IPC_SCHEMA_IDENTICAL
```

`Command exited with code 0.` `V2_KINDS` unchanged (`app/evidence/store.py:125`/`:145` still `("screenshot", "trace", "video", "log")`; rework diff touches only `targets_router.py`, `campaigns/service.py`, `targets/android.py`, `targets/core.py`, `targets/ios.py`).

### 1.8 White-box gate for M-021 — passed

`white_box_scopes.M-021` is committed (`docs/intel/_gates.json:90-92`):

```
pytest services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_target_android.py services/agent-orchestrator/tests/test/test_target_ios.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py
```

`ai-kit gate --module M-021 --scope white_box` (receipt verbatim, run on `f9aa6aacb`; a confirming run at `2026-12-19T06:06:28.118Z` reused the white-box memo and returned the same `pass: 26, fail: 0, skip: 0, todo: 0`):

```json
{
  "gated": true,
  "measured": true,
  "white_box": true,
  "black_box": false,
  "gates": {},
  "gateFindings": [],
  "subjects": 5,
  "results": {
    "white_box": [
      {
        "command": "pytest services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_target_android.py services/agent-orchestrator/tests/test/test_target_ios.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py",
        "ok": true,
        "exit_code": 0,
        "summary": {
          "runner": "pytest",
          "files": null,
          "pass": 26,
          "fail": 0,
          "skip": 0,
          "todo": 0,
          "duration_ms": 4320
        }
      }
    ],
    "black_box": []
  },
  "diagnostics": {
    "white_box": {
      "at": "2026-12-19T06:02:33.625Z",
      "ran": true,
      "pass": true,
      "commands": 1,
      "failed": [],
      "summaries": [
        {
          "command": "pytest services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_target_android.py services/agent-orchestrator/tests/test/test_target_ios.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py",
          "ok": true,
          "exit_code": 0,
          "summary": {
            "runner": "pytest",
            "files": null,
            "pass": 26,
            "fail": 0,
            "skip": 0,
            "todo": 0,
            "duration_ms": 4320
          }
        }
      ],
      "stale_expected_red": []
    }
  }
}
```

## 2. Per-AC results on `f9aa6aacb`

All 25 entries in `qa/acceptance-map.json` are `status: "pass"`, each bound to its oracle and fresh receipts `run_call_00_MW9sYwgP3MKCPU1e3a8i7622` (per-AC node run) / `run_call_03_z1LPPq49h2CPu99d7jqw7448` (full-file run), verified by execution in §1.1 and §1.3.

| AC | Feature | Oracle test | Result | Evidence / vacuity check |
|---|---|---|---|---|
| AC-1 | F-074 | `test_target_adapter_core.py::test_ac1_snapshot_envelope_same_shape_for_web_android_ios` | **pass** | 7-key envelope, `@sid:eN` refs, Android `clickable`/`bounds_px`, iOS `frame` for all three kinds. |
| AC-2 | F-074 | `test_target_adapter_core.py::test_ac2_typed_errors_invalid_args_stale_ref_ambiguous_target` | **pass** | Bare `INVALID_ARGS`, stale/0-match `STALE_REF`, duplicate `root_ref` `AMBIGUOUS_TARGET`, unknown action `INVALID_ARGS`, zero spawn. |
| AC-3 | F-074 | `test_target_adapter_core.py::test_ac3_snapshot_text_never_contains_raw_xml_html` | **pass** | Raw XML/HTML absent after snapshot; iOS markup stripped; Android DOCTYPE/ENTITY rejected. |
| AC-4 | F-074 | `test_target_adapter_core.py::test_ac4_v6_to_v7_single_step_creates_all_eight_tables` | **pass** | `SCHEMA_VERSION == 7`, single step creates all 9 P7 objects, v1..v6 rows unchanged, `CASCADE`; companion `test_ac4_migration_rollback_and_rerun_noop` (`:557`) also green in §1.1. |
| AC-5 | F-074 | `test_target_adapter_core.py::test_ac5_web_adapter_wraps_a11y_snapshot_cap_150_no_opt_in` | **pass** | Mirrors frozen `flatten_snapshot` node-for-node (5 nodes, refs `e1..e5`, parent links), 150 cap, no opt-in, zero rows, web `act` → `INVALID_ARGS`. |
| AC-6 | F-074 | `test_target_adapter_core.py::test_ac6_missing_opt_in_or_tool_is_typed_error_zero_external_calls` | **pass** | `targets.enabled` default false; `TARGET_DISABLED`/`TOOL_UNAVAILABLE`; zero device-tool calls. |
| AC-7 | F-074 | `test_target_adapter_core.py::test_ac7_api_router_and_cli_share_semantics_behind_token` | **pass** | Token gate, CLI/API parity, TM-1 413/401 stream gate, TM-5 project scoping, TM-8 HTTP snapshot→act 200, cross-project act 409 `STALE_REF` zero-spawn, eviction after 131 snapshots (409) with newest 200; BLOCK-3 error bodies carry `code`/`message`/`details` (`:829`, `:843`). |
| AC-8 | F-074 | `test_target_adapter_core.py::test_ac8_secrets_are_masked_with_placeholders_everywhere` | **pass** | API key/password/JWT/DSN/PEM placeholders everywhere; TM-3 at-rest `config_json` read shows placeholders, zero raw literals. |
| AC-9 | F-075 | `test_target_android.py::test_ac9_uiautomator_fixture_snapshot_under_5s_capped_at_150_with_refs` | **pass** | <5 s replay, refs/bounds/clickable, 150 cap; TM-6 case-insensitive `<!doctype`/`<!entity`/`<!ELEMENT`/`<!ATTLIST` rejected. |
| AC-10 | F-075 | `test_target_android.py::test_ac10_strip_diacritics_and_lossy_flag_on_type_action` | **pass** | `Đặt hàng` → `Dat hang` with `lossy: true`; ASCII `lossy: false`; action sends stripped text. |
| AC-11 | F-075 | `test_target_android.py::test_ac11_touch_target_48dp_and_missing_name_checks_are_pure_python` | **pass** | 48dp boundaries at 160/320 dpi, missing-name report, pure Python zero spawn. |
| AC-12 | F-075 | `test_target_android.py::test_ac12_android_act_ref_validation_and_allowlist_argv` | **pass** | Allowlist argv, TM-4 regexes, TM-2 timeout/masked stderr/oversized, TM-7 streaming Popen cap/kill, BLOCK-1 hung-child + stderr-flood closure (`:584-655`). |
| AC-13 | F-075 | `test_target_android.py::test_ac13_missing_opt_in_or_adb_is_typed_error_zero_spawn` | **pass** | `enabled` false/None → `TARGET_DISABLED`; missing adb → `TOOL_UNAVAILABLE`; zero spawn. |
| AC-14 | F-075 | `test_target_android.py::test_ac14_android_secrets_are_masked_before_return` | **pass** | JWT/password/DSN/private key masked to placeholders; action result carries no raw secret. |
| AC-15 | F-076 | `test_target_ios.py::test_ac15_parse_axe_json_pure_python_snapshot_under_cap` | **pass** | Pure Python list/str parse, frames, refs, 150 cap, markup stripped, zero spawn. |
| AC-16 | F-076 | `test_target_ios.py::test_ac16_udid_platform_opt_in_and_tool_prechecks_zero_spawn` | **pass** | Precheck order opt-in → UDID → platform → tool; typed codes; zero spawn. |
| AC-17 | F-076 | `test_target_ios.py::test_ac17_touch_target_44pt_check_is_pure_python` | **pass** | 44pt boundaries at scale 1.0/2.0, pure Python zero spawn. |
| AC-18 | F-076 | `test_target_ios.py::test_ac18_ios_allowlist_argv_and_opt_in_tool_zero_spawn` | **pass** | Allowlist argv, TM-2, TM-4, TM-7 streaming Popen cap/kill, BLOCK-1 hung-child + stderr-flood closure (`:661-734`). |
| AC-19 | F-076 | `test_target_ios.py::test_ac19_ios_secrets_are_masked_with_placeholders` | **pass** | JWT/API key/password/DSN/private key masked; zero raw literals. |
| AC-20 | F-077 | `test_target_mobile_evidence.py::test_ac20_mobile_target_kinds_constant_and_legacy_profiles_unchanged` | **pass** | `MOBILE_TARGET_KINDS`, unchanged `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`, `MACHINE_CHECK_KINDS`; no ladder ≥ 8. |
| AC-21 | F-077 | `test_target_mobile_evidence.py::test_ac21_bundle_verify_sha256_mobile_kinds_and_incomplete_no_pass` | **pass** | Complete mobile bundle passes; missing `ui_tree` and tampered hash → `incomplete`, never `PASS`; BLOCK-2 explicit `run_id` (`:114-131`, `:208`) exercises the fail-closed gate. |
| AC-22 | F-077 | `test_target_mobile_evidence.py::test_ac22_ui_contains_missing_verdict_fail_with_exit_zero` | **pass** | `ui_contains`/`ui_not_contains` failures override `exit_code=0` to `FAIL` with `check_results_json`; passing specs `PASS`. |
| AC-23 | F-077 | `test_target_mobile_evidence.py::test_ac23_secrets_in_log_masked_before_write` | **pass** | Log fixture with JWT/`password=`/Bearer/`api_key=` masked pre-write via `record_masked_text` (`store.py:228`); `assert_clean_text`; manifest `log` entry intact. |
| AC-24 | F-077 | `test_target_mobile_evidence.py::test_ac24_role_state_and_app_running_checks` | **pass** | `role_state` present/enabled/absent and `app_running` pass/fail; no `machine_checks` → `check_results_json` None. |
| AC-25 | F-077 | `test_target_mobile_evidence.py::test_ac25_evidence_profile_mobile_vs_web_vs_process_and_non_goals` | **pass** | `_evidence_profile` mobile/process/web, missing-table safe, no new deps/vision/Appium. |

**Coverage completeness and non-vacuity:**
- 25 ACs mapped to 25 oracle nodes in `qa/acceptance-map.json`; every node executed and passed in §1.3 (25 passed / 25 total).
- The four target files contain 26 tests = 25 AC-bound nodes + 1 companion AC-4 rollback/no-op test (`test_ac4_migration_rollback_and_rerun_noop`); all 26 passed in §1.1.
- Runner summaries show `26 passed, 0 skipped, 0 failed` in §1.1 and `25 passed` in §1.3; gate summary `pass: 26, fail: 0, skip: 0, todo: 0`. No `s`/`x`/`X` markers in any progress line → zero skipped, zero xfail/todo, zero vacuous deselection.
- Every AC has an executable oracle; no AC is uncovered.

## 3. TM-1..TM-8 closure evidence (threat model rev 2 + BLOCK-1 rework)

| TM | Status | Closure evidence (source + executed oracle) |
|---|---|---|
| TM-1 | closed (realized) | `targets_router.py:50-73` Content-Length precheck + 413 before parse; handlers take `Request`, token gate before body read. Executed in `test_ac7`: 2 MiB bodies to `/targets/act`, `/targets/snapshot`, `/targets/profiles` → 413 `payload_too_large`; token-less oversized POST → 401; direct-ASGI receive counter proves `request.stream()` never iterated. |
| TM-2 | closed (realized) | `android.py:224-320`, `ios.py:197-291` single `_CMD_TIMEOUT_SECONDS` deadline, stderr masked/truncated, oversized rejected. Executed in `test_ac12` and `test_ac18`: timeout → typed error; stderr with `password=…` → placeholder only; 5 MiB stdout → typed error before parse. |
| TM-3 | closed (realized) | `store.py:98-106` persists `mask_value(config)`. Executed in `test_ac8`: SQL read of `config_json` shows placeholders and zero raw literals. |
| TM-4 | closed (realized) | `_SERIAL_RE`/`_APP_REF_RE`/`_UDID_RE`/`_SHELL_META` (`android.py`/`ios.py`). Executed in `test_ac12`/`test_ac18`: leading `-`, backslash/tab/NUL, whitespace, `;` metacharacters → `INVALID_ARGS`, zero spawn. |
| TM-5 | closed (realized) | `store.py:63-70` project-scoped profile lookups; `core.py:122-125` `NOT_FOUND`; path-segment validation for `run_id`/`case_id` (`core.py:229-233`, `INVALID_ARGS` on unsafe segment). Executed in `test_ac7`: cross-project snapshot → 404 `NOT_FOUND`, zero rows for other project; profile list excludes foreign profile; zero spawn. |
| TM-6 | closed (realized) | `_XML_DECL_GUARD` with `re.IGNORECASE` (`android.py:27`). Executed in `test_ac9`: lowercase/mixed-case/entity/element/attlist prologs all raise `TargetError(INVALID_ARGS)`. |
| TM-7 | **closed** (BLOCK-1 rework) | `android.py:224-320` and `ios.py:197-291`: `subprocess.Popen(stdout=PIPE, stderr=PIPE, shell=False)` with one daemon reader thread per pipe draining stdout+stderr concurrently under a single `time.monotonic()` deadline from `_CMD_TIMEOUT_SECONDS` (15 s); on deadline expiry or `MAX_TOOL_OUTPUT_BYTES` (1 MiB) overflow the child is terminated/killed (`_kill_child`) and a typed `TARGET_ERROR` raised. Executed: streaming-cap tests (`test_target_android.py:544-582`, `test_target_ios.py:620-658`) plus BLOCK-1 closure tests (`test_target_android.py:584-655`, `test_target_ios.py:661-734`): `_CMD_TIMEOUT_SECONDS` shortened, hung stdout child killed with typed `TARGET_ERROR` in `< 2.0 s`, child `terminated or killed`, stderr flood stopped at `cap + chunk_size`, parser never called. All green in §1.1/§1.3. |
| TM-8 | **closed** | `targets_router.py:76-85` one shared `OrderedDict` on `app.state.target_snapshots`; `core.py:17-18,66,178-195` caps at `MAX_SNAPSHOT_REGISTRY = 128` with oldest eviction and binds each entry to `project_id`. Executed: `test_ac7` HTTP `POST /targets/snapshot` → `POST /targets/act` 200; cross-project act 409 `STALE_REF` zero additional spawn; after 130 more snapshots the first id → 409 `STALE_REF` (evicted) while the newest → 200. Green in §1.3. |

## 4. Files / write-scope statement

- Production source (`services/agent-orchestrator/app/**`, `crates/**`, `apps/**`) modified by this seat: **none**.
- Test files modified by this seat: **none**.
- Files written: `docs/modules/M-021-mobile-target-core/qa/07-qa-report-w2.md`, `docs/modules/M-021-mobile-target-core/qa/acceptance-map.json`.
- Gate bookkeeping: `white_box_scopes.M-021` committed in `docs/intel/_gates.json:90-92`; gate re-run on `f9aa6aacb` passed (§1.8).

## 5. Code-reviewer BLOCK closure on `f9aa6aacb`

| Block | Finding | Fix (source) | Executed closure evidence |
|---|---|---|---|
| BLOCK-1 | `STREAMING_TIMEOUT_DEADLOCK` — sequential `_read_bounded` blocked without a deadline; stderr not drained concurrently | `app/targets/android.py:224-320` and `app/targets/ios.py:197-291`: two daemon reader threads (stdout + stderr) under one monotonic `_CMD_TIMEOUT_SECONDS` deadline; kill on expiry/overflow → typed `TARGET_ERROR` | `test_ac12` (`test_target_android.py:584-655`) and `test_ac18` (`test_target_ios.py:661-734`): hung stdout child killed with typed error in `< 2.0 s`; stderr flood stopped at cap; all green §1.1/§1.3. |
| BLOCK-2 | `PASS_GATE_RUN_ID_INFERENCE` — PASS gate inferred `run_id` from `evidence_dir` | `app/campaigns/service.py:371-372` reverted: missing `run_id` → `UNKNOWN` fail-closed (`SEC-M13-02`); `target_bindings` catch narrowed to `OperationalError` (`service.py:455-458`); `core.py:229-233` validates `run_id`/`case_id` path segments → `INVALID_ARGS` | `test_target_mobile_evidence.py` `_record` passes explicit `run_id=RUN_ID` (`:114-131`, tampered `:208`); AC-21 green in §1.1/§1.3; sweep 207 passed §1.4. |
| BLOCK-3 | `ERROR_BODY_MISSING_DETAILS` — error body lacked details | `app/api/targets_router.py:31-38` `_error` returns `{"detail":{"code","message","details"}}` | `test_ac7` asserts `{"code","message","details"}` on bare-ref `INVALID_ARGS` (422) at `test_target_adapter_core.py:829` and unknown `STALE_REF` (409) at `:843`; green §1.1/§1.3. |

All three blocks are closed on `f9aa6aacb`; earlier `LEGACY_TEST_V7_REGRESSION` remains closed (`test_settings_registry.py:465-468` pinned `previous = 5`; included in the green 207-test sweep, §1.4).

## 6. Assumptions and notes

- `assumption:` The regression sweep is the exact-file set covering all production files changed by the candidate (22 files, 207 tests) per the runtime test-scope note, not an unscoped directory pytest; owner (orchestrator) can widen it if a full-tree sweep is intended.
- `note:` Security review `security/06-security-review.md` left two Low advisories open for `backend-developer` outside this battery: SEC-R-1 (TM-7 timeout residual on TB-3 — now addressed by the BLOCK-1 deadline rework, to be re-confirmed by security-auditor) and SEC-R-2 (optional `project_id` on `act` skips project binding; same per-launch bearer token = same local user, scoping integrity only). Neither is an acceptance-criterion failure in this report.
- `note:` `docs/modules/M-021-mobile-target-core/qa/acceptance-map.json` rewritten by this seat with fresh receipts (`run_call_00_MW9sYwgP3MKCPU1e3a8i7622` per-AC, `run_call_03_z1LppQ49h2CPu99d7jqw7448` full-file) and revision `f9aa6aacba4e21fc29d84d0494828a3ab2988c99`; all 25 ACs `pass`.
- `note:` `git status --porcelain -- services/agent-orchestrator` was empty while all receipts were taken on `f9aa6aacb`; at write time only the two QA wave-2 files are modified by this seat.
