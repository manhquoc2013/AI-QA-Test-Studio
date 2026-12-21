---
module-id: M-024
stage: engineering-qa-engineer-wave-1
output: qa-report-w1
verdict: Pass
generated-at: 2026-12-21T01:45:00Z
acceptance-map: docs/modules/M-024-security-dast/qa/acceptance-map.json
sources:
  - docs/modules/M-024-security-dast/ba/00-lean-spec.md
  - docs/modules/M-024-security-dast/_features/F-082-scan-scope-opt-in/feature-brief.md
  - docs/modules/M-024-security-dast/_features/F-083-passive-finding-engine/feature-brief.md
  - docs/modules/M-024-security-dast/_features/F-084-finding-gate-evidence/feature-brief.md
  - docs/modules/M-024-security-dast/_features/F-085-active-scan-adapter/feature-brief.md
  - docs/modules/M-024-security-dast/design/00-design-plan.md
  - docs/intel/_intake/TRI-1797815523208-c77d.json
  - docs/MODULE_PLAN.md
---

# M-024 — QA Wave 1 Report: Web Security Testing (DAST) acceptance oracle

Fresh report after state rollback (the previous signed copy is archived at
`docs/modules/M-024-security-dast/.archive/2026-12-21T01-39-56Z/qa/07-qa-report-w1.md`;
`acceptance-map.json` stayed in place). The oracle was authored test-first from the lean
spec, the four feature briefs and `design/00-design-plan.md`, then corrected during the
developer wave (OA-1..OA-4 below) and is now fully green against the shipped
`app/security_scan` implementation.

## Oracle summary

Four pytest files (one per feature) hold 26 tests, one per AC id, so the acceptance map
is a strict 1:1 map:

| File | ACs | Tests |
|---|---|---|
| `services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py` | F-082 AC-1..AC-6 | 6 |
| `services/agent-orchestrator/tests/test/test_passive_finding_engine.py` | F-083 AC-1..AC-7 | 7 |
| `services/agent-orchestrator/tests/test/test_finding_gate_evidence.py` | F-084 AC-1..AC-7 | 7 |
| `services/agent-orchestrator/tests/test/test_active_scan_adapter.py` | F-085 AC-1..AC-6 | 6 |

Oracle strengths (two independent oracles on critical claims: HTTP/typed answer + persisted
row / evidence bytes):

- **Defaults off / negative controls**: every scan entry point is driven with defaults,
  explicit false, missing keys and a bare `create_app()`; subprocess, `urllib.request.urlopen`
  and non-loopback sockets are monkeypatched to fail and must record zero calls; DB rows
  (`scan_runs`, `security_findings`) must be zero. Loopback `socket.socket.connect`
  (127.0.0.1/::1/localhost) is allowed so the win32 asyncio Proactor self-pipe works; any
  non-loopback connect still trips the guard.
- **Scope/opt-in**: origin normalisation (lowercase host, default port dropped), upsert on
  `(project_id, origin)`, project isolation, `INVALID_ARGS` (422) for bad origins and
  non-string patterns at scan start, `SCOPE_NOT_OPTED_IN` (403) for `opt_in=0`, cascade
  delete scope → run → finding.
- **Matrix/dedupe**: all 12 `(severity, confidence) → tier` cells exact, out-of-set values
  rejected; `dedupe_key` 64-hex deterministic across query/order, one DB row per key.
- **Fail-closed gate**: `fail_on` decision table (gate/warn/note/below-threshold), missing /
  tampered / manifest-missing / invalid-JSON `scan_report` → `UNKNOWN` never `PASS`;
  latest completed run of the same project only; DB/report divergence → `UNKNOWN`;
  `FAIL`/`BLOCKED` preserved; foreign project isolated.
- **Active double lock**: `SCAN_DISABLED` → `ACTIVE_SCAN_DISABLED` → `ACTIVE_NOT_APPROVED`
  → `ENGINE_UNAVAILABLE` before any row/spawn; injected fake adapter proves valid flow,
  budget, scope filtering, dedupe, report+gate, no retry on engine error/timeout.
- **Zero-leak**: raw API key / JWT / password values generated at runtime never appear in
  engine output, adapter input, DB rows, `scan_report.json`, `manifest.json`, verdict row
  or API responses; `[REDACTED_*]` placeholders present; `assert_clean_text` passes.
- **Static invariants**: `SCHEMA_VERSION == 7`, ladder `1..7`, v7 table columns / checks /
  cascade FKs, `V2_KINDS` / `PROCESS_EVIDENCE_KINDS` / `MOBILE_TARGET_KINDS` unchanged, no
  scanner/subprocess/socket/http dependency or `knowledges/` copy in `app/security_scan` or
  `pyproject.toml`.

## Current verification result (GREEN)

Working directory: `services/agent-orchestrator`

```text
python -m pytest tests/test/test_scan_scope_opt_in.py \
  tests/test/test_passive_finding_engine.py \
  tests/test/test_finding_gate_evidence.py \
  tests/test/test_active_scan_adapter.py \
  tests/test/test_context_compression.py -q
```

Result: exit code 0 — **54 passed in 18.62s** (26 M-024 acceptance tests + 28
context-compression tests; 0 failed, 0 skipped).

```text
python -m ruff check tests
```

Result: exit code 0 — `All checks passed!`.

## AC coverage table (all 26 green)

### F-082 — Scan Scope & Opt-in (`test_scan_scope_opt_in.py`)

| AC | Test | Status |
|---|---|---|
| AC-1 | `test_f082_ac1_settings_keys_defaults_and_validation` | pass |
| AC-2 | `test_f082_ac2_default_off_blocks_scans_with_zero_side_effects` | pass |
| AC-3 | `test_f082_ac3_scope_origin_normalisation_upsert_and_typed_errors` | pass |
| AC-4 | `test_f082_ac4_include_exclude_filter_and_invalid_pattern` | pass |
| AC-5 | `test_f082_ac5_opt_in_gate_creates_scan_run_and_cascades` | pass |
| AC-6 | `test_f082_ac6_schema_ipc_and_evidence_kinds_unchanged` | pass |

### F-083 — Passive Finding Engine (`test_passive_finding_engine.py`)

| AC | Test | Status |
|---|---|---|
| AC-1 | `test_f083_ac1_passive_engine_zero_external_effects_and_deterministic` | pass |
| AC-2 | `test_f083_ac2_finding_shape_and_severity_confidence_matrix` | pass |
| AC-3 | `test_f083_ac3_scope_filter_include_exclude_origin_opt_in` | pass |
| AC-4 | `test_f083_ac4_dedupe_key_deterministic_one_row_per_run` | pass |
| AC-5 | `test_f083_ac5_scan_runs_budget_truncation_and_failed_status` | pass |
| AC-6 | `test_f083_ac6_secrets_masked_never_raw_in_findings` | pass |
| AC-7 | `test_f083_ac7_clean_fixture_zero_findings_and_violation_detected` | pass |

### F-084 — Finding Gate & Evidence (`test_finding_gate_evidence.py`)

| AC | Test | Status |
|---|---|---|
| AC-1 | `test_f084_ac1_scan_report_evidence_kind_hash_and_v2_kinds_unchanged` | pass |
| AC-2 | `test_f084_ac2_tampered_or_missing_report_fails_closed_unknown` | pass |
| AC-3 | `test_f084_ac3_fail_on_gate_overrides_pass_and_non_gate_stays` | pass |
| AC-4 | `test_f084_ac4_gate_off_is_zero_delta` | pass |
| AC-5 | `test_f084_ac5_missing_scan_or_report_unknown_preserves_fail_blocked` | pass |
| AC-6 | `test_f084_ac6_latest_project_scan_verified_findings_closed_vocab` | pass |
| AC-7 | `test_f084_ac7_secrets_masked_in_report_manifest_and_verdict` | pass |

### F-085 — Active Scan Adapter (`test_active_scan_adapter.py`)

| AC | Test | Status |
|---|---|---|
| AC-1 | `test_f085_ac1_double_lock_defaults_403_zero_active_rows_and_no_spawn` | pass |
| AC-2 | `test_f085_ac2_adapter_contract_null_default_no_embedded_engine_deps` | pass |
| AC-3 | `test_f085_ac3_approval_and_licence_lock_before_any_side_effect` | pass |
| AC-4 | `test_f085_ac4_active_flow_reuses_scope_budget_dedupe_gate_report` | pass |
| AC-5 | `test_f085_ac5_active_engine_receives_masked_data_no_raw_secret` | pass |
| AC-6 | `test_f085_ac6_p7_locked_defaults_schema_and_v2_kinds_unchanged` | pass |

## Oracle corrections applied during the developer wave (OA-1..OA-4)

1. **OA-1 — loopback-safe external-effect guard** (`test_scan_scope_opt_in.py`,
   `test_passive_finding_engine.py`, `test_active_scan_adapter.py`): the guard wrapped
   `socket.socket.connect` unconditionally, which also intercepted the win32
   `ProactorEventLoop` self-pipe (`socket.socketpair().connect(127.0.0.1)`) before app code
   ran. `_guard_external` now allows loopback hosts (`127.0.0.1`, `::1`, `localhost`) and
   blocks every non-loopback connect as well as subprocess and `urllib.request.urlopen`; the
   zero-external-effects assertion stays meaningful.
2. **OA-2 — frozen v7 DDL has no `method` column**: removed `method` from the F-083 AC-4
   `SELECT` on `security_findings` (`SELECT dedupe_key, rule_id ...`) and from the F-085
   AC-4 dedupe-key assertion (uses the known method `"GET"`). Method remains a dedupe-key
   input only; no migration was requested or made.
3. **OA-3 — foreign-project run id collision** (F-084 AC-6): the `proj-other` evidence
   bundle and `record_case_result` now use a distinct `EXEC_RUN + "-other"` run id, and
   project-scoped gate settings are written for `proj-other` so its gate is active; it
   correctly yields `UNKNOWN` because it has no scan run of its own (never borrowing
   `proj-m024`'s gate finding).
4. **OA-4 — stale cross-module expectation** (`test_context_compression.py:974`):
   `test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`
   now includes `SECURITY_SETTING_KEYS` in its expected shipped-key set (F-082 AC-1
   legitimately adds the five `security.scan.*` keys); test file only, no production change.

All test files also pass the secret-scan hygiene check: bearer tokens and raw secret
fixtures are generated at runtime with `secrets.token_urlsafe` (no literal credential
assignments).

## Brief `## Testing Strategy` sections — current state

- **F-082** — applied (business-analyst wrote the Testing Strategy text into
  `F-082-scan-scope-opt-in/feature-brief.md`).
- **F-083, F-084, F-085** — **deferred documentation item (not an oracle defect)**: no
  current seat holds a write grant for those three `feature-brief.md` files, so they still
  read `(populated by qa stage)`. The verbatim Testing Strategy text is preserved in the
  Appendix below; the appendix is the durable record. Deferred owner: the seat that next
  holds the `_features/**/feature-brief.md` write grant, or the release-note /
  documentation owner.

## Known ambiguities and assumptions

1. **Design seams.** The oracle follows `design/00-design-plan.md`:
   `app.security_scan` modules `errors/settings/scope/store/matrix/dedupe/rules/engine/
   passive/report/gate/active/service`; `PassiveFindingEngine.evaluate(obs, scope_origin)` /
   `coerce_candidate`; `matrix.tier_for`; `dedupe.dedupe_key`; `passive.run_passive_scan(conn,
   scan_run_id, settings=..., candidates=...)`; `SecurityScanService(conn, *, settings=,
   evidence_store=, active_adapter=, active_approval=)` with `begin_scan`;
   `report.record_scan_report(conn, scan_run_id, *, evidence_store=, settings=)` /
   `verify_scan_report`; `gate.evaluate_project_scan_gate`; `active.ActiveScanAdapter` /
   `NullActiveScanAdapter` / `ActiveScanApproval` / `run_active_scan`;
   `CampaignService(..., settings=...)`.
2. **Non-string include/exclude patterns (F-082 AC-4).** Per design D-3 / R-3 the generic
   M-015 PUT accepts the mixed list and the module raises `ScanError('INVALID_ARGS',
   http_status=422)` at scan start; the test asserts PUT 200 then `settings.read_patterns`
   raises `INVALID_ARGS` with `http_status == 422`, and scope-filter behaviour is asserted
   through `ScopeFilter.matches_url`.
3. **Active approval seam (F-085 AC-3).** Approval/licence is a constructor/DI seam
   (`ActiveScanApproval` + injected adapter); HTTP active requests without injected
   adapter/approval return 403 `ACTIVE_NOT_APPROVED` or 503 `ENGINE_UNAVAILABLE`.
4. **Network entry shape.** Active candidates use the 5-key `normalize_network` entry shape
   (`method,url,status,resource_type,started_at`) through `run_active_scan(...,
   network_entries=...)`.
5. **Report path (OD-2 default).** `scan_report` evidence lives at
   `<evidence_root>/<project_id>/<scan_run_id>/scan/scan_report.json` with `manifest.json`
   in the same directory, kind `scan_report`.
6. **Gate settings are project-scoped.** F-084 AC-6 writes `enabled`/`fail_on` for both
   projects so the foreign project's gate is active and its `UNKNOWN` verdict proves
   isolation rather than merely an inactive gate.

## Appendix — Testing Strategy text for the 4 feature briefs (durable record)

### F-082-scan-scope-opt-in/feature-brief.md (applied)

```markdown
**Acceptance oracle (wave 1):** `services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py`
maps AC-1..AC-6 one-to-one (`test_f082_ac1..ac6`); every check drives the real ASGI app
through `TestClient` plus the SQLite rows it writes (two oracles per critical claim: HTTP
status/code and persisted row).

- AC-1: settings schema/defaults/types (`SHIPPED_SETTING_KEYS` + `SECURITY_SETTING_KEYS`,
  `DEFAULT_SETTING_KEYS == ()`, wrong type/enum 422 with zero `app_settings` rows,
  bare `create_app()` boots scan-off).
- AC-2 negative control: default off / unset / explicit false ⇒ `403 SCAN_DISABLED` for
  passive and active, zero `scan_runs`/`security_findings`, zero socket/subprocess calls.
- AC-3: 401 before body; `normalize_origin` lowercases host and drops default ports;
  upsert on `(project_id, origin)` leaves one row; project isolation; invalid origin
  ⇒ `422 INVALID_ARGS`; unknown project ⇒ `404 NOT_FOUND`.
- AC-4: `ScopeFilter` include/exclude, exclude wins over include, foreign origin/out-of-scope
  ⇒ 0 findings; non-string pattern accepted by M-015 PUT then refused `INVALID_ARGS` (422)
  at scan start.
- AC-5: unknown/cross-project scope 404; `opt_in=0` ⇒ `403 SCOPE_NOT_OPTED_IN` with zero
  rows; `opt_in=1` ⇒ one `scan_runs` row in the closed status set; project delete cascades
  scope → run → finding.
- AC-6 static invariants: `SCHEMA_VERSION == 7`, ladder keys `1..7`, exact v7 table columns,
  check constraints and cascade FKs; `V2_KINDS`/`PROCESS_EVIDENCE_KINDS`/`MOBILE_TARGET_KINDS`
  unchanged.

Exact-file command (from `services/agent-orchestrator`):
`python -m pytest tests/test/test_scan_scope_opt_in.py -q`. Expected red until developer
wave ships `app.security_scan` and the `/security/*` routes; see `qa/07-qa-report-w1.md`.
```

### F-083-passive-finding-engine/feature-brief.md (deferred — verbatim text to apply)

```markdown
**Acceptance oracle (wave 1):** `services/agent-orchestrator/tests/test/test_passive_finding_engine.py`
maps AC-1..AC-7 one-to-one (`test_f083_ac1..ac7`); pure engine checks run through
`PassiveFindingEngine.evaluate(coerce_candidate(...))` and integration checks through
`SecurityScanService.begin_scan` + `passive.run_passive_scan` against a real migrated DB.

- AC-1 negative control: socket/subprocess/urllib guards prove zero external effects;
  shuffled candidate order yields identical findings; empty input yields `[]`.
- AC-2: all 12 `tier_for(severity, confidence)` cells exact; out-of-set values raise
  `INVALID_ARGS`; finding shape, closed severity/confidence sets, tier and stable `rule_id`.
- AC-3: `ScopeFilter` include/exclude (exclude wins) and origin check; `opt_in=0` begin_scan
  ⇒ `SCOPE_NOT_OPTED_IN` with zero findings.
- AC-4: `dedupe_key` 64-hex deterministic across query/order, differs by rule/method/path;
  duplicate observations produce one row per run; rerun reproduces identical keys.
- AC-5: budget=2 over 6 candidates ⇒ `completed_truncated` cap respected; budget=0 stored 0
  and completes; engine exception rolls back and marks `status='failed'`; cascade FKs intact.
- AC-6 negative control: raw API key/JWT/password never appear in engine output,
  `security_findings` or `scan_runs`; `[REDACTED_*]` present.
- AC-7: clean headers/cookie fixture ⇒ 0 findings; `http://` target yields ≥1 finding with
  stable `rule_id`.

Exact-file command (from `services/agent-orchestrator`):
`python -m pytest tests/test/test_passive_finding_engine.py -q`. Expected red until developer
wave ships `app.security_scan`; see `qa/07-qa-report-w1.md`.
```

### F-084-finding-gate-evidence/feature-brief.md (deferred — verbatim text to apply)

```markdown
**Acceptance oracle (wave 1):** `services/agent-orchestrator/tests/test/test_finding_gate_evidence.py`
maps AC-1..AC-7 one-to-one (`test_f084_ac1..ac7`); each scenario drives the real
`CampaignService.record_case_result` PASS branch with a complete V2 bundle, a seeded scan
run and a real `record_scan_report` manifest under an injected evidence root, then reads
both the persisted `execution_runs` verdict row and the evidence files.

- AC-1: `kind="scan_report"` manifest entry with matching size/sha256, bundle verify
  complete, required report fields/counts/findings; `V2_KINDS`/process/mobile kinds unchanged.
- AC-2 fail-closed: deleted, tampered, manifest-missing and invalid-JSON reports each
  yield `UNKNOWN`, never `PASS`, with a scan/report reason.
- AC-3 decision table: gate finding at/above `fail_on` overrides PASS to `FAIL` and records
  blocking `rule_id`/`dedupe_key`; warn/note/below-threshold findings leave PASS unchanged.
- AC-4 zero-delta: default off, `fail_on=off`, and empty-key app keep PASS, bundle manifest
  unchanged, zero scan rows.
- AC-5: gate active with no completed scan run or missing report ⇒ `UNKNOWN`; failing test
  stays `FAIL`; policy block stays `BLOCKED`.
- AC-6: latest completed run of the same project is used (clean supersedes old gate finding;
  failed run ignored); foreign project isolated; DB/report divergence ⇒ `UNKNOWN`; closed
  verdict vocabulary and deterministic decision.
- AC-7: raw `api_key`/password never appear in report, manifest, verdict row or API
  responses; `REDACTED` present; `assert_clean_text` passes; offline JSON only.

Exact-file command (from `services/agent-orchestrator`):
`python -m pytest tests/test/test_finding_gate_evidence.py -q`. Expected red until developer
wave ships the gate/report seams; see `qa/07-qa-report-w1.md`.
```

### F-085-active-scan-adapter/feature-brief.md (deferred — verbatim text to apply)

```markdown
**Acceptance oracle (wave 1):** `services/agent-orchestrator/tests/test/test_active_scan_adapter.py`
maps AC-1..AC-6 one-to-one (`test_f085_ac1..ac6`); default/locked paths drive HTTP routes
and `SecurityScanService.begin_scan(mode="active")`, while the valid active flow injects a
recording fake `ActiveScanAdapter` plus an explicit `ActiveScanApproval`.

- AC-1 double lock: defaults ⇒ `403 SCAN_DISABLED`; enabled-only ⇒ `403 ACTIVE_SCAN_DISABLED`;
  active-only and empty-key app locked; zero active runs/findings, zero socket/subprocess calls.
- AC-2 negative control: `ActiveScanAdapter` protocol + `NullActiveScanAdapter` (`name="null"`,
  `available() is False`, `ENGINE_UNAVAILABLE`, no spawn); package sources and `pyproject.toml`
  embed no subprocess/socket/HTTP/scanner dependency and no `knowledges/` copy.
- AC-3 approval/licence lock: missing, mismatched-name, mismatched-version and
  licence-unverified approvals ⇒ `ACTIVE_NOT_APPROVED`; null/unavailable adapter ⇒
  `ENGINE_UNAVAILABLE`; zero rows/spawn before the lock opens; valid approval + available
  injected adapter unlocks exactly one run row.
- AC-4 valid flow: adapter called once, never retried, within budget; excluded and foreign
  candidates never reach it; findings deduped to one row; report recorded and gate turns
  PASS into FAIL; engine exception/timeout ⇒ `status='failed'` with zero findings.
- AC-5 zero-leak: candidates reaching the adapter are masked (no raw `api_key`,
  `REDACTED` present); findings, report, manifest and API responses never echo the raw secret.
- AC-6 invariants: `enabled`/`active_enabled` defaults False non-secret, `SCHEMA_VERSION=7`,
  ladder `1..7`, evidence kinds unchanged, default active request refused `SCAN_DISABLED`.

Exact-file command (from `services/agent-orchestrator`):
`python -m pytest tests/test/test_active_scan_adapter.py -q`. Expected red until developer
wave ships `app.security_scan.active`; see `qa/07-qa-report-w1.md`.
```
