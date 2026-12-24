# P9 UAT — Designer Partition B (Flow 2: Scan Web/App/Mobile + vision-assisted scan)

- Campaign: `p9-uat`
- Partition: B — F-105, F-122, F-123, F-124
- Mode: authoring only (no execution, no app-code edit)
- Suite: `docs/intel/_tests/suite.json`, resulting revision **35** (84 cases total; 72/72 coverage items claimed; existing M002-/M020- cases preserved untouched)
- Target assumed: orchestrator HTTP API `http://127.0.0.1:8791`, token loopback từ biến môi trường `QA_ORCH_TOKEN` (no literal token in prose). Desktop UI dev server `http://localhost:1420` was reviewed for reachability; it exposes no scan/target/vision screen, so all cases are HTTP-level UAT over the live orchestrator contract.

## Sources read

- `docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/feature-brief.md` (AC-12, Roles/Permissions), `qa/acceptance-map.json`, `qa/07-qa-report-w2.md`
- `docs/modules/M-021-mobile-target-core/_features/F-122-mobile-e2e-scan/feature-brief.md` (AC-29, AC-30, AC-31, AC-32), `qa/acceptance-map.json`, `qa/07-qa-report-w2.md`
- `docs/modules/M-022-desktop-target/_features/F-123-desktop-e2e-scan/feature-brief.md` (AC-13, AC-18, AC-19), `qa/acceptance-map.json`, `qa/07-qa-report-w2.md`
- `docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/feature-brief.md` (AC-21, AC-22), `qa/acceptance-map.json`, `qa/07-qa-report-w2.md`
- Route/contract code: `services/agent-orchestrator/app/api/targets_router.py`, `app/api/server.py`, `app/api/settings_router.py`, `app/targets/errors.py`, `app/targets/scan.py`, `app/targets/mobile_suite.py`, `app/targets/core.py`, `app/targets/store.py`, `app/targets/desktop.py`, `app/settings/registry.py`, `app/vision/settings.py`, `tests/test/test_target_mobile_route.py`
- UI scan: `apps/desktop-ui/src` has no targets/scan/vision screen (settings dialog is generic over `/settings/schema`).

## AC ↔ tc_id map

### F-105 (High) — 4 cases, 5 items

| AC | tc_id | Notes |
|---|---|---|
| AC-12 (opt-in default off, no migration/DDL, no new route/UI, gate applies when enabled) | `P9-F105-UAT-J1`, `P9-F105-UAT-S1`, `P9-F105-UAT-B1`, `P9-F105-UAT-P1` | HTTP-observable part: settings keys `explorer.context_aware.enabled` / `explorer.context_aware.max_interactions_per_page`, `/healthz` `schema_version=10`, 401 token gate, 422/409 state preservation, audit. |

Items: `F-105.journey.1` (Major), `F-105.rule.1` (Major), `F-105.field.1` (Normal), `F-105.permission.1` (Critical), `F-105.negative.1` (Major).

### F-122 (High) — 6 cases, 6 items

| AC | tc_id | Notes |
|---|---|---|
| AC-29 (typed matrix, ordering, bounds, fail-closed, 0 writes) | `P9-F122-UAT-J1`, `P9-F122-UAT-G1`, `P9-F122-UAT-U1`, `P9-F122-UAT-B1` | Android device/adb not in UAT target; validation/error route contract exercised on live API. |
| AC-30 (secret masking in profile config) | `P9-F122-UAT-J1` | `api_key` in profile config returned as `[REDACTED_*]`. |
| AC-31 (token gate, 16 KiB body cap, additive routes on `targets_router.py`) | `P9-F122-UAT-P1`, `P9-F122-UAT-I1`, `P9-F122-UAT-G1` | 401 before body read, 413 before parse, 16384/16385 byte boundary. |
| AC-32 (`SCHEMA_VERSION=10`, existing surface intact) | `P9-F122-UAT-I1` | `/healthz` and `/settings/schema`. |

Items: `F-122.journey.1`, `F-122.rule.1` (Critical), `F-122.permission.1` (Critical), `F-122.field.1`, `F-122.negative.1`, `F-122.integration.1`.

### F-123 (High) — 5 cases, 5 items

| AC | tc_id | Notes |
|---|---|---|
| AC-13 (opt-in gate `TARGET_DISABLED` 403 before profile read/snapshot/DB write, invalid profile/kind `INVALID_ARGS` / `NOT_FOUND`, only `targets.enabled` key) | `P9-F123-UAT-R1`, `P9-F123-UAT-J1`, `P9-F123-UAT-N1`, `P9-F123-UAT-P1` | No HTTP route for `scan_desktop_app`; gate exercised through existing desktop target route `/targets/snapshot` + profile/settings contract. |
| AC-18(c) (secrets masked `[REDACTED_*]`, 0 raw secrets) | `P9-F123-UAT-F1` | Desktop profile config `api_key`/`password` masked on POST and GET. |
| AC-19 (`DesktopScanResult` fields, `SCHEMA_VERSION=10`, 0 migration) | `P9-F123-UAT-R1` | Observable part: `schema_version=10`, no new route/setting; result-field shape is seam-only (unaddressed). |

Items: `F-123.journey.1` (Major), `F-123.rule.1` (Critical), `F-123.negative.1` (Major), `F-123.permission.1` (Critical), `F-123.field.1` (Major).

### F-124 (Medium) — 3 cases, 3 items

| AC | tc_id | Notes |
|---|---|---|
| AC-21 (default `vision.enabled=false`, `model_binding=""`, 6 `vision.*` keys, `SCHEMA_VERSION=10`, 0 key/route/dependency new) | `P9-F124-UAT-R1`, `P9-F124-UAT-B1` | Schema/defaults/bounds via `/settings/schema`, `/settings/*`, `/healthz`, `/openapi.json`. |
| AC-22 (opt-in with `vision.enabled=true` + non-empty `model_binding`, kill switch off) | `P9-F124-UAT-J1` | Settings journey enable → bind → boundary `max_calls_per_step=1` → readback → audit → disable. |

Items: `F-124.rule.1` (Major), `F-124.journey.1` (Major), `F-124.field.1` (Normal).

## ACs unaddressed in this HTTP UAT partition (+ reason)

1. **F-105 AC-6..AC-11, AC-13 and crawl-behavior part of AC-12** — `crawl_context_aware` is a Python seam with a Browser port; the brief explicitly declares no new route/UI (Out of Scope) and the live orchestrator HTTP surface has no crawl endpoint. Covered by QA oracle tests (`services/agent-orchestrator/tests/test/`), not by reachable browser/http UAT. Not invented.
2. **F-122 AC-26, AC-27, AC-28, device-driven parts of AC-29/AC-30** — requires Android device/emulator + `adb`/uiautomator; these are not part of this UAT target. Validation/error route-contract journeys are authored instead (401/403/404/413/422/501, bounds, masking, schema checks).
3. **F-123 AC-14..AC-17 and seam parts of AC-18/AC-19** — `scan_desktop_app` BFS/SiteModel/suite generation/`DesktopScanResult` fields/partial-scan no-write policy are only on the Python seam; F-123 adds no HTTP route. Only shared opt-in gate, profile validation/masking and schema invariants are HTTP-observable and authored.
4. **F-124 AC-22..AC-27 runtime vision assist** (`VISION_DISABLED`, budgets per step/run, `close_after_fail` breaker, redacted/compressed capture, ladder/fail-closed decision) — requires a scan run hitting an unnamed interactable node through the assist seam; no HTTP route exists. Only the 6-key settings contract is HTTP-observable and authored. AC-21 itself is partly unaddressable (no `VISION_DISABLED` runtime probe via HTTP).

## Source observations / discrepancies

- Acceptance maps (`qa/acceptance-map.json`) bind AC ids to technical pytest names, not Given/When/Then; provenance uses brief + acceptance-map + QA report paths as required. No AC text was invented.
- F-105, F-123, F-124 briefs state no new route/UI; live API confirms only settings + existing `/targets/*` routes exist for these capabilities. Cases therefore test route-contract/settings validation on the live API as instructed by the brief.
- `/openapi.json` (FastAPI default) is used as a read-only check that no vision/desktop-scan/crawl route was added; if the deployment disables OpenAPI, those check lines will need adjustment.
- Suite coverage line reported **8 orphan `ci:` labels** at revision 18 and still 8 after partition B's writes; none originate from partition B (all 19 declared items are claimed by B's 18 cases, every label maps to a declared item). Likely from concurrent partition writes — flag for orchestrator/next partition.
- Revision race: partition B's writes raced concurrent writers (stale revisions 21→32); final accepted writes landed at revisions 26 (F-105), 33 (F-122), 34 (F-123), 35 (F-124). Existing M002-/M020- cases remained untouched per provenance output.

## Assumptions to confirm

- assumption: QA owners confirm that the HTTP-reachable settings/target route contract is the accepted UAT oracle for F-105/F-123/F-124 (since no scan route exists), while seam-level ACs remain covered by technical oracle tests.
- assumption: target host lacks Android device/adb so F-122 cases stop at validation/pre-check; if adb exists, the expected 403/404/422/501 assertions still hold, only the unused terminal path differs.
- assumption: `/openapi.json` is reachable without auth on the deployed orchestrator (FastAPI default); confirm or drop the route-absence checks.
- assumption: settings error statuses are 422 for invalid value/type and 409 for stale `if_revision`, and `POST /projects` returns 201 with `id` (from existing M-015/M-008 contract code, not re-run live in authoring mode).
