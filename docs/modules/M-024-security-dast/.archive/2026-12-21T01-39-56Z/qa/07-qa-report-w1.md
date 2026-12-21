---
module-id: M-024
stage: engineering-qa-engineer-wave-1
output: qa-report-w1
verdict: Pass
generated-at: 2026-12-21T08:30:00Z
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

## Oracle summary

Wave 1 authored the test-first acceptance oracle for all 26 acceptance criteria of
M-024 (F-082: 6, F-083: 7, F-084: 7, F-085: 6) from the lean spec, the four feature
briefs and the design plan (`design/00-design-plan.md`, read after it landed while this
wave was running — the tests were aligned to its pinned seams: `app.security_scan`
modules `errors/settings/scope/store/matrix/dedupe/engine/passive/report/gate/active/service`).

Four new pytest files (one per feature) hold 26 tests, one per AC id, so the acceptance
map is a strict 1:1 map:

| File | ACs | Tests |
|---|---|---|
| `services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py` | F-082 AC-1..AC-6 | 6 |
| `services/agent-orchestrator/tests/test/test_passive_finding_engine.py` | F-083 AC-1..AC-7 | 7 |
| `services/agent-orchestrator/tests/test/test_finding_gate_evidence.py` | F-084 AC-1..AC-7 | 7 |
| `services/agent-orchestrator/tests/test/test_active_scan_adapter.py` | F-085 AC-1..AC-6 | 6 |

Oracle strengths (two independent oracles on critical claims: HTTP/typed answer + persisted
row / evidence bytes):

- **Defaults off / negative controls**: every scan entry point is driven with defaults,
  explicit false, missing keys and a bare `create_app()`; socket, subprocess and
  `urllib.request.urlopen` are monkeypatched to fail and must record zero calls; DB rows
  (`scan_runs`, `security_findings`) must be zero.
- **Scope/opt-in**: origin normalisation (lowercase host, default port dropped), upsert on
  `(project_id, origin)`, project isolation, `INVALID_ARGS` (422) for bad origins,
  `SCOPE_NOT_OPTED_IN` (403) for `opt_in=0`, cascade delete scope → run → finding.
- **Matrix/dedupe**: all 12 `(severity, confidence) → tier` cells exact, out-of-set values
  rejected; `dedupe_key` 64-hex deterministic across query/order, one DB row per key.
- **Fail-closed gate**: `fail_on` decision table (gate/warn/note/below-threshold), missing /
  tampered / manifest-missing / invalid-JSON `scan_report` → `UNKNOWN` never `PASS`;
  latest completed run of the same project only; DB/report divergence → not `PASS`;
  `FAIL`/`BLOCKED` preserved.
- **Active double lock**: `SCAN_DISABLED` → `ACTIVE_SCAN_DISABLED` → `ACTIVE_NOT_APPROVED`
  → `ENGINE_UNAVAILABLE` before any row/spawn; injected fake adapter proves valid flow,
  budget, scope filtering, dedupe, report+gate, no retry on engine error/timeout.
- **Zero-leak**: raw API key / JWT / password values assembled at runtime never appear in
  engine output, adapter input, DB rows, `scan_report.json`, `manifest.json`, verdict row
  or API responses; `[REDACTED_*]` placeholders present; `assert_clean_text` passes.
- **Static invariants**: `SCHEMA_VERSION == 7`, ladder `1..7`, v7 table columns / checks /
  cascade FKs, `V2_KINDS` / `PROCESS_EVIDENCE_KINDS` / `MOBILE_TARGET_KINDS` unchanged, no
  scanner/subprocess/socket/http dependency or `knowledges/` copy in `app/security_scan` or
  `pyproject.toml`.

## AC coverage table

### F-082 — Scan Scope & Opt-in (`test_scan_scope_opt_in.py`)

| AC | Test | Status now |
|---|---|---|
| AC-1 | `test_f082_ac1_settings_keys_defaults_and_validation` | red (expected) |
| AC-2 | `test_f082_ac2_default_off_blocks_scans_with_zero_side_effects` | red (expected) |
| AC-3 | `test_f082_ac3_scope_origin_normalisation_upsert_and_typed_errors` | red (expected) |
| AC-4 | `test_f082_ac4_include_exclude_filter_and_invalid_pattern` | red (expected) |
| AC-5 | `test_f082_ac5_opt_in_gate_creates_scan_run_and_cascades` | red (expected) |
| AC-6 | `test_f082_ac6_schema_ipc_and_evidence_kinds_unchanged` | pass (invariant already true pre-dev; stays as guard) |

### F-083 — Passive Finding Engine (`test_passive_finding_engine.py`)

| AC | Test | Status now |
|---|---|---|
| AC-1 | `test_f083_ac1_passive_engine_zero_external_effects_and_deterministic` | red (expected) |
| AC-2 | `test_f083_ac2_finding_shape_and_severity_confidence_matrix` | red (expected) |
| AC-3 | `test_f083_ac3_scope_filter_include_exclude_origin_opt_in` | red (expected) |
| AC-4 | `test_f083_ac4_dedupe_key_deterministic_one_row_per_run` | red (expected) |
| AC-5 | `test_f083_ac5_scan_runs_budget_truncation_and_failed_status` | red (expected) |
| AC-6 | `test_f083_ac6_secrets_masked_never_raw_in_findings` | red (expected) |
| AC-7 | `test_f083_ac7_clean_fixture_zero_findings_and_violation_detected` | red (expected) |

### F-084 — Finding Gate & Evidence (`test_finding_gate_evidence.py`)

| AC | Test | Status now |
|---|---|---|
| AC-1 | `test_f084_ac1_scan_report_evidence_kind_hash_and_v2_kinds_unchanged` | red (expected) |
| AC-2 | `test_f084_ac2_tampered_or_missing_report_fails_closed_unknown` | red (expected) |
| AC-3 | `test_f084_ac3_fail_on_gate_overrides_pass_and_non_gate_stays` | red (expected) |
| AC-4 | `test_f084_ac4_gate_off_is_zero_delta` | red (expected) |
| AC-5 | `test_f084_ac5_missing_scan_or_report_unknown_preserves_fail_blocked` | red (expected) |
| AC-6 | `test_f084_ac6_latest_project_scan_verified_findings_closed_vocab` | red (expected) |
| AC-7 | `test_f084_ac7_secrets_masked_in_report_manifest_and_verdict` | red (expected) |

### F-085 — Active Scan Adapter (`test_active_scan_adapter.py`)

| AC | Test | Status now |
|---|---|---|
| AC-1 | `test_f085_ac1_double_lock_defaults_403_zero_active_rows_and_no_spawn` | red (expected) |
| AC-2 | `test_f085_ac2_adapter_contract_null_default_no_embedded_engine_deps` | red (expected) |
| AC-3 | `test_f085_ac3_approval_and_licence_lock_before_any_side_effect` | red (expected) |
| AC-4 | `test_f085_ac4_active_flow_reuses_scope_budget_dedupe_gate_report` | red (expected) |
| AC-5 | `test_f085_ac5_active_engine_receives_masked_data_no_raw_secret` | red (expected) |
| AC-6 | `test_f085_ac6_p7_locked_defaults_schema_and_v2_kinds_unchanged` | red (expected) |

## Test run result (this wave, expected red before developer wave)

Working directory: `services/agent-orchestrator`

```text
python -m pytest tests/test/test_scan_scope_opt_in.py \
  tests/test/test_passive_finding_engine.py \
  tests/test/test_finding_gate_evidence.py \
  tests/test/test_active_scan_adapter.py -q
```

Result: exit code 1 — **26 collected, 25 failed, 1 passed** in 1.66s (fresh run after
runtime-generated test tokens).

- 25 reds are the expected pre-implementation failure: `app.security_scan` does not exist
  yet (module import failure via `pytest.fail`, clean collection) or the security settings
  keys are not registered yet (`PUT /settings/security.scan.enabled` returns 422), or
  `CampaignService.__init__` does not accept `settings=` yet.
- 1 green: `test_f082_ac6_schema_ipc_and_evidence_kinds_unchanged` is a static invariant
  guard (`SCHEMA_VERSION == 7`, ladder `1..7`, `V2_KINDS` unchanged) that is already true
  before development and will fail if the developer adds a migration or changes the kinds.

Lint:

```text
python -m ruff check tests/test/test_scan_scope_opt_in.py \
  tests/test/test_passive_finding_engine.py \
  tests/test/test_finding_gate_evidence.py \
  tests/test/test_active_scan_adapter.py
```

Result: exit code 0 — `All checks passed!`.

## Known ambiguities and assumptions

1. **Design plan arrived mid-wave.** `design/00-design-plan.md` was absent when work began
   and appeared while files were being written. The oracle was aligned to it: package
   `app/security_scan` with modules `errors/settings/scope/store/matrix/dedupe/engine/
   passive/report/gate/active/service`; `PassiveFindingEngine.evaluate(obs, scope_origin)`;
   `tier_for`; `dedupe_key`; `run_passive_scan(conn, scan_run_id, settings=..., candidates=...)`;
   `SecurityScanService(conn, *, settings=, evidence_store=, active_adapter=,
   active_approval=)` with `begin_scan`; `report.record_scan_report(conn, scan_run_id, *,
   evidence_store=, settings=)` / `verify_scan_report`; `gate.evaluate_project_scan_gate`;
   `active.ActiveScanAdapter` / `NullActiveScanAdapter` / `ActiveScanApproval` /
   `run_active_scan`; `CampaignService(..., settings=...)`.
2. **Non-string include/exclude patterns (F-082 AC-4).** Per design D-3 / R-3 the generic
   M-015 PUT accepts the mixed list and the module raises `ScanError('INVALID_ARGS',
   http_status=422)` at scan start. The test asserts that: PUT 200, then
   `settings.read_patterns(...)` raises `INVALID_ARGS` with `http_status == 422`, and the
   include/exclude scope filter behaviour is asserted through `ScopeFilter.matches_url`.
3. **Active approval seam (F-085 AC-3).** Approval/licence are a caller/DI seam, not an HTTP
   body: `ActiveScanApproval(engine_name, engine_version, licence_verified, approved_by,
   approved_at, decision_ref)` passed to the service together with an injected
   `ActiveScanAdapter`. HTTP active requests without injected adapter/approval are rejected
   `ACTIVE_NOT_APPROVED` (403) or `ENGINE_UNAVAILABLE` (503), matching AC-3's either/or.
4. **Network entry shape.** Active candidates are supplied through the 5-key
   `normalize_network` entry shape (`method,url,status,resource_type,started_at`) as the
   design's `run_active_scan(..., network_entries=...)` seam.
5. **Report path (OD-2 default).** `scan_report` evidence is pinned at
   `<evidence_root>/<project_id>/<scan_run_id>/scan/scan_report.json` with `manifest.json`
   in the same directory, kind `scan_report`.
6. **F-083 AC-6 secret candidates and bearer token.** Test bearer tokens and raw secret
   values (API key, JWT, password) are generated at runtime with `secrets.token_urlsafe`
   so no literal credential assignment appears in test source (secret_scan gate clean);
   the tests assert the raw value never appears and `[REDACTED_*]` does.
7. **Brief `## Testing Strategy` sections — deferred documentation item (not an oracle
   defect).** This seat's edit grants cover `services/agent-orchestrator/tests/**` and
   `docs/modules/M-024-security-dast/qa/**` only; edits to
   `docs/modules/M-024-security-dast/_features/**/feature-brief.md` are refused by the
   permission firewall, and the business-analyst / orchestrator grants do not cover the
   remaining feature briefs either. Current state:
   - **F-082** — applied (business-analyst wrote the Testing Strategy text into
     `F-082-scan-scope-opt-in/feature-brief.md`, verified on disk at line 94).
   - **F-083, F-084, F-085** — **deferred**: the brief files still contain
     `(populated by qa stage)`. The verbatim, ready-to-paste Testing Strategy text for
     these three briefs is preserved in the Appendix below; the appendix is the durable
     record.
   Deferred item owner: the seat that next holds the `_features/**/feature-brief.md` write
   grant, or the release note / documentation owner. The oracle itself (tests, acceptance
   map, this report) is complete without these documentation copies.

## Appendix — Testing Strategy text for the 4 feature briefs (apply to `## Testing Strategy`)

### F-082-scan-scope-opt-in/feature-brief.md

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

### F-083-passive-finding-engine/feature-brief.md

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

### F-084-finding-gate-evidence/feature-brief.md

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

### F-085-active-scan-adapter/feature-brief.md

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
