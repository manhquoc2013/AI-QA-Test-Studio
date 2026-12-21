---
module-id: M-024
stage: engineering-qa-engineer-wave-2
output: qa-report-w2
verdict: Pass
generated-at: 2026-12-21T03:55:00Z
acceptance-map: docs/modules/M-024-security-dast/qa/acceptance-map.json
revision: 5e8c6c9a8a3149784ff41fd16b35ebd852c56ff8
sources:
  - docs/modules/M-024-security-dast/ba/00-lean-spec.md
  - docs/modules/M-024-security-dast/_features/F-082-scan-scope-opt-in/feature-brief.md
  - docs/modules/M-024-security-dast/_features/F-083-passive-finding-engine/feature-brief.md
  - docs/modules/M-024-security-dast/_features/F-084-finding-gate-evidence/feature-brief.md
  - docs/modules/M-024-security-dast/_features/F-085-active-scan-adapter/feature-brief.md
  - docs/modules/M-024-security-dast/design/00-design-plan.md
  - docs/modules/M-024-security-dast/security/03-threat-model.md
  - docs/modules/M-024-security-dast/security/06-security-review.md
  - docs/modules/M-024-security-dast/dev/05-dev-w1-security-dast.md
  - docs/modules/M-024-security-dast/qa/07-qa-report-w1.md
  - docs/modules/M-024-security-dast/qa/acceptance-map.json
---

# M-024 — QA Wave 2 Validation Report: Web Security Testing (DAST)

Validation of the handed-over post-rework candidate revision
`5e8c6c9a8a3149784ff41fd16b35ebd852c56ff8` (`chore(candidate): M-024 validation candidate`).
All 26 acceptance cases in `qa/acceptance-map.json` (F-082: 6, F-083: 7, F-084: 7, F-085: 6),
the 8 declared regression suites, lint and layer invariants were executed fresh on this revision;
no case relied on an earlier receipt. Verdict: **Pass**.

## Rework delta covered (`5110e450..5e8c6c9a`)

The preceding wave-2 report was anchored on `5110e450`; the candidate was re-cut after rework. The
delta was inspected and is covered by the suite run below:

- MF-4 path canonicalisation: `app/security_scan/scope.py` (`canonicalize_path`,
  `canonicalize_url_path`), `passive.py` canonical observation, `active.py` `_mask_observation`.
  New oracle assertions: `test_passive_finding_engine.py:321-341` (`/api/%2e%2e/admin/users`,
  `/api/../admin/users`, `//admin/users`, `/api/%2e%2e%2fadmin/users` → excluded, 0 findings);
  `test_active_scan_adapter.py:542-588` (excluded candidates never reach the adapter).
- MF-6 gate exception → `UNKNOWN`: `app/campaigns/service.py` `_scan_gate_decision` wraps
  `is_gate_active`/`evaluate_project_scan_gate`; a raising gate under an active setting yields
  `FindingGateDecision("UNKNOWN", …)`. New oracle: `test_finding_gate_evidence.py:610-626`
  (`status()` pass 0 / unknown 1, recorded verdict `UNKNOWN`).
- B1 report recording from `run_scan` incl. HTTP `POST /security/scans`: new oracle
  `test_finding_gate_evidence.py:628-671` (HTTP scan run writes a verifiable `scan_report`).
- R1/R4 in `service.py`: include/exclude patterns validated in `begin_scan` before insert;
  `run_scan` requires `status=="running"` and marks a still-running row `failed` on exception.
- `migrations.py`, `ipc.schema.json` and Rust crates untouched (`git diff 5110e450..HEAD` shows
  no delta in those paths).

## Executed commands and results (all on revision `5e8c6c9a`)

Working tree at run time: `services/agent-orchestrator` and
`docs/modules/M-024-security-dast/qa/acceptance-map.json` clean vs. HEAD; only engine-managed
`docs/intel/**` and `docs/modules/M-024-security-dast/_state.md` were modified/untracked — no
code, test or artifact under validation differed from the revision.

### 1. Acceptance suite — 26 AC tests

Working directory: `services/agent-orchestrator`

```text
python -m pytest tests/test/test_scan_scope_opt_in.py \
  tests/test/test_passive_finding_engine.py \
  tests/test/test_finding_gate_evidence.py \
  tests/test/test_active_scan_adapter.py -q
```

Result: **exit 0 — 26 passed in 4.32s** (26 collected, 0 failed, 0 skipped, 0 errors).
Receipt: `run_call_00_ET_7guWFDq3Z43n6C5E23pu1817`.

### 2. Regression suites — 8 files

Working directory: `services/agent-orchestrator`

```text
python -m pytest tests/test/test_context_compression.py \
  tests/test/test_f052_campaign_lifecycle.py \
  tests/test/test_campaign_evidence_root_binding.py \
  tests/test/test_f047_evidence_v2.py \
  tests/test/test_settings_registry.py \
  tests/test/test_settings_api.py \
  tests/test/test_migration_ladder_projects.py \
  tests/test/test_target_adapter_core.py -q
```

Result: **exit 0 — 104 passed in 32.11s** (104 collected, 0 failed, 0 skipped, 0 errors).
Receipt: `run_call_00_cvt03rqbYKMhIQrsDrlX1630`.

Coverage of the regression set: settings registry/API (`SECURITY_SETTING_KEYS` merged without
`DEFAULT_SETTING_KEYS` change), campaign lifecycle and evidence-root binding, evidence v2 kinds
(`V2_KINDS` unchanged), migration ladder (`SCHEMA_VERSION=7`, no new migration), target adapter
core, context compression (F-080 shipped-key invariant updated in wave 1 for the five
`security.scan.*` keys).

### 3. Lint (ruff)

Working directory: `services/agent-orchestrator`

```text
python -m ruff check app tests
```

Result: **exit 0 — `All checks passed!`**

### 4. Layer invariants

Working directory: workspace root

```text
python scripts/check_layers.py
```

Result: **exit 0 — `check_layers: OK — 169 file(s) scanned, imports clean`**

No separate typecheck gate is declared for `services/agent-orchestrator` (per brief "Project
shape"); build/lint are covered by ruff + `check_layers.py`.

## Acceptance-map consistency

- `qa/acceptance-map.json` holds exactly 26 entries, one per AC, 1:1 with the 26 executed tests:
  F-082 AC-1..6 → `test_scan_scope_opt_in.py`; F-083 AC-1..7 → `test_passive_finding_engine.py`;
  F-084 AC-1..7 → `test_finding_gate_evidence.py`; F-085 AC-1..6 → `test_active_scan_adapter.py`.
- Every test in the acceptance suite passed on the current revision; all 26 entries retain
  `status: pass` with the executed evidence above.

## AC pass table

### F-082 — Scan Scope & Opt-in (`tests/test/test_scan_scope_opt_in.py`, 6 passed)

| AC | Test | Status |
|---|---|---|
| F-082-AC-1 | `test_f082_ac1_settings_keys_defaults_and_validation` | pass |
| F-082-AC-2 | `test_f082_ac2_default_off_blocks_scans_with_zero_side_effects` | pass |
| F-082-AC-3 | `test_f082_ac3_scope_origin_normalisation_upsert_and_typed_errors` | pass |
| F-082-AC-4 | `test_f082_ac4_include_exclude_filter_and_invalid_pattern` | pass |
| F-082-AC-5 | `test_f082_ac5_opt_in_gate_creates_scan_run_and_cascades` | pass |
| F-082-AC-6 | `test_f082_ac6_schema_ipc_and_evidence_kinds_unchanged` | pass |

### F-083 — Passive Finding Engine (`tests/test/test_passive_finding_engine.py`, 7 passed)

| AC | Test | Status |
|---|---|---|
| F-083-AC-1 | `test_f083_ac1_passive_engine_zero_external_effects_and_deterministic` | pass |
| F-083-AC-2 | `test_f083_ac2_finding_shape_and_severity_confidence_matrix` | pass |
| F-083-AC-3 | `test_f083_ac3_scope_filter_include_exclude_origin_opt_in` | pass (incl. MF-4 canonical-path exclusions, L321-341) |
| F-083-AC-4 | `test_f083_ac4_dedupe_key_deterministic_one_row_per_run` | pass |
| F-083-AC-5 | `test_f083_ac5_scan_runs_budget_truncation_and_failed_status` | pass |
| F-083-AC-6 | `test_f083_ac6_secrets_masked_never_raw_in_findings` | pass |
| F-083-AC-7 | `test_f083_ac7_clean_fixture_zero_findings_and_violation_detected` | pass |

### F-084 — Finding Gate & Evidence (`tests/test/test_finding_gate_evidence.py`, 7 passed)

| AC | Test | Status |
|---|---|---|
| F-084-AC-1 | `test_f084_ac1_scan_report_evidence_kind_hash_and_v2_kinds_unchanged` | pass |
| F-084-AC-2 | `test_f084_ac2_tampered_or_missing_report_fails_closed_unknown` | pass |
| F-084-AC-3 | `test_f084_ac3_fail_on_gate_overrides_pass_and_non_gate_stays` | pass |
| F-084-AC-4 | `test_f084_ac4_gate_off_is_zero_delta` | pass |
| F-084-AC-5 | `test_f084_ac5_missing_scan_or_report_unknown_preserves_fail_blocked` | pass |
| F-084-AC-6 | `test_f084_ac6_latest_project_scan_verified_findings_closed_vocab` | pass (incl. MF-6 gate exception → UNKNOWN, L610-626; B1 HTTP POST /security/scans report, L628-671) |
| F-084-AC-7 | `test_f084_ac7_secrets_masked_in_report_manifest_and_verdict` | pass |

### F-085 — Active Scan Adapter (`tests/test/test_active_scan_adapter.py`, 6 passed)

| AC | Test | Status |
|---|---|---|
| F-085-AC-1 | `test_f085_ac1_double_lock_defaults_403_zero_active_rows_and_no_spawn` | pass |
| F-085-AC-2 | `test_f085_ac2_adapter_contract_null_default_no_embedded_engine_deps` | pass |
| F-085-AC-3 | `test_f085_ac3_approval_and_licence_lock_before_any_side_effect` | pass |
| F-085-AC-4 | `test_f085_ac4_active_flow_reuses_scope_budget_dedupe_gate_report` | pass (incl. MF-4 canonical excluded candidates, L542-588) |
| F-085-AC-5 | `test_f085_ac5_active_engine_receives_masked_data_no_raw_secret` | pass |
| F-085-AC-6 | `test_f085_ac6_p7_locked_defaults_schema_and_v2_kinds_unchanged` | pass |

All 26 AC tests carry `status: pass`; suite exit 0, 26/26.

## Residual risks and non-blocking notes

- **R-1 (owner: M-013 / software-project-manager) — gate inert in production callers.** Production
  callers `app/agents/runner_healer.py:137` and `app/cli/campaign_run.py:266` construct
  `CampaignService(repo, evidence_root=...)` without `settings=`; the additive kwarg means the
  finding gate is inert until one of them passes the app's settings store. Outside M-024's write
  grant; AC-4 "zero delta" is asserted for the additive contract as designed.
- **R-2 (owner: product owner + security auditor) — design-default thresholds.** OD-2/OD-3 values
  (`fail_on` enum, include/exclude names, 12-cell severity×confidence matrix, run status set,
  `DEFAULT_SCAN_BUDGET=200`, report path under `scan/`, `ActiveScanApproval` shape) are design
  defaults because the P7 appendix is absent; overturning one touches constants only.
- **R-2a (owner: backend-developer, low) — no upper bound on `include`/`exclude` pattern length or
  `budget` value** (security review F3 partial); candidates are bounded by observed metadata.
- **R-2d (owner: backend-developer, low) — `canonicalize_path` decodes ≤8 nested percent-encoding
  rounds**; deeper encodings could leave a `%2e` residue for an adapter that decodes further.
- **R-3 (owner: qa-engineer / next brief writer) — brief Testing Strategy placeholders.** F-083,
  F-084 and F-085 `feature-brief.md` files still read `(populated by qa stage)`; verbatim text is
  preserved in the Appendix of `qa/07-qa-report-w1.md`. Documentation only, not an oracle defect.
- **R-4 (owner: M-015) — include/exclude element validation timing.** Non-string pattern elements
  are accepted by `PUT /settings` (M-015 list validator) and refused at scan start with `422
  INVALID_ARGS`; matches design D-3/R-3 and AC-4 as tested.
- **Environment note (win32).** External-effect guards allow loopback `socket.connect`
  (`127.0.0.1` / `::1` / `localhost`) so the asyncio `ProactorEventLoop` self-pipe works; every
  non-loopback connect, subprocess and `urllib.request.urlopen` call is still blocked and asserted
  zero. No weakening of the zero-outbound claim.
- **Migration/IPC.** `migrations.py`, `ipc.schema.json`, Rust crates and `V2_KINDS` unchanged
  (`SCHEMA_VERSION=7`, ladder 1..7), confirmed green by AC-6 (F-082, F-085), `test_f047_evidence_v2.py`
  and `test_migration_ladder_projects.py`.
- **Stale reports.** `dev/05-dev-w1-security-dast.md` and `qa/07-qa-report-w1.md` remain the wave-1
  artifacts; this report supersedes their run counts for the validation revision. The earlier
  wave-2 run (`5110e450`) is superseded by this run.

## Verdict

**Pass** — 26/26 acceptance cases green, 104/104 regressions green, `ruff check app tests` exit 0,
`check_layers.py` exit 0 (169 files), on revision `5e8c6c9a8a3149784ff41fd16b35ebd852c56ff8`.
