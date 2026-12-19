---
stage: engineering-qa-engineer-wave-2
status: complete
verdict: Changes-requested
confidence: high
module: M-021
module-name: Mobile & Target Core
features: [F-074, F-075, F-076, F-077]
revision: ca1f6998a9e1f6343187fa63d893f011882dd31e
report-version: 2
generated: 2026-12-19
triage: docs/intel/_intake/TRI-1797653693480-59ae.json
---

# M-021 Mobile & Target Core — QA wave 2 report (validation, wave P7.2)

- **Stage:** `engineering-qa-engineer-wave-2`
- **Verdict:** **Changes-requested** — all 25 M-021 acceptance oracles (AC-1..AC-25), the four target test files (26 passed), the two v7-bumped legacy files (27 passed), ruff, check_layers, `ipc.schema.json` byte-identity and the fresh M-021 white-box gate are **green** on `ca1f6998a9e1f6343187fa63d893f011882dd31e`; **one legacy test outside M-021's own oracle files is red in the broader regression sweep and is caused by this change** (`test_settings_registry.py:465-468`, v6-pin broken by the `SCHEMA_VERSION` 6→7 bump). Per the work order ("if it is caused by this change, report as a defect for the developer") this blocks a `Pass`.
- **Triage record (cited verbatim):** `docs/intel/_intake/TRI-1797653693480-59ae.json` — `change_type: implementation`, `target_module: M-021`, `change_class: C3`, `full_pipeline`.
- **Validation revision:** `ca1f6998a9e1f6343187fa63d893f011882dd31e` ("chore(candidate): M-021 validation candidate", HEAD at dispatch).
- **Clean-tree check:** `git status --porcelain -- services/agent-orchestrator` → **empty** (exit 0) at dispatch and after all reads/runs. `git status --porcelain -- docs/modules/M-021-mobile-target-core/qa/` → **empty** before this report and `acceptance-map.json` were written. The only dirty paths are engine bookkeeping (`docs/intel/*` intake/outcome files and `docs/modules/M-021-mobile-target-core/_state.md`), outside product source/tests.
- **Production source modified by this seat:** **none**. Files written by this seat: `docs/modules/M-021-mobile-target-core/qa/07-qa-report-w2.md`, `docs/modules/M-021-mobile-target-core/qa/acceptance-map.json`, and the sanctioned gate declaration `ai-kit-gate --declare white_box ... --module M-021` (appends `white_box_scopes.M-021` to `docs/intel/_gates.json`, required by battery item 8). No test file and no `app/**` file was edited.
- **Project shape:** Python slice at `services/agent-orchestrator`; all commands below ran with cwd `services/agent-orchestrator` unless noted. `typecheck: NONE` for this slice.

## 1. Fresh command receipts on `ca1f6998a9e1f6343187fa63d893f011882dd31e`

### 1.1 Four target test files (26 passed) — receipt `run_call_00_QThBkls1DOc1OThq89Qm2042`

`cwd services/agent-orchestrator`:

```
pytest tests/test/test_target_adapter_core.py tests/test/test_target_android.py tests/test/test_target_ios.py tests/test/test_target_mobile_evidence.py -q
```

```
..........................                                               [100%]
26 passed in 3.45s
```

`Results: 26 passed, 26 total — Test suite passed (exit code 0).` (`test_runner` receipt **`run_call_00_QThBkls1DOc1OThq89Qm2042`**). Per-file counts: `test_target_adapter_core.py` 9, `test_target_android.py` 6, `test_target_ios.py` 5, `test_target_mobile_evidence.py` 6.

### 1.2 Legacy v7-bumped files (27 passed) — receipt `run_call_00_9jhcMH5O7j2LRBEB9eQi6576`

`cwd services/agent-orchestrator`:

```
pytest tests/test/test_migration_ladder_projects.py tests/test/test_mcp_policy.py -q
```

```
...........................                                              [100%]
27 passed in 24.51s
```

`Results: 27 passed, 27 total — Test suite passed (exit code 0).` (`test_runner` receipt **`run_call_00_9jhcMH5O7j2LRBEB9eQi6576`**). Confirmed the candidate diff only bumps the pinned version: `test_mcp_policy.py:107` `SCHEMA_VERSION == 7`, `test_migration_ladder_projects.py:65/75/80` reach v7.

### 1.3 Per-AC oracle node run (25 ACs, 25 passed) — receipt `run_call_02_2SGa2kzpPcZq2pgS9tKG2253`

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
25 passed in 3.66s
```

`Results: 25 passed, 25 total — Test suite passed (exit code 0).` (`test_runner` receipt **`run_call_02_2SGa2kzpPcZq2pgS9tKG2253`**). No `s`/`x`/`f`/`X` markers, zero skipped, zero xfail, zero collection errors.

### 1.4 Broader regression sweep (206 passed, **1 failed**) — receipt `run_call_01_jpKkDq60znLUYdOMltMo7497`

Per the runtime test-scope note the sweep was run as an exact-file invocation over every existing test file that exercises a production file touched by `ca1f6998a` (22 files, 207 tests), `cwd services/agent-orchestrator`:

```
pytest tests/test/test_target_adapter_core.py tests/test/test_target_android.py tests/test/test_target_ios.py tests/test/test_target_mobile_evidence.py tests/test/test_migration_ladder_projects.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_api.py tests/test/test_gap_api_contract_edges.py tests/test/test_f052_campaign_lifecycle.py tests/test/test_f053_verdict_rules.py tests/test/test_f053_frozen_oracle.py tests/test/test_campaign_report.py tests/test/test_campaign_evidence_root_binding.py tests/test_evidence_store.py tests/test/test_storage.py tests/test/test_ext_migration_v4.py tests/test/acceptance/test_f006_sqlite_schema.py tests/test/acceptance/test_f027_migration_rollback.py tests/test/acceptance/test_f027_project_lifecycle.py -q
```

```
........................................................................ [ 34%]
.....F.................................................................. [ 69%]
...............................................................          [100%]
=================================== FAILURES ===================================
_____ test_schema_v6_is_one_additive_step_with_the_documented_table_shape _____

    def test_schema_v6_is_one_additive_step_with_the_documented_table_shape():
        migrations = _module("app.storage.migrations")
        head = migrations.SCHEMA_VERSION
        conn = _conn()
        try:
            assert _migrate_to(conn, head - 1) == head - 1
            _seed_project(conn, "P-legacy", "d:/ws/legacy")
            before = _schema_objects(conn)
>           assert "app_settings" not in before, "the pre-step database must not have the table"
E           AssertionError: the pre-step database must not have the table

tests\test\test_settings_registry.py:468: AssertionError
=========================== short test summary info ============================
FAILED tests/test/test_settings_registry.py::test_schema_v6_is_one_additive_step_with_the_documented_table_shape
1 failed, 206 passed in 136.67s (0:02:16)
```

`Results: 206 passed, 1 failed, 207 total — Test suite failed (exit code 1).` (`test_runner` receipt **`run_call_01_jpKkDq60znLUYdOMltMo7497`**). Isolated re-run of the single failing node (receipt **`run_call_01_GmX51qGKpbBaeZJGRKcY7929`**): `1 failed in 0.61s`, same `AssertionError` at `tests\test\test_settings_registry.py:468`.

**Classification: caused by this change — defect for the developer (see §5).** It is not pre-existing relative to the change under review: at `ca1f6998a~1` `SCHEMA_VERSION = 6` (`git show ca1f6998a~1:services/agent-orchestrator/app/storage/migrations.py` → `SCHEMA_VERSION = 6`), so `head - 1 == 5` and `app_settings` did not yet exist (v6 creates it); `ca1f6998a` bumps `SCHEMA_VERSION = 7` (`app/storage/migrations.py:36`) and does **not** touch `test_settings_registry.py` (`git diff ca1f6998a~1 ca1f6998a --stat -- .../test_settings_registry.py` empty), so `head - 1 == 6` and the pre-step database now already carries `app_settings`. The test is part of M-015's white-box gate scope (`docs/intel/_gates.json:51` `white_box_scopes.M-015` lists `test_settings_registry.py`), so the v7 bump also turns that gate red unless the pin is updated alongside the two legacy files already bumped in §1.2.

`note:` The sweep is the 22-file exact-file set covering every changed production module — not a directory run — per the runtime note ("run the exact affected test file(s)"). Since the sweep is already deterministically red on a change-caused failure, no whole-tree run was attempted.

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

### 1.7 IPC schema byte-identical + `V2_KINDS` unchanged — exit 0

`cwd` repo root:

```
git diff --exit-code -- crates/qa-core-py/contracts/ipc.schema.json && echo IPC_SCHEMA_IDENTICAL
IPC_SCHEMA_IDENTICAL
```

`Command exited with code 0.` `V2_KINDS` is untouched: `app/evidence/store.py:125` and `:145` are still `("screenshot", "trace", "video", "log")`; `git diff ca1f6998a~1 ca1f6998a -U0 -- services/agent-orchestrator/app/evidence/store.py` shows only additions — `MOBILE_TARGET_KINDS` (`:154`), `record_masked_text` (`:228-252`), and a dict-manifest `{"entries": ...}` unwrap in manifest readers (`:293-296`, `:361-362`, `:391-392`) — with no deletion or change to `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`.

### 1.8 White-box gate for M-021 — declared and passed

`docs/intel/_gates.json` had `white_box_scopes.M-026` but no `M-021` entry. Declared through the sanctioned gate tool:

```
ai-kit gate --declare white_box "pytest services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_target_android.py services/agent-orchestrator/tests/test/test_target_ios.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py" --module M-021
```

```json
{
  "declared": "white_box",
  "commands": [
    "pytest services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_target_android.py services/agent-orchestrator/tests/test/test_target_ios.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py"
  ],
  "entity_scope": "M-021",
  "added": [
    "pytest services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_target_android.py services/agent-orchestrator/tests/test/test_target_ios.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py"
  ],
  "replaced_invalid": false,
  "path": "docs/intel/_gates.json"
}
```

Then `ai-kit gate --module M-021 --scope white_box` (receipt verbatim):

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
          "duration_ms": 3733
        }
      }
    ],
    "black_box": []
  },
  "diagnostics": {
    "white_box": {
      "at": "2026-12-19T05:33:39.280Z",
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
            "duration_ms": 3733
          }
        }
      ],
      "stale_expected_red": []
    }
  }
}
```

## 2. Per-AC results on `ca1f6998a`

All 25 entries in `qa/acceptance-map.json` are `status: "pass"`, each bound to its oracle and fresh receipt `run_call_02_2SGa2kzpPcZq2pgS9tKG2253` (full-file receipt `run_call_00_QThBkls1DOc1OThq89Qm2042`), verified by execution in §1.1 and §1.3.

| AC | Feature | Oracle test | Result | Evidence / vacuity check |
|---|---|---|---|---|
| AC-1 | F-074 | `test_target_adapter_core.py::test_ac1_snapshot_envelope_same_shape_for_web_android_ios` | **pass** | 7-key envelope, `@sid:eN` refs, Android `clickable`/`bounds_px`, iOS `frame` for all three kinds. |
| AC-2 | F-074 | `test_target_adapter_core.py::test_ac2_typed_errors_invalid_args_stale_ref_ambiguous_target` | **pass** | Bare `INVALID_ARGS`, stale/0-match `STALE_REF`, duplicate `root_ref` `AMBIGUOUS_TARGET`, unknown action `INVALID_ARGS`, zero spawn. |
| AC-3 | F-074 | `test_target_adapter_core.py::test_ac3_snapshot_text_never_contains_raw_xml_html` | **pass** | Raw XML/HTML absent after snapshot; iOS markup stripped; Android DOCTYPE/ENTITY rejected. |
| AC-4 | F-074 | `test_target_adapter_core.py::test_ac4_v6_to_v7_single_step_creates_all_eight_tables` | **pass** | `SCHEMA_VERSION == 7`, single step creates all 9 P7 objects, v1..v6 rows unchanged, `CASCADE`; companion `test_ac4_migration_rollback_and_rerun_noop` (`:557`) also green in §1.1. |
| AC-5 | F-074 | `test_target_adapter_core.py::test_ac5_web_adapter_wraps_a11y_snapshot_cap_150_no_opt_in` | **pass** | Mirrors frozen `flatten_snapshot` node-for-node (5 nodes, refs `e1..e5`, parent links), 150 cap, no opt-in, zero rows, web `act` → `INVALID_ARGS`. |
| AC-6 | F-074 | `test_target_adapter_core.py::test_ac6_missing_opt_in_or_tool_is_typed_error_zero_external_calls` | **pass** | `targets.enabled` default false; `TARGET_DISABLED`/`TOOL_UNAVAILABLE`; zero device-tool calls. |
| AC-7 | F-074 | `test_target_adapter_core.py::test_ac7_api_router_and_cli_share_semantics_behind_token` | **pass** | Token gate, CLI/API parity, TM-1 413/401 stream gate, TM-5 project scoping, TM-8 HTTP snapshot→act 200, cross-project act 409 `STALE_REF` zero-spawn, eviction after 131 snapshots (409) with newest 200. |
| AC-8 | F-074 | `test_target_adapter_core.py::test_ac8_secrets_are_masked_with_placeholders_everywhere` | **pass** | API key/password/JWT/DSN/PEM placeholders everywhere; TM-3 at-rest `config_json` read shows placeholders, zero raw literals. |
| AC-9 | F-075 | `test_target_android.py::test_ac9_uiautomator_fixture_snapshot_under_5s_capped_at_150_with_refs` | **pass** | <5 s replay, refs/bounds/clickable, 150 cap; TM-6 case-insensitive `<!doctype`/`<!entity`/`<!ELEMENT`/`<!ATTLIST` rejected. |
| AC-10 | F-075 | `test_target_android.py::test_ac10_strip_diacritics_and_lossy_flag_on_type_action` | **pass** | `Đặt hàng` → `Dat hang` with `lossy: true`; ASCII `lossy: false`; action sends stripped text. |
| AC-11 | F-075 | `test_target_android.py::test_ac11_touch_target_48dp_and_missing_name_checks_are_pure_python` | **pass** | 48dp boundaries at 160/320 dpi, missing-name report, pure Python zero spawn. |
| AC-12 | F-075 | `test_target_android.py::test_ac12_android_act_ref_validation_and_allowlist_argv` | **pass** | Allowlist argv, TM-4 regexes, TM-2 timeout/masked stderr/oversized, TM-7 streaming Popen cap/kill (`:544-582`). |
| AC-13 | F-075 | `test_target_android.py::test_ac13_missing_opt_in_or_adb_is_typed_error_zero_spawn` | **pass** | `enabled` false/None → `TARGET_DISABLED`; missing adb → `TOOL_UNAVAILABLE`; zero spawn. |
| AC-14 | F-075 | `test_target_android.py::test_ac14_android_secrets_are_masked_before_return` | **pass** | JWT/password/DSN/private key masked to placeholders; action result carries no raw secret. |
| AC-15 | F-076 | `test_target_ios.py::test_ac15_parse_axe_json_pure_python_snapshot_under_cap` | **pass** | Pure Python list/str parse, frames, refs, 150 cap, markup stripped, zero spawn. |
| AC-16 | F-076 | `test_target_ios.py::test_ac16_udid_platform_opt_in_and_tool_prechecks_zero_spawn` | **pass** | Precheck order opt-in → UDID → platform → tool; typed codes; zero spawn. |
| AC-17 | F-076 | `test_target_ios.py::test_ac17_touch_target_44pt_check_is_pure_python` | **pass** | 44pt boundaries at scale 1.0/2.0, pure Python zero spawn. |
| AC-18 | F-076 | `test_target_ios.py::test_ac18_ios_allowlist_argv_and_opt_in_tool_zero_spawn` | **pass** | Allowlist argv, TM-2, TM-4, TM-7 streaming Popen cap/kill (`:620-658`). |
| AC-19 | F-076 | `test_target_ios.py::test_ac19_ios_secrets_are_masked_with_placeholders` | **pass** | JWT/API key/password/DSN/private key masked; zero raw literals. |
| AC-20 | F-077 | `test_target_mobile_evidence.py::test_ac20_mobile_target_kinds_constant_and_legacy_profiles_unchanged` | **pass** | `MOBILE_TARGET_KINDS`, unchanged `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`, `MACHINE_CHECK_KINDS`; no ladder ≥ 8. |
| AC-21 | F-077 | `test_target_mobile_evidence.py::test_ac21_bundle_verify_sha256_mobile_kinds_and_incomplete_no_pass` | **pass** | Complete mobile bundle passes; missing `ui_tree` and tampered hash → `incomplete`, never `PASS`. |
| AC-22 | F-077 | `test_target_mobile_evidence.py::test_ac22_ui_contains_missing_verdict_fail_with_exit_zero` | **pass** | `ui_contains`/`ui_not_contains` failures override `exit_code=0` to `FAIL` with `check_results_json`; passing specs `PASS`. |
| AC-23 | F-077 | `test_target_mobile_evidence.py::test_ac23_secrets_in_log_masked_before_write` | **pass** | Log fixture with JWT/`password=`/Bearer/`api_key=` masked pre-write via `record_masked_text` (`store.py:228`); `assert_clean_text`; manifest `log` entry intact. |
| AC-24 | F-077 | `test_target_mobile_evidence.py::test_ac24_role_state_and_app_running_checks` | **pass** | `role_state` present/enabled/absent and `app_running` pass/fail; no `machine_checks` → `check_results_json` None. |
| AC-25 | F-077 | `test_target_mobile_evidence.py::test_ac25_evidence_profile_mobile_vs_web_vs_process_and_non_goals` | **pass** | `_evidence_profile` mobile/process/web, missing-table safe, no new deps/vision/Appium. |

**Coverage completeness and non-vacuity:**
- 25 ACs mapped to 25 oracle nodes in `qa/acceptance-map.json`; every node executed and passed in §1.3 (25 passed / 25 total).
- The four target files contain 26 tests = 25 AC-bound nodes + 1 companion AC-4 rollback/no-op test (`test_ac4_migration_rollback_and_rerun_noop`); all 26 passed in §1.1.
- Runner summary shows `26 passed, 0 skipped, 0 failed` in §1.1 and `25 passed` in §1.3; gate summary `pass: 26, fail: 0, skip: 0, todo: 0`. No `s`/`x`/`X` markers in any progress line → zero skipped, zero xfail/todo, zero vacuous deselection.
- Every AC has an executable oracle; no AC is uncovered.

## 3. TM-1..TM-8 closure evidence (threat model rev 2)

| TM | Status | Closure evidence (source + executed oracle) |
|---|---|---|
| TM-1 | closed (realized) | `targets_router.py:50-73` `_read_json` Content-Length precheck + 413 before parse; handlers take `Request`, token gate before body read. Executed in `test_ac7`: 2 MiB bodies to `/targets/act`, `/targets/snapshot`, `/targets/profiles` → 413 `payload_too_large`; token-less oversized POST → 401; direct-ASGI receive counter proves `request.stream()` never iterated (`test_target_adapter_core.py:841-856,1002-1030`). |
| TM-2 | closed (realized) | `android.py:214-255`, `ios.py:187-239` timeout 15 s, stderr masked/truncated, oversized rejected. Executed in `test_ac12` (`test_target_android.py:484-542`) and `test_ac18` (`test_target_ios.py:547-618`): timeout → typed error; stderr with `password=…` → placeholder only; 5 MiB stdout → typed error before parse. |
| TM-3 | closed (realized) | `store.py:98-106` persists `mask_value(config)`. Executed in `test_ac8` (`test_target_adapter_core.py:1180`): SQL read of `config_json` shows placeholders and zero raw literals. |
| TM-4 | closed (realized) | `_SERIAL_RE`/`_APP_REF_RE`/`_UDID_RE`/`_SHELL_META` (`android.py:22-29,61-64`; `ios.py:22-28`). Executed in `test_ac12`/`test_ac18`: leading `-`, backslash/tab/NUL, whitespace, `;` metacharacters → `INVALID_ARGS`, zero spawn. |
| TM-5 | closed (realized) | `store.py:63-70` project-scoped profile lookups; `core.py:122-125` `NOT_FOUND`. Executed in `test_ac7`: cross-project snapshot → 404 `NOT_FOUND`, zero rows for other project; profile list excludes foreign profile; zero spawn (`test_target_adapter_core.py:858-886`). |
| TM-6 | closed (realized) | `_XML_DECL_GUARD` with `re.IGNORECASE` (`android.py:27`). Executed in `test_ac9`: lowercase/mixed-case/entity/element/attlist prologs all raise `TargetError(INVALID_ARGS)` (`test_target_android.py:174` region). |
| TM-7 | **closed** (was open, must-fix) | Source: `android.py:183-255` and `ios.py:166-239` now spawn via `subprocess.Popen(stdout=PIPE, stderr=PIPE, shell=False)` with incremental `_read_bounded` and `_kill_child` at cap (`MAX_TOOL_OUTPUT_BYTES = 1024 * 1024`); `subprocess.run` is only a fallback for non-streaming test doubles. Executed: `test_ac12` (`test_target_android.py:544-582`) and `test_ac18` (`test_target_ios.py:620-658`) make `subprocess.run`/`check_output` raise if called, feed a fake `Popen` >4× cap in 64 KiB chunks, assert `TARGET_ERROR`, child `terminated or killed`, `total_read <= cap + chunk_size`, and parser never called. All green in §1.1/§1.3. |
| TM-8 | **closed** (was open, must-fix) | Source: `targets_router.py:76-85` keeps one shared `OrderedDict` on `app.state.target_snapshots`; `core.py:17-18,66,178-195` caps it at `MAX_SNAPSHOT_REGISTRY = 128` with oldest eviction and binds each entry to `project_id`. Executed: `test_ac7` (`test_target_adapter_core.py:889-998`) enables targets, does HTTP `POST /targets/snapshot` → `POST /targets/act` → 200 with device call; cross-project act → 409 `STALE_REF` with zero additional spawn; after 130 more snapshots the first id → 409 `STALE_REF` (evicted) while the newest → 200. Green in §1.3. |

## 4. Files / write-scope statement

- Production source (`services/agent-orchestrator/app/**`, `crates/**`, `apps/**`) modified by this seat: **none**.
- Test files modified by this seat: **none**.
- Files written: `docs/modules/M-021-mobile-target-core/qa/07-qa-report-w2.md`, `docs/modules/M-021-mobile-target-core/qa/acceptance-map.json`.
- Gate bookkeeping written via the sanctioned tool (battery item 8): `docs/intel/_gates.json` gained `white_box_scopes.M-021` (one bounded pytest command over the four target files). Orchestrator should commit this entry so other machines gate the same commands.

## 5. Defect / blocker (causes `Changes-requested`)

**LEGACY_TEST_V7_REGRESSION** — `services/agent-orchestrator/tests/test/test_settings_registry.py:465-468` (`test_schema_v6_is_one_additive_step_with_the_documented_table_shape`)

- **Observed (fresh, `cwd services/agent-orchestrator`):**
  `pytest tests/test/test_settings_registry.py::test_schema_v6_is_one_additive_step_with_the_documented_table_shape -q`
  → `1 failed in 0.61s`, receipt `run_call_01_GmX51qGKpbBaeZJGRKcY7929`.
  `tests\test\test_settings_registry.py:468: AssertionError: the pre-step database must not have the table` — `assert 'app_settings' not in before`.
- **Root cause:** the test derives its pre-step target from `head - 1` (`:465` `assert _migrate_to(conn, head - 1) == head - 1`). At `ca1f6998a~1` `SCHEMA_VERSION = 6`, so `head - 1 = 5` (pre-v6, no `app_settings`) and the test passed. `ca1f6998a` bumps `SCHEMA_VERSION = 7` at `services/agent-orchestrator/app/storage/migrations.py:36`, so `head - 1 = 6` and `app_settings` (created by v6) already exists; the assertion fails. The test file is byte-identical between `ca1f6998a~1` and `ca1f6998a` (not in the candidate diff), i.e. the migration bump made a previously-green legacy test red without the matching legacy bump. This is the same legacy v6-pin class that WO-F074 already updated in `test_migration_ladder_projects.py` and `test_mcp_policy.py` (§1.2) but missed here. `test_settings_registry.py` is in M-015's white-box scope (`docs/intel/_gates.json:51`), so M-015's gate is red on this revision as well.
- **Expected / actual:** expected pre-step schema at the last version before v6 (explicitly pinned `previous = 5`), actual target computed as `SCHEMA_VERSION - 1 = 6`. Production behaviour is not at fault — only the test's relative version pin.
- **Suggested fix (test-only, no production change):** pin the v6 step's predecessor explicitly (`previous = 5`, as `test_ext_migration_v4.py:67-69` already does with `previous = 4`) or assert against the concrete v6 target instead of `head - 1`. Owner: backend-developer (WO-F074 legacy bump follow-up). No M-021 oracle assertion is to be weakened.
- **Impact:** broader regression sweep is red (§1.4) and M-015's white-box gate command includes this file. All M-021 AC oracles, target files, legacy files, ruff, check_layers, IPC schema and the M-021 white-box gate are green.

## 6. Assumptions and notes

- `assumption:` The regression sweep was scoped to the exact-file set covering all production files changed by `ca1f6998a` (22 files, 207 tests) per the runtime test-scope note, not an unscoped directory pytest; owner (orchestrator) can widen it if a full-tree sweep is intended.
- `note:` The candidate commit contains only M-021 product changes plus `test_migration_ladder_projects.py`/`test_mcp_policy.py` legacy bumps and SDLC docs; `git status --porcelain -- services/agent-orchestrator` was empty while all receipts were taken.
- `note:` `docs/intel/_gates.json` modified by the sanctioned `ai-kit-gate --declare` call (required by battery item 8); `docs/modules/M-021-mobile-target-core/qa/acceptance-map.json` was rewritten by this seat with fresh receipts and all 25 ACs `pass`.
- `note:` Existing w1 `deferred:` items (legacy v6 pins in `test_migration_ladder_projects.py`/`test_mcp_policy.py`) are now closed by the candidate; the new legacy pin in `test_settings_registry.py` is the blocker above.
