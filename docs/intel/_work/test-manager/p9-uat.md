# P9 UAT Campaign — assessment snapshot (test-manager)

Campaign key: `p9-uat` (brief carried no `campaign_key:`). Routing record:
`docs/intel/_intake/LANE-1798074205622-7703.json` (lane `test-studio`, owner `studio:test`, dispatch_target `test-manager`).
Written at intake/takeover, updated after authoring and wave-1 execution (2026-12-24).
Source of truth for suite state: `docs/intel/_tests/suite.json`; latest stamped results
`docs/intel/_tests/_results/suite.json`; history `docs/intel/_tests/_results/suite/`; leases
`docs/intel/_tests/_claims/suite.json`; diagnoses `docs/intel/_tests/_diagnoses/`.

## 1. Totals

| Fact | At intake | After P9 authoring | After wave 1 |
|---|---|---|---|
| Suite revision | 18 | 58 | 58 |
| Cases in suite | 25 | 127 (102 P9 UAT cases) | 127 |
| Case origins | 25 agent | 127 agent | 127 agent (no human/imported) |
| Coverage items | 8 open-status + M-002 items | 117 items — 117/117 claimed, open 0, Critical/Major open 0 | same |
| Orphan `ci:` labels | 8 (pre-existing M-002 labels F-005/F-006/F-007) | 8 (unchanged, outside P9) | 8 |
| P9 stamped results | 0 | 0 | 21 of 102: 0 pass, 16 error, 5 skip |
| Live claims | none | none | none (run stopped) |

Latest stamped run: `agent-5957ac3e-5815-4f00-982c-0980cbd143aa` — "P9 UAT wave 1 — Critical cases (21)",
target web `http://localhost:1420`, stopped after 21/21 case records (0 pass, 16 error, 5 skip; campaign
summary showed 17 failed / 4 skipped because P9-F123-UAT-P1 got a duplicate attempt: error at 01:58Z then skip
at 02:10Z, latest = skip). All 16 error cases carry a `test op:diagnosis` note, branch **environment**
(`docs/intel/_tests/_diagnoses/agent-5957ac3e-5815-4f00-982c-0980cbd143aa/*.json`); the 5 skips are equally
environment-blocked (diagnosis refuses skip). **0 product-defect.**

## 2. Scope — 6 flows / 18 released lanes / 23 features

18 released lanes: M-032 (F-108, F-109), M-033 (F-110, F-111), M-034 (F-112, F-113), M-035 (F-114, F-115,
F-116), M-002/F-106, M-020/F-121, M-010/F-105, M-021/F-122, M-022/F-123, M-025/F-124, M-011/F-107,
M-004/F-117, M-013/F-118, M-013/F-119, M-016/F-120, M-028/F-125, M-029/F-126, M-030/F-127.
Out of scope: regression of pre-P9 modules; technical ACs already proved by per-lane oracles; code changes.

### Risk ratings (impact × likelihood, tier)

| Flow | Feature | Impact | Likelihood | Tier | Reason |
|---|---|---|---|---|---|
| 1 TestSuite + assertion | F-108 TestSuite entity & suite runs (M-032) | High | Medium | High | New persisted entity + run orchestration; wrong order/cascade corrupts user suite state |
| 1 | F-109 Reusable assertion library (M-032) | High | Medium | High | 11 assertion kinds drive generated assertions; wrong codegen falsifies run results |
| 1 | F-106 Suite storage v9→v10 (M-002) | High | High | High | Migration on the user's existing SQLite DB; failure/loss blocks the whole app |
| 1 | F-121 Suite & assertion workbench UI (M-020) | High | High | High | Release-gating UI flow, rendered DOM/visual proof AC-26..AC-32 owed to UAT |
| 2 Scan Web/App/Mobile | F-105 Context-aware crawler (M-010) | High | Medium | High | Core crawl → generated suite; context reuse; re-land after QA block |
| 2 | F-122 Mobile E2E scan (M-021) | High | Medium | High | New mobile scan route + suite generation; new integration surface |
| 2 | F-123 Desktop E2E scan (M-022) | High | Medium | High | New desktop scan route + suite generation; new integration surface |
| 2 | F-124 Vision-assisted scan (M-025) | Medium | Medium | Medium | Opt-in vision fallback; degradation path to non-vision scan |
| 3 Orchestration + generation | F-107 Coverage oracle generation (M-011) | High | Medium | High | Generated oracle assertions decide pass/fail; a wrong oracle hides defects |
| 3 | F-117 Dynamic agent planning (M-004) | High | Medium | High | Planner fan-out and resume state; lost resume/duplicate work breaks campaign integrity |
| 4 Report + evidence + export | F-110 Test document export (M-033) | High | Medium | High | Four export formats are audit/release evidence; malformed output breaks handoff |
| 4 | F-111 Video report embedding (M-033) | High | Medium | High | Embeds media in exported HTML; CSP/XSS boundary and broken evidence |
| 4 | F-118 Video evidence capture (M-013) | Medium | Medium | Medium | Opt-in recorded evidence, fail-closed; no core-flow stop |
| 4 | F-119 Recurrent failure healing (M-013) | High | Medium | High | Auto-patches tests after recurrent failures; bad patch mutates user assets |
| 5 Provider/model | F-112 Role-tier model router (M-034) | High | Medium | High | Routes every LLM call; wrong binding/fallback breaks all agents and cost |
| 5 | F-113 Model recommendation & cost scoring (M-034) | Medium | Medium | Medium | Advisory suggestion + cost scoring; wrong advice is not a hard stop |
| 5 | F-120 Tier routing factory (M-016) | High | Medium | High | Resolves provider/model per tier with env:// refs; wrong routing or secret leak |
| 5 | F-125 Role catalog tier inputs (M-028) | Medium | Low | Medium | Static catalog/aliases feeding routing; small changed surface |
| 5 | F-126 Usage tier cost ledger (M-029) | High | Medium | High | Money: per-tier cost accounting; wrong math misreports spend |
| 6 Self-learning | F-114 Coverage-gap case synthesis (M-035) | High | Medium | High | Writes synthesized cases into user suites; bad synthesis pollutes suites |
| 6 | F-115 Misunderstanding detector (M-035) | High | Medium | High | Learning signal from failures; wrong detection misguides optimization |
| 6 | F-116 Recurrent failure optimizer (M-035) | Medium | Medium | Medium | Proposes optimization guidance only; advisory |
| 6 | F-127 Cross-model evaluator (M-030) | High | Medium | High | Judge ≠ generator; writes review_flag, masks secrets, persists no text (privacy/correctness) |

## 3. Coverage axes (evidence-backed)

- **Item coverage**: 117/117 coverage items have a claiming case; open 0 (Critical/Major open 0); 8 pre-existing
  orphan `ci:` labels from M-002 cases (F-005/F-006/F-007) remain, outside P9 scope. P9 items: F-108 5, F-109 3,
  F-106 4, F-121 7; F-105 5, F-122 6, F-123 5, F-124 3; F-107 5, F-117 6, F-110 5, F-111 4, F-118 4, F-119 6;
  F-112 6, F-113 4, F-120 5, F-125 4, F-126 5; F-114 4, F-115 4, F-116 4, F-127 4.
- **Feature coverage**: all 23 in-scope features have authored UAT cases (102 cases). Stamped: 0 (blocked).
- **Risk coverage**: every High-tier feature has authored journey + unhappy/negative + boundary/permission
  cases (Critical/Major), per partition reports; stamped: 0 (blocked).
- **Change coverage**: N/A (P9 release surface, not a regression diff).

### Authoring provenance

| Partition | Features | Cases | Items | Session(s) |
|---|---|---|---|---|
| A (Flow 1) | F-108, F-109, F-106, F-121 | 19 | 20 | design `ses_0c5edd06…` (report `docs/intel/_work/test-author/p9-uat-partition-a.md`, blocked by tool-arg ceiling); landing `ses_88f45961…` (`p9-uat-partition-a-landed.md`) |
| B (Flow 2) | F-105, F-122, F-123, F-124 | 18 | 19 | `ses_f2f1ecb0…` (`p9-uat-partition-b.md`) |
| C (Flow 3+4) | F-107, F-117, F-110, F-111, F-118, F-119 | 26 | 30 | `ses_a4f72db7…` (`p9-uat-partition-c.md`) |
| D (Flow 5+6) | F-112, F-113, F-120, F-125, F-126, F-114, F-115, F-116, F-127 | 39 | 40 | `ses_3cc41e17…` (`p9-uat-partition-d.md`) |
| **Total** | **23** | **102** | **117** (incl. 8 legacy) | |

All P9 cases: `test_type: uat`, `oracle_confidence: spec`, typed `source` (document refs to feature-brief ACs +
qa/acceptance-map.json + qa report), Vietnamese prose with diacritics, labels `ci:<item>`, `p9`, `uat`.
Priorities: P9 21 Critical, 73 Major, 8 Normal/Minor.

## 4. `uat-seed` handoff attempts (2026-12-24)

Called (`dry_run`) on all 17 modules holding the 18 P9 lanes:
- M-004, M-010, M-011, M-013, M-016, M-020, M-021, M-022, M-025, M-028, M-029, M-030, M-032, M-033, M-034, M-035:
  refused `MCP_E_NOT_FOUND` — module `qa/acceptance-map.json` binds each AC to its technical test but carries no
  Given/When/Then steps, and no `test/acceptance/<module-slug>/acceptance-map.json` collection map exists.
- M-002: `ok:true`, seeded 0, updated 0 (its collection map is all direct-unit, warnings
  `technical-execution-required`; covers F-005..F-007, not F-106).
Fix hint (sanctioned fallback used): test-manager's designer (`test-author`) authors cases from the frozen
acceptance criteria in the feature briefs, carrying acceptance-map AC ids as provenance. Collection-map write
route was already exhausted in the prior M-002 campaign.

## 5. Environment / target

- `test-environment list`: no managed environments declared/discovered. No `environments.json`.
- Brought up for this campaign (scratch, no repo source modified):
  - Orchestrator `http://127.0.0.1:8791` — PID 19976, env `QA_ORCH_TOKEN=dev-local-token`,
    `QA_ORCH_ORIGINS=http://localhost:1420`, `QA_DB_PATH=C:\Users\quoctm\AppData\Local\Temp\ai-studio\p9-uat-studio.sqlite`
    (schema v10, empty, models unconfigured, 0 providers). `GET /healthz` 200; `GET /projects` 200 with token, 401 without.
  - UI Vite dev `http://localhost:1420` (IPv6 loopback) — PID 13120; `apps/desktop-ui/.env.local`
    (`VITE_QA_ORCH_PORT=8791`, `VITE_QA_ORCH_TOKEN=dev-local-token`); `npm ci` ok (74 pkgs);
    `npm run typecheck` exit 0.
- Governed runner capability observed in wave 1 (blocking):
  1. No `QA_ORCH_TOKEN` passed to the run — only `baseUrl`.
  2. Runner cannot send POST/PUT/PATCH/DELETE to the orchestrator (browser GET-only).
  3. No Python/pytest execution grant (shell limited to hash/query).
  4. Empty scratch DB; no fixture rows, no seeding path.

## 6. Wave 1 results (stamped)

Run `agent-5957ac3e-5815-4f00-982c-0980cbd143aa` — 21 Critical cases, target web `http://localhost:1420`.
Stamped: **0 pass, 16 error, 5 skip**. All 21 = environment-blocked (BLOCKED), no product-defect.
See `docs/intel/_work/test-manager/p9-uat-report.md` §5 for the per-case table and evidence pointers.
Remaining 81 P9 cases (73 Major + 8 Normal/Minor) not executed — same environment gaps apply.

## 7. Open issues / blockers

1. **Environment (release-blocking for UAT)**: governed runner lacks loopback bearer token, HTTP write,
   Python execution and fixture seeding; own = harness/workspace owner (declare
   `docs/intel/_tests/environments.json` or grant runner capabilities + seed fixtures).
2. **`uat-reconcile` not issued** to test-manager (`ai-kit-uat-reconcile` policy deny) — backflow must be
   routed to a seat holding that permission (software-project-manager / orchestrator).
3. Source discrepancies recorded by designers (owners to confirm):
   - F-121 AC-28 `run_ids[0]` vs F-108 AC-4 `run_ids: []` (observable branch encoded in P9-F121-UAT-J1).
   - `SETTINGS_TABS` now 9 tabs (adds "Phân vai model", "Gợi ý model") vs existing M020-BB-J1 / F-072 asserting 7.
   - F-120 AC-4 (429 must not fall back) vs QA w2 R5 (FallbackClient treats 429 as retryable).
   - F-107 AC-32 still has `[CẦN BỔ SUNG]` markers; F-125 AC-20 table marked `[CẦN BỔ SUNG]`.
   - Test-design notes: F-121 cases rely on route mocks + hard-coded fixture IDs; Python-harness cases
     (F-106/F-107/F-111/F-114/F-115/F-117/F-119/F-120/F-126/F-127) exceed web-runner capability; fixtures
     have no provisioning path.

## 8. Release readiness

**KHÔNG đủ điều kiện release phiên bản mới** — 0/102 P9 UAT cases passed; 21 critical cases blocked by
environment-precondition gaps (not product defects); 81 cases blocked/not attempted; evidence cannot certify
the 6 P9 objectives.

## 9. Progress

- [x] Intake snapshot + risk ratings
- [x] `uat-seed` attempted for all 17 modules (evidence §4)
- [x] Target bring-up (orchestrator 8791 + Vite 1420, scratch DB)
- [x] Designer authoring (4 partitions; 102 cases, 117 items, 0 open)
- [x] Suite acceptance checks (coverage, provenance, language, priorities)
- [x] Wave-1 governed run + triage (21 critical cases: 0 pass, 16 error, 5 skip; all environment)
- [x] Final report + release-readiness verdict (`p9-uat-report.md`)
- [ ] Remaining 81 cases / re-run of 21 blocked cases — blocked on runner environment capabilities

## 10. Blocker-exit attempt — managed environment declaration (2026-12-24, continuation)

Dispatcher asked test-manager to have a harness/qa-engineer seat declare the managed environment
(`docs/intel/_tests/environments.json`) with runner capabilities and seed fixtures. Result: **Blocked at the
permission and schema walls; no re-run executed** (a re-run would repeat the same environment-blocked errors).

**Exact refusals:**
1. `write docs/intel/_tests/environments.json` →
   `[PERMISSION] Blocked by this agent's permission rules ... Denied resource(s): docs/intel/_tests/environments.json.
   Effective denying pattern(s): docs/intel/**. Permitted edit patterns: docs/intel/_work/test-manager/*.md, <session scratch>/*`.
   Engine text: "This path is the workspace's Test Studio environment catalog ... not a suite or test result. The test
   tool and test-manager cannot author runtime startup commands. Ask the workspace owner to declare the required
   environment in this catalog, using the project's startup command and health check. ... Do not bypass this
   permission or rewrite suite/results to compensate."
2. Dispatch `task` to subagent `qa-engineer` (harness/qa-engineer seat) →
   `[PERMISSION] ... Denied resource(s): qa-engineer. Effective denying pattern(s): *. Permitted task patterns: verify,
   test-runner, test-failure-analyst, test-author.` No qa-engineer, software-project-manager or general seat is
   reachable from this seat.

**Schema found:** no `environments.json` schema, example or validator doc exists in `docs/intel/_tests/` (the directory
holds `suite.json` and the runtime folders `_claims/_diagnoses/_evidence/_exports/_proposals/_replays/_reports/_runs/_results`
only) or elsewhere in the repo (grep: 0 hits for catalog keys). The only schema evidence is the `test-environment` tool
contract: catalog at `docs/intel/_tests/environments.json` merged with auto-discovered Docker Compose targets; declared
from-source environments carry runtime startup commands/processes, health checks, target/endpoint base_url templates
(`http://127.0.0.1:{{port:<process-id>}}/...`), optional `service_set_id`, `isolation: per-runner`, `store_env`,
`seed_studio_session{engine_process_id, copy_paths, max_copy_bytes}` — and it states: "The model cannot provide a command,
Compose service, image, volume, executable, debug endpoint, or capability" and "The workspace owner declares runtime
startup commands and health checks in environments.json; the test tool and test-manager do not author that catalog."
The needed runner capabilities (loopback bearer token, HTTP write POST/PUT/PATCH/DELETE, Python exact-file execution) are
governed-runner seat/engine permissions, not catalog fields; and fixture seeding into the scratch DB could not be run
without a shell-capable seat (verify seat rules allow only its bounded checks; no qa-engineer dispatch allowed).

**State:** suite rev 58 unchanged (102 P9 cases, 117/117 items); wave-1 run `agent-5957ac3e-5815-4f00-982c-0980cbd143aa`
stays 0 pass / 16 error / 5 skip (all environment); release-readiness stays **KHÔNG đủ điều kiện release**.

## 11. `http_response` check probe + catalog composition (2026-12-24, second continuation)

Dispatcher asked to re-author API-flow cases onto `check: http_response` (machine-certified), Python-seam cases to
candidate-replay or approved exclusion, and to send an exact `environments.json` catalog JSON.

**Schema measured by live write/read-back on a temporary case (`P9-PROBE-CHECK`, since deleted, suite back to
127 cases / 102 P9, rev 66):**
- `http_response` check accepts ONLY `{ "method": <str>, "url": <str>, "status": <int>, "json": [{"pointer": <str>, "equals": <any>}] }`.
  Unknown keys are **silently stripped**: probed and dropped `headers`, `header`, `request_headers`, `auth`,
  `authorization`, `bearer`, `token`, `body`, `payload`, `request_body`, `query`, nested `request/req/input/options`,
  and sibling keys on the check object. `json` is the response assertion array (validator: "Expected array | undefined").
- `request` (observer) check accepts only `{ "method", "status", "url_contains" }` — it pins an observed request, it
  does not send one; headers/body/response_json stripped.
- **No header field and no request-body field exist in either check.** Proven: a probe campaign
  (`agent-d507c497-8305-4182-955e-d03576ce4960`, 1 case `P9-PROBE-CHECK` with `http_response GET /healthz 200`)
  stamped `error`: "Khong thuc hien duoc buoc 1: khong goi duoc endpoint http://127.0.0.1:8791/healthz tu phiên chay
  nay — cong cu goi HTTP truc tiep (http) khong kha dung voi seat chay kiem thu". So the check is **not self-executing
  server-side**; the adaptive runner still must perform the request itself and its seat has no `http` tool.
- Orchestrator auth is `Authorization: Bearer` header only (`services/agent-orchestrator/app/api/server.py:262-282`);
  `?token=` is WebSocket-only (server.py:594); boot without `QA_ORCH_TOKEN` exits 2 (server.py:688-696). No other way
  to supply the loopback token.
- Consequence: `http_response` checks can certify only unauthenticated, bodyless calls (e.g. `GET /healthz` 200,
  unauthenticated GET → 401); authenticated API flows (all 80+ POST/PUT/PATCH cases needing a token and JSON body)
  **cannot** be expressed. `op:"script"` replay DSL is browser-only (goto/click/fill/press/wait/expect_*/screenshot —
  no HTTP/CLI/Python action), so Python-seam candidate-replay is impossible too; exclusions need user approval
  (`exclusion_approved` is not writable by test-manager).

**Environment catalog:** no `environments.json` schema/example in workspace. Contract fields read from
`test-environment`: catalog merged with Compose; from-source env declares processes/commands + health checks +
target/endpoint `base_url` templates `http://127.0.0.1:{{port:<process-id>}}/...`; optional `store_env`,
`isolation: per-runner`, `seed_studio_session{engine_process_id, copy_paths, max_copy_bytes}`; engine checks/starts
Docker Desktop and "The model cannot provide a command, Compose service, image, volume, executable, debug endpoint, or
capability". Exact catalog JSON skeleton sent to dispatcher; key nesting is inferred (no schema on disk).

**State:** suite rev 66 (127 cases = 25 legacy + 102 P9, 117/117 items); no P9 case re-authored pending the schema
gap; wave-1 results unchanged; release-readiness **KHÔNG đủ điều kiện release**.

**Dispatcher confirmation (msg_2a5f4cf00001imqqHA1M1bftNT, 2026-12-24):** the measured gaps are **engine-level, not
configurable from this workspace** — `test_studio.*` settings expose only cadence/capacity knobs (no runner tool
roster); `permissions` can only allow/deny existing tools (cannot provision `http` to the governed runner); the
"testing-and-environments" guide carries no exact `environments.json` JSON schema, so catalog authoring is **held**
(guessing the file would risk breaking the test tooling); headers/body absence in `http_response` checks and the
browser-only replay DSL are platform build limits. Campaign stays **frozen at suite rev 66** — no re-run and no
re-authoring until the user's direction (dispatcher-executed UAT vs exclusions vs waiting for an engine fix) arrives.
