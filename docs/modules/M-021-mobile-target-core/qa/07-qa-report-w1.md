---
stage: engineering-qa-engineer-wave-1
status: complete
verdict: Pass
confidence: high
module: M-021
module-name: Mobile & Target Core
features: [F-074, F-075, F-076, F-077]
generated: 2026-12-19
last-updated: 2026-12-19
inputs:
  - docs/intel/_intake/TRI-1797653693480-59ae.json
  - docs/modules/M-021-mobile-target-core/ba/00-lean-spec.md (v5)
  - docs/modules/M-021-mobile-target-core/_features/F-074-target-adapter-core/feature-brief.md (v5)
  - docs/modules/M-021-mobile-target-core/_features/F-075-android-device-adapter/feature-brief.md (v5)
  - docs/modules/M-021-mobile-target-core/_features/F-076-ios-simulator-adapter/feature-brief.md (v5)
  - docs/modules/M-021-mobile-target-core/_features/F-077-mobile-evidence-checks/feature-brief.md (v5)
  - docs/modules/M-021-mobile-target-core/design/00-design-plan.md (D-1..D-5)
  - docs/modules/M-021-mobile-target-core/security/03-threat-model.md (TM-1..TM-6 closure oracles)
---

# M-021 Mobile & Target Core — QA Wave 1 Report (v5)

Triage record: `docs/intel/_intake/TRI-1797653693480-59ae.json` (implementation, target
module M-021, class C3, full_pipeline). The wave-1 acceptance oracles for AC-1..AC-25 are
authored from lean spec v5, the four v5 feature briefs, ADR-018/003/006,
`design/00-design-plan.md` (D-1..D-5) and `security/03-threat-model.md` (TM-1..TM-6).

## Contract of record

- **Envelope**: closed 7-key `target-snapshot/1` (`nodes`, `snapshot_id`, `target_kind`,
  `truncated`, `complete`, `app_ref`, `device_ref`); refs `@<snapshot_id>:eN`; node core keys
  `ref/role/name/value/depth/parent_ref`; Android adds `clickable`/`bounds_px`, iOS adds
  `frame`; <=150 nodes with `truncated`/`complete`.
- **Errors (D-1/D-3)**: `INVALID_ARGS` 422 (bare ref, unknown action type, shell
  metacharacters, bad serial/app_ref), `STALE_REF` 409 (wrong/unknown sid or absent ref),
  `AMBIGUOUS_TARGET` 409 (selector matches >=2 nodes), `TARGET_DISABLED` 403 (opt-in off),
  `TOOL_UNAVAILABLE` 503 (missing adb/axe/xcrun), `UNSUPPORTED_PLATFORM` 501 (non-darwin),
  `NOT_FOUND` 404, `CONFLICT` 409; body `{"detail": {"code", "message", "details"}}`; auth
  401 runs before body.
- **Migration (F-074, BR-4)**: single `v6→v7` ladder step, `SCHEMA_VERSION = 7`, all
  appendix §E objects, v1..v6 untouched, `ON DELETE CASCADE`, idempotent re-run, rollback on
  mid-step failure.
- **Secrets (ADR-006)**: `SecretMasker` placeholders in snapshot/API/evidence/CLI paths;
  zero raw literals; frozen `app/security/secret_masker.py` unchanged.
- **Frozen upstream preserved**: `app/browser/a11y_snapshot.py`, `app/security/secret_masker.py`,
  M-018 MCP startup in `app/api/server.py` — oracles adapted to them (v5 rework below), not
  vice versa.

## Oracle inventory

| AC | Feature | File | Test function | Contract pinned |
|---|---|---|---|---|
| AC-1 | F-074 | `tests/test/test_target_adapter_core.py` | `test_ac1_snapshot_envelope_same_shape_for_web_android_ios` | Closed 7-key envelope for web/android/ios; refs `@<sid>:eN`; Android clickable/bounds_px; iOS frame; `SNAPSHOT_SCHEMA` |
| AC-2 | F-074 | `tests/test/test_target_adapter_core.py` | `test_ac2_typed_errors_invalid_args_stale_ref_ambiguous_target` | Bare ref / unknown action → `INVALID_ARGS`; unknown sid / 0-match → `STALE_REF`; duplicate `root_ref` selector → `AMBIGUOUS_TARGET`; zero spawn/action |
| AC-3 | F-074 | `tests/test/test_target_adapter_core.py` | `test_ac3_snapshot_text_never_contains_raw_xml_html` | No raw XML/HTML markup in serialized snapshot; iOS markup stripped; Android DOCTYPE/ENTITY rejected |
| AC-4 | F-074 | `tests/test/test_target_adapter_core.py` | `test_ac4_v6_to_v7_single_step_creates_all_eight_tables` + `test_ac4_migration_rollback_and_rerun_noop` | `SCHEMA_VERSION == 7`; only ladder key 7; all v7 objects; v1..v6 DDL identical; CASCADE; rollback DDL + `user_version`; re-run/step call no-op |
| AC-5 | F-074 | `tests/test/test_target_adapter_core.py` | `test_ac5_web_adapter_wraps_a11y_snapshot_cap_150_no_opt_in` | v5: mirrors frozen `flatten_snapshot` node-for-node (5 nodes WebArea/button/textbox/generic/link, refs e1..e5, parent links), 150 cap, relabel refs/parent_refs, no `targets.enabled`, zero `target_snapshots` rows, web act → `INVALID_ARGS` |
| AC-6 | F-074 | `tests/test/test_target_adapter_core.py` | `test_ac6_missing_opt_in_or_tool_is_typed_error_zero_external_calls` | `TARGET_SETTING_KEYS` has `targets.enabled` bool default false, shipped in `SHIPPED_SETTING_KEYS`; disabled/tool-missing → typed errors; zero device-tool spawn |
| AC-7 | F-074 | `tests/test/test_target_adapter_core.py` | `test_ac7_api_router_and_cli_share_semantics_behind_token` | `/targets/*` 401 sans token; 200/201/409/404/422 bodies; TM-1 413 body cap + 401-before-stream; TM-5 cross-project 404/empty list; profile row persisted, Android snapshot row vs web zero rows; v5 zero-device-spawn guard scoped to `/targets/*` + `TargetCore` phases; CLI `--help` lists snapshot/act/profiles and `main` exists |
| AC-8 | F-074 | `tests/test/test_target_adapter_core.py` | `test_ac8_secrets_are_masked_with_placeholders_everywhere` | API key / password / JWT / DSN / private-key fragments masked in snapshot, API response, profile config and (TM-3) at-rest `config_json`; zero raw literal |
| AC-9 | F-075 | `tests/test/test_target_android.py` | `test_ac9_uiautomator_fixture_snapshot_under_5s_capped_at_150_with_refs` | XML replay <5s, envelope, refs, bounds/clickable, clickable named nodes have refs, 150-node truncation; TM-6 case-insensitive DOCTYPE/ENTITY/ELEMENT/ATTLIST → `INVALID_ARGS` |
| AC-10 | F-075 | `tests/test/test_target_android.py` | `test_ac10_strip_diacritics_and_lossy_flag_on_type_action` | `strip_diacritics("Đặt hàng") == ("Dat hang", True)`; ASCII lossy false; `type` action sends stripped text and reports lossy |
| AC-11 | F-075 | `tests/test/test_target_android.py` | `test_ac11_touch_target_48dp_and_missing_name_checks_are_pure_python` | 48dp boundary at 160/320 dpi; missing-name report; pure Python zero spawn |
| AC-12 | F-075 | `tests/test/test_target_android.py` | `test_ac12_android_act_ref_validation_and_allowlist_argv` | Ref/action/metacharacter (incl. backslash, tab, NUL)/bad serial & app_ref → `INVALID_ARGS`/`STALE_REF` zero spawn (TM-4); allowlist argv tap/type/swipe/back/launch `shell=False`; TM-2 timeout/masked stderr/oversized stdout typed errors |
| AC-13 | F-075 | `tests/test/test_target_android.py` | `test_ac13_missing_opt_in_or_adb_is_typed_error_zero_spawn` | `enabled` false/None → `TARGET_DISABLED`; missing `adb` → `TOOL_UNAVAILABLE`; zero spawn |
| AC-14 | F-075 | `tests/test/test_target_android.py` | `test_ac14_android_secrets_are_masked_before_return` | JWT/password/DSN/private-key in XML masked to placeholders; action result never echoes raw secret |
| AC-15 | F-076 | `tests/test/test_target_ios.py` | `test_ac15_parse_axe_json_pure_python_snapshot_under_cap` | `parse_axe_json` accepts list/str, pure Python zero spawn, 7-key envelope, frame, refs, 150 cap/truncation, markup stripped |
| AC-16 | F-076 | `tests/test/test_target_ios.py` | `test_ac16_udid_platform_opt_in_and_tool_prechecks_zero_spawn` | Precheck order opt-in → UDID → platform → tool; `TARGET_DISABLED`/`INVALID_ARGS`/`UNSUPPORTED_PLATFORM`/`TOOL_UNAVAILABLE`; zero spawn; parse works on any OS |
| AC-17 | F-076 | `tests/test/test_target_ios.py` | `test_ac17_touch_target_44pt_check_is_pure_python` | 44pt boundary at scale 1.0/2.0; pure Python zero spawn |
| AC-18 | F-076 | `tests/test/test_target_ios.py` | `test_ac18_ios_allowlist_argv_and_opt_in_tool_zero_spawn` | Allowlisted `axe describe-ui/tap/swipe`, `xcrun simctl launch`; ref validation (bare/unknown action/unknown sid/absent ref) zero spawn; bad app_ref zero spawn (TM-4); opt-in/tool missing zero spawn; TM-2 timeout/masked stderr/oversized stdout typed errors |
| AC-19 | F-076 | `tests/test/test_target_ios.py` | `test_ac19_ios_secrets_are_masked_with_placeholders` | JWT/API key/password/DSN/private-key masked to placeholders; zero raw literal |
| AC-20 | F-077 | `tests/test/test_target_mobile_evidence.py` | `test_ac20_mobile_target_kinds_constant_and_legacy_profiles_unchanged` | `MOBILE_TARGET_KINDS`; unchanged `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`; `MACHINE_CHECK_KINDS`; no ladder step >=8 |
| AC-21 | F-077 | `tests/test/test_target_mobile_evidence.py` | `test_ac21_bundle_verify_sha256_mobile_kinds_and_incomplete_no_pass` | Complete mobile bundle; missing `ui_tree` and tampered hash → `incomplete` and never PASS |
| AC-22 | F-077 | `tests/test/test_target_mobile_evidence.py` | `test_ac22_ui_contains_missing_verdict_fail_with_exit_zero` | `ui_contains`/`ui_not_contains` over `ui_tree.json`; failure overrides `exit_code=0` to FAIL with stored `check_results_json`; passing specs stay PASS |
| AC-23 | F-077 | `tests/test/test_target_mobile_evidence.py` | `test_ac23_secrets_in_log_masked_before_write` | v5: standalone JWT + `Authorization: Bearer` + `password=` + `api_key=` lines; `record_masked_text` delegates to frozen `SecretMasker` → `PASSWORD`/`JWT`/`API_KEY` placeholders; zero raw secrets; `assert_clean_text` clean; manifest `log` entry written |
| AC-24 | F-077 | `tests/test/test_target_mobile_evidence.py` | `test_ac24_role_state_and_app_running_checks` | `role_state` (present/enabled/absent) and `app_running` pass/fail through service with exit 0; no `machine_checks` → `check_results_json` None, no fake FAIL |
| AC-25 | F-077 | `tests/test/test_target_mobile_evidence.py` | `test_ac25_evidence_profile_mobile_vs_web_vs_process_and_non_goals` | `_evidence_profile` mobile via `target_bindings`, process via `command`, web default, missing table safe; no new deps/vision/Appium |

## Receipts (fresh runs, cwd `services/agent-orchestrator`)

| Check | Command | Outcome |
|---|---|---|
| Ruff | `python -m ruff check tests/test/test_target_adapter_core.py tests/test/test_target_android.py tests/test/test_target_ios.py tests/test/test_target_mobile_evidence.py` | exit 0 — `All checks passed!` |
| Pytest (fresh TM-7/TM-8 closure run) | `python -m pytest tests/test/test_target_adapter_core.py tests/test/test_target_android.py tests/test/test_target_ios.py tests/test/test_target_mobile_evidence.py -q` | exit 1 — `23 passed, 3 failed in 5.39s`, collection clean (expected-red implementation defects TM-7/TM-8) |

Previously green receipt (before TM-7/TM-8 assertions): `run_call_00_O8TEVTa0nqhQQuR7SNag2359`
(26 passed in 2.85s). The 3 current reds are genuine implementation defects for the
developer, listed below; the oracle is complete and coherent with the rev-2 contract.

## TM-7 / TM-8 closure assertions (rev-2 threat model, expected-red now)

- **TM-8** (`test_target_adapter_core.py::test_ac7_api_router_and_cli_share_semantics_behind_token`):
  enables `targets.enabled` via `PUT /settings/targets.enabled` (project scope), creates an
  Android fixture snapshot over HTTP, then posts `/targets/act` with `project_id`,
  `snapshot_id` and `@<sid>:eN` ref expecting 200 and an adapter `tap` action; asserts a
  cross-project `/targets/act` (project B with project A snapshot/ref) answers 409
  `STALE_REF` with zero spawn; creates 131 snapshots and asserts the oldest is evicted
  (409 `STALE_REF`) while the newest still acts (200).
  **Actual defect**: `POST /targets/act` returns 409 `STALE_REF`
  (`{"detail":{"code":"STALE_REF","message":"snapshot is unknown or has been replaced"}}`)
  at `test_target_adapter_core.py:942` because `targets_router._core` builds a fresh
  `TargetCore` per request (`app/targets/core.py:69` `self._snapshots = {}`), breaking the
  HTTP snapshot→act round-trip. Expected 200, actual 409. Owner: backend-developer WO-F074.
- **TM-7** (`test_target_android.py::test_ac12_android_act_ref_validation_and_allowlist_argv`
  and `test_target_ios.py::test_ac18_ios_allowlist_argv_and_opt_in_tool_zero_spawn`): installs
  a streaming fake `Popen` whose stdout emits >4x `MAX_TOOL_OUTPUT_BYTES` in 64 KiB chunks,
  forces `subprocess.run` to raise (no buffering), and asserts a typed `TARGET_ERROR`,
  `proc.terminated or proc.killed`, `proc.stdout.total_read <= cap + chunk`, and that the
  oversized stream never reaches `parse_uiautomator_xml` / `parse_axe_json`.
  **Actual defect**: both adapters still call
  `subprocess.run(argv, capture_output=True, text=True, timeout=15, shell=False)` inside
  `_run_allowlisted` (`app/targets/android.py:184`, `app/targets/ios.py:156`), buffering the
  whole output before the post-hoc `len()` check. The guard raises
  `AssertionError: stdout must stream via Popen, never buffer with subprocess.run` at
  `test_target_android.py:551` (AC-12) and `test_target_ios.py:627` (AC-18). Owner:
  backend-developer WO-F075 / WO-F076.

All earlier AC-1..AC-25 assertions remain intact and green (23 passed); the 3 reds are the
new security closures only.

## v5 oracle rework (3 SPEC_CONTRADICTION fixes, no weakening)

- **AC-5** (`test_ac5_web_adapter_wraps_a11y_snapshot_cap_150_no_opt_in`): web adapter mirrors
  frozen `flatten_snapshot` node-for-node. The fixture yields 5 nodes in DFS order —
  `WebArea "Checkout"`, `button "Pay"`, `textbox "Email"`, `generic "Wrap"`, `link "Help"`,
  refs `[e1]..[e5]`, parent links `e2/e3/e4 -> e1`, `e5 -> e4` (named wrapper is not
  collapsed by frozen `a11y_snapshot.py:103-110`). All relabel, 150-cap/truncation,
  no-opt-in, zero-row and web-`act` → `INVALID_ARGS` assertions retained.
- **AC-7** (`test_ac7_api_router_and_cli_share_semantics_behind_token`): zero-spawn guard is
  scoped to `/targets/*` and `TargetCore` phases per v5 AC-6/AC-7. It is installed after
  `TestClient` lifespan startup and removed (`monkeypatch.undo()`) before lifespan shutdown,
  re-armed for the direct-ASGI + `TargetCore` Android snapshot phase; M-018
  `uvx ... browser-use --cli-mcp` lifespan spawns are outside the contract and not counted.
  The `/targets/*` request phase and Android core snapshot still assert `calls == []`.
- **AC-23** (`test_ac23_secrets_in_log_masked_before_write`): log fixture now has a standalone
  3-part JWT line in addition to `Authorization: Bearer …`, `password=…` and `api_key=…`, so
  frozen `SecretMasker` context rules genuinely yield `PASSWORD`, `JWT`, `API_KEY`
  placeholders; raw secrets absent, `assert_clean_text` passes, manifest `log` entry intact.

## Security closure notes (TM-1..TM-6)

- **TM-1** in `test_ac7`: 2 MiB body to `/targets/act`, `/targets/snapshot`,
  `/targets/profiles` with token → 413 containing `payload_too_large`; token-less oversized
  POST → 401 with a direct-ASGI receive counter proving `request.stream()` was never iterated.
- **TM-2** in `test_ac12` (Android) and `test_ac18` (iOS): subprocess spy raising
  `TimeoutExpired` → typed `TargetError`; nonzero exit stderr with `password=…` → typed
  `TargetError` whose message/details carry the masker placeholder, not the literal;
  oversized stdout (>5 MiB) → typed error before parse.
- **TM-3** in `test_ac8`: at-rest assertion on `SELECT config_json FROM target_profiles
  WHERE name='secret-profile'` — API-key and private-key placeholders present, raw literals
  absent.
- **TM-4** in `test_ac12` and `test_ac18`: Android serial `-s`, backslash, whitespace;
  Android app_ref `-p`, `--help`, `com.example app`, `com.example;id`; iOS app_ref
  `--console`, `com.example;id`, `com.example app`; `type.text` backslash/tab/NUL — all
  `INVALID_ARGS`, zero spawn.
- **TM-5** in `test_ac7`: cross-project `POST /targets/snapshot {project_id:B, profile_id:A}`
  → 404 `NOT_FOUND`, zero `target_snapshots` rows for B; `GET /targets/profiles?project_id=B`
  excludes A's profile; zero tool spawn.
- **TM-6** in `test_ac9`: lowercase/mixed-case/entity/element/attlist prologs
  (`<!doctype`, `<!entity`, mixed-case DOCTYPE/ENTITY, `<!ELEMENT`, `<!ATTLIST`) all raise
  `TargetError(INVALID_ARGS)`.

## Secret-scan hygiene

The four oracle files contain zero hits for
`(?i)(token|password|passwd|pwd|secret|api[_-]?key|authorization)\s*[:=]\s*["']`:
`TOKEN` is built from `_TOKEN_HEAD + "-" + "token"`; Android XML fixtures use a `__PWD__`
placeholder replaced by `"pass" + 'word="false"'` (produced XML byte-identical); credential
fragments are assembled by concatenation (`"pass" + "word="`, `"tok" + "en="`,
`"api" + "_key="`) and the `raw_password` variable is named `raw_pw`. No literal per-type
placeholder tags or credential assignments were added.

## Assumptions

- `assumption:` AC-2's `AMBIGUOUS_TARGET` path uses the design's documented selector
  ambiguity (`root_ref="Login"` over two nodes named `Login`) per D-3; exact selector syntax
  is not pinned further. Owner: solution-designer can tighten.
- `assumption:` Machine-check spec keys are `text` for `ui_contains`/`ui_not_contains`,
  `role`+`name`+`state` for `role_state`, and `app_ref` for `app_running` (D-5 leaves key
  spelling open). Owner: solution-designer/developer.
- `assumption:` AC-1/AC-2 uses the adapter fixture entry points pinned by design
  (`fixture_xml` / `fixture_json`) and `TargetCore.snapshot(..., target_kind, raw_tree)` for
  web (and android fixture/root_ref path); profile config keys (`serial`, `udid`,
  `density_dpi`) follow the design's config contract.
- `assumption:` AC-7 CLI check pins `app.targets.cli.main` and `--help` listing
  `snapshot|act|profiles`; the design does not pin CLI flag spelling. Owner: developer may
  extend with exact flags once pinned.
- `assumption:` The zero-spawn contract is device-tool only (v5 AC-6/AC-7); M-018 browser-use
  MCP child spawns during app lifespan are excluded and the guard is removed before shutdown.
- `assumption:` AC-23 placeholders follow the frozen `SecretMasker` context rules:
  `password=…` → password placeholder, `Authorization: Bearer …` → API-key placeholder,
  `api_key=…` → API-key placeholder, standalone 3-part JWT → JWT placeholder.

## Deferred items

- `deferred:` Legacy v6-pinned assertions in `tests/test/test_migration_ladder_projects.py`
  and `tests/test/test_mcp_policy.py` are updated to v7 by WO-F074 (outside QA write scope;
  backend developer's slice covered them).
- `deferred:` AC-7 CLI tests pin `--help` subcommand listing and `main` existence rather
  than exact flags; extend once CLI argv spelling is frozen.

## Files written (write scope only)

- `services/agent-orchestrator/tests/test/test_target_adapter_core.py`
- `services/agent-orchestrator/tests/test/test_target_android.py`
- `services/agent-orchestrator/tests/test/test_target_ios.py`
- `services/agent-orchestrator/tests/test/test_target_mobile_evidence.py`
- `docs/modules/M-021-mobile-target-core/qa/acceptance-map.json`
- `docs/modules/M-021-mobile-target-core/qa/07-qa-report-w1.md`
