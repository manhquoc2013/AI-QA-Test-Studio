---
stage: engineering-qa-engineer-wave-2
status: complete
verdict: Pass
confidence: high
module: M-027
module-name: "Skill Catalog & Evidence Diagrams"
features: [F-091, F-092]
revision: 19d224950210b83f3d5bd0bd8477b1f3ae564806 (lane working tree)
triage: TRI-1797654123378-5df2
report-version: 1
generated: 2026-12-19
---

# M-027 — Wave-2 validation report (Skill Catalog & Evidence Diagrams)

## 1. Scope, inputs and validated tree

- **Success criteria for this stage:** `qa/07-qa-report-w2.md` written through `write_artifact`; every owned check ran with real output; current receipts for the assigned acceptance cases on the handed-over revision; write the validation report.
- **Inputs read:** `module-brief.md`, `ba/00-lean-spec.md`, `_features/F-091-skill-catalog-progressive/feature-brief.md`, `_features/F-092-report-diagrams/feature-brief.md`, `dev/05-dev-w1-skill-catalog-diagrams.md`, `security/06-security-review.md`, `docs/intel/_intake/TRI-1797654123378-5df2.json`, both owned test files, and the changed app files listed below.
- **Handed-over revision:** HEAD `19d224950210b83f3d5bd0bd8477b1f3ae564806` plus the lane working tree (M-027 is not yet committed). Validated product diff: `app/skills/selection.py`, `app/extensions/skills/registry.py`, `app/extensions/manifest.py`, `app/api/skills_catalog_router.py` (new), `app/api/server.py` (+2 lines), `app/evidence/report.py`, `app/evidence/campaign_report.py`. Validated test files: `tests/test/test_skill_catalog_budget.py`, `tests/test/test_report_diagram.py`. Working tree product/test files were unchanged between the test runs and this report (`git status --porcelain`).
- **Write boundary honoured:** this seat wrote `docs/modules/M-027-skill-catalog-diagrams/qa/07-qa-report-w2.md` (via `write_artifact`), `docs/modules/M-027-skill-catalog-diagrams/qa/acceptance-map.json` (10 entries, AC-1..AC-10) and a disposable probe in the session scratch directory; in the gate rework it also declared the M-027 bounded white-box commands through `ai-kit-gate`, which updated `docs/intel/_gates.json` (`white_box_scopes.M-027`). No production code or test file, `_state.md`, design or BA artifact was edited.
- **Acceptance map:** `qa/acceptance-map.json` lists one entry per AC-1..AC-10 with `feature` (F-091 for AC-1..AC-5, F-092 for AC-6..AC-10), the exact test file under `services/agent-orchestrator/tests/test/`, the exact pytest `test_name`, `status: "pass"`, receipt `run_call_00_Qh0ooOCNmdbvtChP6tD01262`, and the asserted check. All 10 map entries resolve to real passing tests in the 17-test pair run (extra tests in that run: AC-1 merge test, AC-3 parametrization over 6 fields, AC-5 mapping route test).
- **No rendered-UI claim is made.** F-092's criteria are HTML/SVG markup, byte-determinism, size and timing properties; they name no viewport or colour scheme, so browser capture receipts do not apply and none is claimed. Verification is on the rendered HTML/SVG string and the written file bytes.

## 2. Fresh command receipts (all on the validated tree)

| # | Command (cwd) | Exit | Deciding output | Receipt |
|---|---|---|---|---|
| 1 | `pytest tests/test/test_skill_catalog_budget.py tests/test/test_report_diagram.py -q` (`services/agent-orchestrator`) via `test_runner` | 0 | `17 passed, 17 total` (`17 passed in 1.28s`) | `run_call_00_Qh0ooOCNmdbvtChP6tD01262` |
| 2 | `python -m pytest tests/test/test_skill_catalog_budget.py tests/test/test_report_diagram.py -q` (`services/agent-orchestrator`) — exact verify command | 0 | `17 passed in 1.18s` | bash run |
| 3 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` | lint run |
| 4 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 142 file(s) scanned, imports clean` | bash run |
| 5 | `pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` — F-069 AC-12..17 regression | 0 | `9 passed, 9 total` (`0.75s`) | `run_call_00_OnctNaN2TJ4QsMgmAbuM7872` |
| 6 | `pytest tests/test/test_campaign_report.py tests/test/test_f047_evidence_v2.py tests/test/test_f045_runner_healer.py -q` — report/evidence regressions (BR-10) | 0 | `25 passed, 25 total` (`7.66s`) | `run_call_01_tzLHJKkdMGnMqMaGEy5B5150` |
| 7 | `pytest tests/test/acceptance/test_f069_skill_selection_runtime.py tests/test/test_campaign_report.py tests/test/test_f047_evidence_v2.py tests/test/test_ext_manifest.py tests/test/test_ext_skill_registry.py tests/test/test_builtin_skills_wired.py -q` — combined regression sweep | 0 | `37 passed, 37 total` (`1.18s`) | `run_call_00_GylEP47QuiQxgAvXhNjm9670` |

Test counts are real passes (17/17, 9/9, 25/25, 37/37), not an empty suite. `typecheck: NONE` for this Python slice; `scripts/test-all.ps1` is the project-level gate and was not re-run by this stage (see assumptions).

### 2.1 Gate rework — bounded white-box scope declared for M-027

The stage gate refused the first Pass with `white_box_suite · white-box-suite-incomplete · affected-tests-empty` (triage derived no bounded affected-test scope for M-027). Fixed with the gate tool's typed op on 2026-12-19:

- Command: `ai-kit-gate --declare white_box --module M-027 <cmd> …` → exit 0; `entity_scope: "M-027"`; both commands added to `white_box_scopes.M-027` in `docs/intel/_gates.json` (declared through the tool, not hand-edited; file applies to the lane, commit alongside the change when the lane is merged).
- Declared bounded commands and fresh root-cwd receipts:
  - `pytest services/agent-orchestrator/tests/test/test_skill_catalog_budget.py services/agent-orchestrator/tests/test/test_report_diagram.py` → **17 passed, 17 total** (`17 passed in 1.08s`), exit 0, receipt `run_call_00_iSbUmww6K5MgjUm8MdRi6328`.
  - `pytest services/agent-orchestrator/tests/test/acceptance/test_f069_skill_selection_runtime.py services/agent-orchestrator/tests/test/test_campaign_report.py services/agent-orchestrator/tests/test/test_f047_evidence_v2.py services/agent-orchestrator/tests/test/test_ext_manifest.py services/agent-orchestrator/tests/test/test_ext_skill_registry.py services/agent-orchestrator/tests/test/test_builtin_skills_wired.py` → **37 passed, 37 total** (`37 passed in 1.21s`), exit 0, receipt `run_call_01_HNK9jpewHpr5lvIqv7L65466`.
- Preflight after the declaration: `ai-kit verify --as-gate --module M-027` → exit 0, `would_pass: true`, `blocking_findings: []`; `white_box_suite` findings 0 with `skipped: "deferred-to-pass"` (the suite runs at stage record). The two `tests_call_production` items are advisory only (test files import the production package under test, expected for acceptance oracles).
- No product or test file changed in this rework; the previously recorded 17-test pair result is reproduced by the declared root-cwd command above.

## 3. Acceptance-criteria validation (F-091 AC-1..AC-5, F-092 AC-6..AC-10)

Every Then clause of every AC is machine-checked; each AC has a fresh passing receipt on this revision (row 1/2 of §2) plus the independent probe in §4. No open `uat_checks` item needed.

| AC | What is asserted | Oracle (test, line) | Independent probe evidence | Result |
|---|---|---|---|---|
| **AC-1** (F-091) | 100-skill catalog serialized deterministically; each skill ≤30 tokens by a deterministic estimator; no `prompt`/`instructions` body in serialized line; metadata rows allowlisted | `test_skill_catalog_budget.py:87` `test_f091_ac1_catalog_is_metadata_only_and_within_30_tokens_per_skill` + `:122` `..._merges_builtin_and_mapping_pack` (builtin + `mappings/*.json`, sorted, absent mappings dir degrades to builtin only) | Probe on 100 generated manifests (long description, `requires.mcp`, `when`, 400-char prompt): 100 lines, **max chars 120**, **max tokens 30**, body marker absent, reversed input byte-identical | Pass |
| **AC-2** (F-091) | Full body only for `selected` skills in `prompt`; rejected/unselected body never appears; `tokens_charged ≤ Σ token_budget` of selected; trace carries `selected`/`rejected`/`tokens_charged` | `test_skill_catalog_budget.py:164` `test_f091_ac2_body_only_for_selected_and_charge_within_budget_sum` (`select` + `prepare` + `trace_for`; GAMMA `budget_exceeded` body absent) | Boundary probe: `charge == token_budget` (250/250) **selected**; `charge == token_budget + 1` (251) rejected with `budget_exceeded`; rejected body absent from prompt; `charge ≤ Σ token_budget` holds | Pass |
| **AC-3** (F-091) | Executable field (`command`, `script`, `exec`, `entrypoint`, `args`, `hooks`) refused at `parse_manifest`/`parse_skill_metadata` with typed `ManifestInvalid`, `reason_code` in closed `REASON_CODES` (`schema_invalid`), 0 spawn | `test_skill_catalog_budget.py:221` `test_f091_ac3_executable_field_is_refused_as_manifest_invalid_without_spawn` — parametrized over all 6 members of `EXECUTABLE_FIELDS`, with `subprocess.*`/`os.*` spawn functions spied; `:334` mapping-with-executable refused by route as 422 `manifest_invalid`/`schema_invalid` | Probe: `parse_skill_metadata` with `command` raises `ManifestInvalid` `schema_invalid`, `field="command"`; `EXECUTABLE_FIELDS` read at `manifest.py:73-75`, refusal runs before model build at `manifest.py:360-368,375,425-426` | Pass |
| **AC-4** (F-091) | Closed reason set `{when_not_matched, mcp_not_healthy, budget_exceeded, unknown_skill}` unchanged; gate order `when → requires.mcp → token_budget`; one first-failing reason per candidate; trace complete | `test_skill_catalog_budget.py:257` `test_f091_ac4_f069_reason_codes_and_gate_order_unchanged` — S-WHEN violates all three gates → `when_not_matched`; S-MCP violates two → `mcp_not_healthy`; S-BUDGET → `budget_exceeded`; S-MISSING → `unknown_skill` | Regression receipt run 5: `test_f069_skill_selection_runtime.py` (M-019 F-069 acceptance AC-12..17) **9/9 passed** on this tree | Pass |
| **AC-5** (F-091) | `GET /skills/catalog`: (a) missing/wrong token → 401 before any catalog read; (b) valid token → 200 with metadata-only JSON, no body, no non-metadata field | `test_skill_catalog_budget.py:303` `test_f091_ac5_catalog_route_requires_token_then_returns_metadata_only` (monkeypatched loader raises if called on 401; allowlist `CATALOG_FIELDS`; builtin body phrase `"Trước khi báo pass"` absent; response deterministic) + `:334` mapping refusal | Probe via `TestClient`: no token **401**, wrong token **401**, valid token **200**, 7 builtin rows, row keys `['description','id','name','requires','token_budget','version']` ⊆ `CATALOG_FIELDS`, no body field | Pass |
| **AC-6** (F-092) | One self-contained HTML file; 0 external URL (`http://`/`https://`/`//host`/`javascript:`); CSP meta retains base `default-src 'none'` with no script/remote directive; screenshot stays `data:` URI | `test_report_diagram.py:125` `test_f092_ac6_single_html_without_external_assets_and_base_csp` — campaign and bundle pages: one `<!DOCTYPE html>`, `</html>` end, `CSP` exact (`report.py:18` = `default-src 'none'; img-src data:; style-src 'unsafe-inline'`), no `script-src`, no `http(s)://`, no `javascript:`, no `on*=` attr, `src`/`href` values not `//`/remote, whitelist; bundle keeps `data:image/png;base64,` | Probe: CSP equals `default-src 'none'; img-src data:; style-src 'unsafe-inline'` (OD-5 default retained, no scripting/remote grant); 50-case page contains no `http://`/`https://` | Pass |
| **AC-7** (F-092) | Hostile labels become XML-escaped literal text; SVG uses only `svg`/`rect`/`path`/`text`; 0 `<script>`, 0 `on*` attr, 0 `<foreignObject>`, 0 `href`/`xlink:href`; payload never becomes tag/attribute | `test_report_diagram.py:172` `test_f092_ac7_hostile_labels_are_escaped_text_and_svg_stays_in_whitelist` — hostile string with `<script>`, `&`, `"`, `'`, `onclick=`, `href=`, URL, `<foreignObject>` fed to duration, bundle and full campaign; whitelist/attr allowlist + escaped-literal assertions; URL survives only as text, never inside a tag | Probe: hostile label rendered through duration/bundle/status diagrams → tag set `['rect','svg','text']` subset of allowed 4, no `<script>`, no `foreignObject`, no `href` attr, escaped entities present | Pass |
| **AC-8** (F-092) | Golden snapshots pinned byte-for-byte; two renders of same input byte-identical; dict key reorder changes nothing; no timestamp/random in SVG | `test_report_diagram.py:227` `test_f092_ac8_golden_diagrams_and_full_page_determinism` — `GOLDEN_STATUS`/`GOLDEN_DURATION`/`GOLDEN_BUNDLE` (`:39-71`), full 4-case page render twice + reversed key order identical, golden duration embedded in page, bundle twice identical | Probe: 50-case campaign rendered twice → byte-identical `True` | Pass |
| **AC-9** (F-092) | 50-case campaign renders in ≤200 ms (pure render, no disk I/O) with both diagrams; `campaign-report.html` ≤200 KB (≤204,800 B) | `test_report_diagram.py:303` `test_f092_ac9_fifty_case_campaign_is_fast_and_small` — pre-warmed render timed ≤0.2 s; 2 SVG blocks + whitelist; written file size ≤204,800 B and equals HTML byte length | Probe (5 warm runs, 50 cases): **17.72 / 18.04 / 17.94 / 19.09 / 19.49 ms** (max **19.49 ms**, ~10× margin); written file **18,804 B** (~10.9× under cap); 2 SVG blocks; no temp leftovers | Pass |
| **AC-10** (F-092) | Empty campaign/bundle: valid HTML, existing content kept, no exception, no broken/empty SVG; `write` atomic with no temp residue; summary JSON intact | `test_report_diagram.py:330` `test_f092_ac10_empty_input_renders_valid_page_without_svg` — `{}` summary: one doctype, valid close, `"Không có case"` text, no `<svg`, base CSP; `write` leaves no `.tmp-report-*`/`*.part`; `campaign-summary.json` counts total 0, `cases`/`failures` empty; empty bundle valid + no `<svg` | Probe: empty summary → valid HTML, no `<svg`, `"Không có case"` present; `campaign_report.write` left no temp files; `_atomic_write` temp-then-`os.replace` confirmed at `campaign_report.py:138-144` | Pass |

### Boundary / technique notes
- **AC-1** hits the exact 30-token / 120-char boundary with 100 manifests of mixed long/short descriptions and optional `when`/`requires`; input order reversal checks determinism.
- **AC-2** exercises both `select` and `prepare`, and the probe adds the inclusive budget boundary (`charge == cap` accepted, `cap + 1` rejected).
- **AC-3** is a full decision-table row per member of `EXECUTABLE_FIELDS` (6) at both the manifest edge and the mapping edge, with spawn spies armed during the refusal.
- **AC-4** uses multi-violation candidates so the first-gate reason proves gate precedence, not just individual reasons.
- **AC-6/7** combine URL/CSP boundary checks with an injection payload across all three diagram entry points and the full campaign page; attribute whitelist and `tag_text` containment prove literal-text escaping.
- **AC-9** is measured on `render` only (no disk I/O) with one warm-up call; the probe confirms the margin on five additional runs.

## 4. Independent QA probe (scratch script, worktree `app`)

Run from `services/agent-orchestrator` with cwd prepended to `sys.path` so the worktree `app` (not the main-repo `PYTHONPATH` copy) was imported. Deciding output:

```
cwd: ...\turn-worktree\...\l-02d55b-mxtwmgrn\services\agent-orchestrator
AC-1 lines: 100
AC-1 max chars: 120
AC-1 max tokens: 30
AC-1 body leak: False
AC-1 deterministic: True
AC-2 charge==cap selected: ('S-250',) charge: 250 <= sum token_budget: 250
AC-2 charge==cap+1 rejected: [('S-250', 'budget_exceeded')]
AC-2 rejected body in prompt: False
AC-3 mapping refusal: schema_invalid command
AC-7 duration tags: ['rect', 'svg', 'text'] | script: False | foreignObject: False | escaped: True | href attr: False
AC-7 bundle tags: ['rect', 'svg', 'text'] | script: False | foreignObject: False | escaped: True | href attr: False
AC-7 status tags: ['rect', 'svg', 'text'] | script: False | foreignObject: False | escaped: False | href attr: False
AC-6 CSP: default-src 'none'; img-src data:; style-src 'unsafe-inline'
AC-8 identical: True
AC-9 render ms (5 runs): [19.09, 17.72, 18.04, 19.49, 17.94] max: 19.49
AC-9 file bytes: 18804 <= 204800: True
AC-6 external URL in 50-case page: False
AC-9 svg blocks: 2
AC-9 temp leftovers: []
AC-10 empty valid html: True | svg: False | no-case text: True
AC-5 no token: 401 | wrong token: 401
AC-5 ok: 200 | rows: 7 | ids: ['S-AI-MEMORY', 'S-ARCHIFY', 'S-AUTOMA', 'S-CYBERSECURITY', 'S-EVIDENCE-FIRST', 'S-HEADROOM', 'S-SCIENTIFIC'] | keys: ['description', 'id', 'name', 'requires', 'token_budget', 'version'] | body fields present: False
```

(The scratch script is disposable and outside the repo; it read the worktree app as measured by `cwd` and did not write to the workspace.)

## 5. Red classification

No red on the handed-over revision: 17/17 assigned tests passed in both the `test_runner` receipt and the exact verify command; ruff exit 0; `check_layers.py` exit 0; 9/9 F-069 acceptance regression; 25/25 report/evidence regression; 37/37 combined sweep. No product, oracle, environment or flake failure to classify. No test was re-run on a changed input; the pair run was repeated once via the exact bash command and produced the same 17 passing tests (same build, data, target and environment).

## 6. Observations and recommendations (non-blocking)

- **REC-1 (AC-5 "không secret thô" — scope of the oracle).** The AC-3/AC-5 tests prove no body leak (`CATALOG_FIELDS` allowlist, body phrase absent, structural drop of `prompt`/`instructions` in `CatalogEntry.from_manifest`, `selection.py:149-159`), but no test feeds a secret-shaped value inside a mapping `description` and asserts masking, and the route does not run `SecretMasker` on author-supplied metadata text. The metadata schema has no credential field, so bodies cannot leak a secret. Owner: `backend-developer` (with analyst confirmation) if masking of author-written metadata descriptions is required; not a blocker for AC-1..AC-10 as written.
- **REC-2 (AC-9 wall-clock oracle).** The ≤200 ms assertion (`test_report_diagram.py:303-315`) is a wall-clock bound sensitive to host load; measured margin is ~10× (max 19.49 ms over 6 total warm renders across the suite and probe). If it ever fails, classify as environment/flake only with the same build/data/target/environment, per the rerun rule. No change made; the oracle matches the AC's stated bound.
- **REC-3 (security-review Low findings).** `security/06-security-review.md` records S-01 (mapping loader follows links / unbounded read) and S-02 (mapping id can override builtin metadata) as Low with closure oracle "add a symlinked-mapping and a >64 KiB mapping case"; both are owned by `backend-developer`, not Must-fix, and untouched by this QA seat's write scope.
- **Note (OD defaults confirmed as implemented):** OD-1 4-chars/token estimator (`TOKENS_PER_CHAR = 4`, `selection.py:88-100`); OD-2 catalog fields `CATALOG_FIELDS` (`selection.py:95`); OD-3 `schema_invalid` + `ManifestInvalid`; OD-5 CSP retained as `default-src 'none'; img-src data:; style-src 'unsafe-inline'` with no new directive and base `default-src 'none'` intact.
- **Note (golden location, OD-4):** golden snapshots are inline constants in `test_report_diagram.py:39-71`; no design plan exists in this reduced lane, and the AC requires a golden pinned in the test, which is satisfied.

## 7. Assumptions

- `assumption:` The validated revision is HEAD `19d224950210b83f3d5bd0bd8477b1f3ae564806` plus the lane working tree containing the M-027 product changes (the work was not committed at hand-over). Product and test file contents did not change during this stage (`git status --porcelain` stable). The orchestrator/project manager can overturn if a different revision is intended.
- `assumption:` `typecheck: NONE` for the Python slice (the declared typecheck is not part of the Project shape for this stage); the aggregate gate `powershell -NoProfile -File scripts/test-all.ps1` named in the feature briefs' Testing Strategy was not run by this stage and remains with the project-level gate owner.
- `assumption:` The Acceptance Index in `ba/00-lean-spec.md` and the two feature briefs (AC-1..AC-10) are the complete acceptance set for this module; `qa/acceptance-map.json` now records all 10 ACs with status `pass` against the two owned test files and receipt `run_call_00_Qh0ooOCNmdbvtChP6tD01262`. Report counts and the map agree: 10 mapped ACs, 17 passing tests in the pair run.
