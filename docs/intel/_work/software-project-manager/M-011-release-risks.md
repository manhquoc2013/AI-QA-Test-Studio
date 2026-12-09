# M-011 Artifact Generation — release risks and open items (PM record)

Release revision: `a8c2a85d1dbd5e9727d2bbb980dd2d1d8ddc7188` (source revision `9086b9a98`; `2cec3c13b`/`a8c2a85d1` are docs+oracle commits).
Recorded 2026-12-09 by the M-011 orchestrator (software-project-manager, tab-04b43a2423b0ac8f). The engine-owned
`docs/modules/M-011-artifact-generation/release/10-release-note.md` is outside this seat's write grant; fold this file into it.

## Release gate evidence

- Module white-box gate `ai-kit-gate --scope white_box --module M-011` — **green, 50 passed / 0 failed / 0 skipped**, run twice by the evidence auditor
  (2026-12-09T07:30:42.815Z "50 passed in 25.83s"; 07:33:17.418Z "50 passed in 19.02s"; receipt merged into `_evidence.json`, input revision `inputs-git:ac534b31…`).
- QA wave 2 at the handed-over revision: `48 passed` (`run_call_00_Eqnu3u0uwiXTOldTKnbR7956`); after the two added security/class-bind nodes: `50 passed`
  (`run_call_00_rjUr3FFXtCI5SS8IGD5l6049`). M-006 regression trio `56 passed` (`run_call_00_Lq4QTsCSttxAgqyZIDlg2396`). `python scripts/check_layers.py` exit 0.
- Declared suite: `docs/intel/_gates.json` → `white_box_scopes.M-011` (8 oracle files). The stale global row
  `pytest services/agent-orchestrator/tests/acceptance/test_f027_project_lifecycle.py` (M-009 relocation) was retired in `2903f2557` so bounded runs are possible.

## Unfiltered white-box run — NOT completed (tool ceiling), plus a real cross-module red

`ai-kit-gate --scope white_box` (no `--module`) exceeded the 120 s tool timeout twice (killed at 120 s, 23 commands). Its partial diagnostics
(2026-12-09T07:39:22.725Z) recorded two **real** failures, both outside M-011 and **not fixed here**:

1. `pytest services/agent-orchestrator/tests/test/api/test_ws_bridge.py` → `test_healthz_is_200_json` asserts `app.state.schema_version == 1`, actual `2`.
2. `pytest services/agent-orchestrator/tests/test/acceptance/test_f027_migration_rollback.py` → `test_a_retry_after_a_crash_rebuilds_the_real_task_steps_schema`
   asserts `migrations.SCHEMA_VERSION == 1`, actual `2`.

Cause: M-010's merged `_v2_site_model` ladder raises `SCHEMA_VERSION` to 2 while these M-009 acceptance tests hard-code 1. **Owner: M-009/M-010 (migration reconciliation).**
The interrupted run also left `docs/modules/M-009-runtime-platform/_features/F-028-orchestrator-dag/_evidence.json.*.tmp` and modified `_evidence.json` diagnostics for M-001..M-010
(top-level `white_box` flags unchanged — verified `true` in `docs/modules/M-001-foundation/_evidence.json`).

## Open risks (accepted, each with an owner)

- A1 — M-010 module owner: unbounded verbatim crawled text stored in SiteModel; M-010 T5/T6 source caps.
- A2 — software-project-manager: unencrypted SQLite/artifacts at rest under one OS account; generated tests may be committed.
- A3 — M-013 owner (release/evidence auditor co-signs): runner environment for generated tests, `httpx` declared dev-only, no SBOM/advisory feed/git-history scan.
- A5 — WO-gen-api + M-010 T2 owner: unlabelled secret-shaped strings inside HAR schema text.
- Generated-suite execution is proven against stubs: AC-23/24 run the 50 generated scripts in a real pytest subprocess with a stub `playwright.sync_api` and a stub `pages`
  app (Playwright not installed). `pages` importability under a real pytest rootdir and a real browser run are unproven.
- Python lint/typecheck unverified: `ruff` and a typechecker are absent for `services/agent-orchestrator`; `python -m compileall` + `check_layers` pass. Owner: CI.
- Low × rare: `safe_segment(flow_id, max_len=40)` can collide for two lossless flow ids sharing a 40-character prefix (foreign locators; loud failure, never a silent pass).

## Recommendations (non-blocking, from security review + code review + evidence audit)

- R1 (solution-designer): `bind_report` shape/reason vocabulary diverges from design D2 — `api_test.py:237-285` emits `schema_version` (not `schema`), a float `threshold`,
  reasons `unbound_skip|assertion_shortfall|dangling_requirement_ref`.
- R2 (analyst/designer): `coverage.json` hardcodes `duplicate_targets_dropped: 0` against D4's `n`; measured coverage 35.7143 % (50/140; 70 `field_rule` + 10 `api_op` MISSING).
  No AC/gate sets a coverage floor (R-3).
- R3 (backend-developer): dead `REASONS` tuple (omits `unbound_only`), unused `site_signature`, `check_volume` alias.
- ATTR-SHADOW (Low, backend-developer): `pom_codegen.py:137-141` folds a crawled label to `self.{attr}` without reserving `page`/`goto` (a label "Page"/"Goto" makes
  `self.page.goto` raise `AttributeError`) — suffix on collision, keep the AC-20 golden byte-identical.
- A4-STALE (solution-designer/security): `security/03-threat-model.md:43` still lists A4 (`generate_page_object` raw splice) as accepted; S1-PO closed it — rewrite the row.
- Evidence-auditor M1/M2: the three textual `pytest.skip` occurrences are assertions on emitted text (invocations 0, gate skip 0); a few tautological sub-assertions inside
  passing nodes are non-deciding (each AC's real assertion is elsewhere).
